import json
from pathlib import Path

# Параметры подключения к Offline и Online хранилищам
POSTGRES_URI = "postgresql://postgres:postgres_password@localhost:5432/ecommerce_churn"
REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0
REDIS_KEY_PREFIX = "customer_features"

# Загрузка эталонного списка признаков модели для предотвращения Training-Serving Skew
METADATA_PATH = Path(__file__).resolve().parents[2] / "models" / "model_metadata.json"

def load_model_feature_names() -> list[str]:
    if METADATA_PATH.exists():
        with open(METADATA_PATH, "r", encoding="utf-8") as file:
            metadata = json.load(file)
            return metadata.get("features", [])
    return []