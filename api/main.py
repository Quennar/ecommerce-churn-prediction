import json
import logging
import time
from pathlib import Path
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException

from api.schemas import HealthResponse, PredictRequest, PredictResponse
from src.feature_store.store import ChurnFeatureStore

# Настройка логирования и инициализация приложения FastAPI
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="E-Commerce Customer Churn Prediction API",
    description="REST API сервис реального времени для прогнозирования оттока клиентов",
    version="1.0.0",
)

# Глобальные объекты модели, метаданных и Feature Store
MODEL_PATH = Path("models/final_catboost_model.pkl")
METADATA_PATH = Path("models/model_metadata.json")

model = None
metadata = {}
feature_store = None


@app.on_event("startup")
def load_artifacts() -> None:
    """Загрузка обученной ML-модели, метаданных и инициализация Feature Store при запуске."""
    global model, metadata, feature_store

    if not MODEL_PATH.exists() or not METADATA_PATH.exists():
        raise RuntimeError("Файлы модели или метаданных не найдены в директории models/.")

    model = joblib.load(MODEL_PATH)
    with open(METADATA_PATH, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    feature_store = ChurnFeatureStore(metadata_path=str(METADATA_PATH))
    logger.info("Модель и Feature Store успешно загружены при старте сервиса.")


def get_business_recommendation(probability: float) -> tuple[str, str]:
    """Определение сегмента риска и маркетингового действия для удержания клиента."""
    if probability >= 0.70:
        return "High", "Персональный звонок менеджера + промокод на 15% + повышенный кешбэк"
    if probability >= 0.40:
        return "Medium", "Автоматическая push-рассылка с подборкой товаров и бонусными баллами"
    return "Low", "Стандартная программа лояльности без дополнительных затрат"


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Проверка готовности сервиса, наличия модели в памяти и доступности Redis."""
    redis_ok = False
    try:
        if feature_store is not None:
            redis_ok = bool(feature_store.redis_client.ping())
    except Exception:
        redis_ok = False

    return HealthResponse(
        status="ok" if (model is not None and redis_ok) else "degraded",
        model_loaded=model is not None,
        redis_connected=redis_ok,
        model_version=metadata.get("model_version", "v1.0"),
    )


@app.post("/predict", response_model=PredictResponse)
def predict_churn(request: PredictRequest) -> PredictResponse:
    """Расчет вероятности оттока клиента с соблюдением SLA < 100 мс."""
    start_time = time.perf_counter()

    if model is None or feature_store is None:
        raise HTTPException(status_code=503, detail="Сервис инференса еще не инициализирован.")

    feature_names = feature_store.feature_names
    feature_source = "direct_payload"

    # Получение вектора признаков из Redis по customer_id или из входного JSON
    if request.customer_id is not None:
        online_data = feature_store.get_online_features(request.customer_id)
        if online_data is None:
            raise HTTPException(
                status_code=404,
                detail=f"Клиент {request.customer_id} не найден в Online Feature Store (Redis).",
            )
        features_dict = online_data["features_dict"]
        feature_source = "redis_online_store"
    elif request.features is not None:
        missing = [col for col in feature_names if col not in request.features]
        if missing:
            raise HTTPException(
                status_code=422,
                detail=f"В запросе отсутствуют обязательные признаки: {missing[:5]}",
            )
        features_dict = request.features
    else:
        raise HTTPException(
            status_code=400,
            detail="Необходимо передать либо customer_id, либо словарь features.",
        )

    # Формирование DataFrame в строгом порядке признаков модели и расчет вероятности
    input_df = pd.DataFrame([[features_dict[col] for col in feature_names]], columns=feature_names)
    churn_prob = float(model.predict_proba(input_df)[0][1])
    threshold = float(metadata.get("optimal_threshold", 0.5))
    churn_pred = int(churn_prob >= threshold)

    risk_segment, action = get_business_recommendation(churn_prob)
    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 3)

    return PredictResponse(
        customer_id=request.customer_id,
        churn_probability=round(churn_prob, 4),
        churn_prediction=churn_pred,
        risk_segment=risk_segment,
        recommended_action=action,
        feature_source=feature_source,
        inference_time_ms=elapsed_ms,
    )