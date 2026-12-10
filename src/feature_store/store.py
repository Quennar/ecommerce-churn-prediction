import json
import logging
import os
import time
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
import psycopg2
import redis
from dotenv import load_dotenv

from src.feature_store.web_enrichment import fetch_ecommerce_context_index

# Загрузка переменных окружения из файла .env и настройка логирования
load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class ChurnFeatureStore:
    """Единый интерфейс для работы с Offline (PostgreSQL) и Online (Redis) Feature Store."""

    def __init__(
        self,
        pg_config: Optional[Dict] = None,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        metadata_path: str = "models/model_metadata.json",
    ):
        # Инициализация параметров подключения к PostgreSQL и Redis
        self.pg_config = pg_config or {
            "host": os.getenv("POSTGRES_HOST", "localhost"),
            "port": int(os.getenv("POSTGRES_PORT", 5432)),
            "dbname": os.getenv("POSTGRES_DB", "ecommerce_churn"),
            "user": os.getenv("POSTGRES_USER", "postgres"),
            "password": os.getenv("POSTGRES_PASSWORD", "postgres_password"),
        }
        self.redis_client = redis.Redis(
            host=os.getenv("REDIS_HOST", redis_host),
            port=int(os.getenv("REDIS_PORT", redis_port)),
            decode_responses=True,
        )

        # Загрузка строгого списка из 33 признаков для защиты от Training-Serving Skew
        self.feature_names = self._load_model_features(metadata_path)
        self.feature_version = "v1.0"

    @staticmethod
    def _load_model_features(metadata_path: str) -> List[str]:
        """Чтение списка и порядка признаков из метаданных финальной модели."""
        path = Path(metadata_path)
        if not path.exists():
            raise FileNotFoundError(f"Файл метаданных модели не найден: {metadata_path}")

        with open(path, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        features = metadata.get("features") or metadata.get("feature_names")
        if not features:
            raise ValueError("В model_metadata.json отсутствует список признаков модели.")
        return features

    def _get_pg_connection(self):
        """Создание подключения к базе данных PostgreSQL."""
        return psycopg2.connect(**self.pg_config)

    def run_historical_backfill(self) -> int:
        """Применение SQL-схемы Feature Store и запись исторического среза признаков."""
        sql_path = Path("sql/feature_store.sql")
        with self._get_pg_connection() as conn:
            with conn.cursor() as cursor:
                # Применение SQL-скрипта для создания таблиц метаданных и функции backfill
                if sql_path.exists():
                    cursor.execute(sql_path.read_text(encoding="utf-8"))

                # Вызов функции для сохранения исторического среза признаков
                cursor.execute(
                    "SELECT features_layer.backfill_feature_history(CURRENT_DATE, %s::VARCHAR);",
                    (self.feature_version,),
                )
                inserted_count = cursor.fetchone()[0]
            conn.commit()
        logger.info("Исторический срез сформирован. Записано строк: %d", inserted_count)
        return inserted_count

    def get_offline_features(self, customer_ids: Optional[List[int]] = None) -> pd.DataFrame:
        """Чтение витрины признаков из Offline Feature Store (PostgreSQL)."""
        # Формирование списка уникальных столбцов для исключения дублирования customerid
        unique_cols = ["customerid"] + [col for col in self.feature_names if col != "customerid"]
        columns_sql = ", ".join(unique_cols)
        query = f"SELECT {columns_sql} FROM features_layer.customer_churn_features"

        if customer_ids:
            ids_str = ", ".join(str(int(cid)) for cid in customer_ids)
            query += f" WHERE customerid IN ({ids_str})"

        with self._get_pg_connection() as conn:
            df = pd.read_sql(query, conn)

        logger.info("Из Offline Store загружено записей: %d", len(df))
        return df

    def materialize_to_online(self, ttl_seconds: int = 2592000) -> Optional[int]:
        """Материализация признаков из PostgreSQL и данных WebScraping в Redis."""
        df = self.get_offline_features()
        if df.empty:
            logger.warning("Витрина features_layer.customer_churn_features пуста.")
            return None

        # Получение внешнего макропоказателя через WebScraping и сохранение в Redis
        external_context = fetch_ecommerce_context_index()
        self.redis_client.set("global:external_context", json.dumps(external_context), ex=ttl_seconds)

        # Пакетная запись профилей клиентов в Redis через pipeline
        pipe = self.redis_client.pipeline()
        for _, row in df.iterrows():
            customer_id = int(row["customerid"])
            redis_key = f"customer_features:{customer_id}"

            payload = {feat: float(row[feat]) for feat in self.feature_names}
            payload["feature_version"] = self.feature_version
            payload["external_purchasing_index"] = external_context["external_purchasing_index"]

            pipe.set(redis_key, json.dumps(payload), ex=ttl_seconds)

        pipe.execute()
        logger.info("В Online Store (Redis) материализовано профилей: %d", len(df))
        return int(df["customerid"].iloc[0])

    def get_online_features(self, customer_id: int) -> Optional[Dict]:
        """Чтение вектора признаков клиента из Redis с замером времени отклика (< 10 мс)."""
        start_time = time.perf_counter()
        redis_key = f"customer_features:{int(customer_id)}"
        raw_data = self.redis_client.get(redis_key)
        elapsed_ms = (time.perf_counter() - start_time) * 1000

        if raw_data is None:
            logger.warning("Клиент %s не найден в Redis (%.2f мс)", customer_id, elapsed_ms)
            return None

        data = json.loads(raw_data)
        feature_vector = [data[feat] for feat in self.feature_names]

        return {
            "customer_id": int(customer_id),
            "feature_vector": feature_vector,
            "features_dict": {feat: data[feat] for feat in self.feature_names},
            "external_purchasing_index": data.get("external_purchasing_index"),
            "feature_version": data.get("feature_version", self.feature_version),
            "latency_ms": round(elapsed_ms, 3),
        }


# Демонстрационный запуск заполнения истории, материализации и проверки скорости чтения
if __name__ == "__main__":
    store = ChurnFeatureStore()
    store.run_historical_backfill()
    first_customer_id = store.materialize_to_online()

    if first_customer_id is not None:
        sample = store.get_online_features(customer_id=first_customer_id)
        print(f"Проверка пройдена -> Клиент: {sample['customer_id']} | Признаков: {len(sample['feature_vector'])} | Время чтения: {sample['latency_ms']} мс | Внешний индекс: {sample['external_purchasing_index']}")
