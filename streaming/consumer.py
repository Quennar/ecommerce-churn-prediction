import json
import logging
import os
import time
import redis
from dotenv import load_dotenv
from kafka import KafkaConsumer

# Загрузка переменных окружения и настройка логирования
load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

KAFKA_BROKER = "localhost:9092"
TOPIC_NAME = "customer_events"


def get_redis_client() -> redis.Redis:
    """Создание подключения к Online Feature Store (Redis)."""
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        decode_responses=True,
    )


def update_online_features(redis_client: redis.Redis, event: dict) -> float:
    """Обновление оперативных признаков клиента в Redis при получении события из Kafka."""
    start_time = time.perf_counter()
    customer_id = int(event["customer_id"])
    redis_key = f"customer_features:{customer_id}"

    raw_profile = redis_client.get(redis_key)
    if not raw_profile:
        logger.warning("Профиль клиента %d не найден в Redis", customer_id)
        return 0.0

    profile = json.loads(raw_profile)
    event_type = event.get("event_type")

    # Обновление признаков в зависимости от типа поступившего события
    if event_type == "order_completed":
        profile["ordercount"] = float(profile.get("ordercount", 0)) + 1.0
        profile["daysincelastorder"] = 0.0
    elif event_type == "app_session":
        profile["hourspendonapp"] = float(profile.get("hourspendonapp", 0)) + float(event.get("hours_spent", 0))
    elif event_type == "complaint_opened":
        profile["complain"] = 1.0

    profile["last_stream_event"] = event["timestamp"]
    redis_client.set(redis_key, json.dumps(profile), ex=86400)

    elapsed_ms = (time.perf_counter() - start_time) * 1000
    return round(elapsed_ms, 3)


def run_consumer(max_messages: int = 10) -> None:
    """Запуск чтения событий из Kafka и обновления профилей в Online Store."""
    redis_client = get_redis_client()
    consumer = KafkaConsumer(
        TOPIC_NAME,
        bootstrap_servers=KAFKA_BROKER,
        group_id="churn_feature_updater",
        auto_offset_reset="earliest",
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        consumer_timeout_ms=10000,
    )

    logger.info("Consumer запущен. Ожидание событий из топика '%s'...", TOPIC_NAME)
    processed = 0

    for message in consumer:
        event = message.value
        latency_ms = update_online_features(redis_client, event)
        processed += 1
        logger.info(
            "Обработано событие #%d -> Клиент: %s | Тип: %s | Обновление Redis: %.3f мс",
            processed,
            event["customer_id"],
            event["event_type"],
            latency_ms,
        )
        if processed >= max_messages:
            break

    consumer.close()
    logger.info("Обработка потока завершена. Обновлено профилей: %d", processed)


if __name__ == "__main__":
    run_consumer(max_messages=10)