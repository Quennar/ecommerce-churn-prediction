import json
import logging
import random
import time
from datetime import datetime
from kafka import KafkaProducer

# Настройка логирования и параметров подключения к брокеру Kafka
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

KAFKA_BROKER = "localhost:9092"
TOPIC_NAME = "customer_events"


def create_producer() -> KafkaProducer:
    """Создание экземпляра Kafka Producer с сериализацией сообщений в JSON."""
    return KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: str(k).encode("utf-8"),
    )


def generate_customer_event(customer_id: int) -> dict:
    """Формирование тестового события активности клиента e-commerce."""
    event_types = ["order_completed", "app_session", "complaint_opened"]
    event_type = random.choice(event_types)

    return {
        "event_id": f"evt_{int(time.time() * 1000)}_{random.randint(100, 999)}",
        "customer_id": customer_id,
        "event_type": event_type,
        "order_amount": round(random.uniform(20.0, 350.0), 2) if event_type == "order_completed" else 0.0,
        "hours_spent": random.randint(1, 4) if event_type == "app_session" else 0,
        "timestamp": datetime.utcnow().isoformat(),
    }


def run_event_stream(num_events: int = 10, delay_sec: float = 0.5) -> None:
    """Отправка серии событий по реальным клиентам в топик Kafka."""
    producer = create_producer()
    sample_customers = [50001, 50002, 50003, 50004, 50005]

    for _ in range(num_events):
        cid = random.choice(sample_customers)
        event = generate_customer_event(cid)

        producer.send(TOPIC_NAME, key=cid, value=event)
        logger.info("Отправлено событие в Kafka -> Клиент: %d | Тип: %s", cid, event["event_type"])
        time.sleep(delay_sec)

    producer.flush()
    producer.close()
    logger.info("Потоковая отправка завершена. Всего отправлено событий: %d", num_events)


if __name__ == "__main__":
    run_event_stream(num_events=10, delay_sec=0.3)