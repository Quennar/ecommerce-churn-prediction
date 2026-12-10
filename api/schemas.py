from typing import Dict, Optional
from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    """Схема запроса на прогноз оттока клиента (по ID из Redis или по словарю признаков)."""

    customer_id: Optional[int] = Field(
        default=None,
        example=50001,
        description="Идентификатор клиента для чтения признаков из Online Feature Store (Redis)",
    )
    features: Optional[Dict[str, float]] = Field(
        default=None,
        description="Словарь признаков клиента для прямого инференса (если customer_id не передан)",
    )


class PredictResponse(BaseModel):
    """Схема ответа сервиса инференса с вероятностью оттока и бизнес-рекомендацией."""

    customer_id: Optional[int]
    churn_probability: float
    churn_prediction: int
    risk_segment: str
    recommended_action: str
    feature_source: str
    inference_time_ms: float


class HealthResponse(BaseModel):
    """Схема ответа проверки работоспособности сервиса."""

    status: str
    model_loaded: bool
    redis_connected: bool
    model_version: str