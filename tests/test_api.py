import json
from fastapi.testclient import TestClient
from api.main import app


def test_health_endpoint():
    """Проверка доступности эндпоинта /health, загрузки модели и подключения к Redis."""
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["model_loaded"] is True
        assert data["redis_connected"] is True


def test_predict_by_customer_id_sla():
    """Проверка онлайн-прогноза по customer_id из Redis и соблюдения SLA (< 100 мс)."""
    with TestClient(app) as client:
        response = client.post("/predict", json={"customer_id": 50001})
        assert response.status_code == 200
        data = response.json()

        assert data["customer_id"] == 50001
        assert data["feature_source"] == "redis_online_store"
        assert 0.0 <= data["churn_probability"] <= 1.0
        assert data["churn_prediction"] in (0, 1)
        assert data["risk_segment"] in ("Low", "Medium", "High")
        assert data["inference_time_ms"] < 100.0


def test_predict_direct_features_payload():
    """Проверка прямого прогноза при передаче полного словаря признаков в запросе."""
    with open("models/model_metadata.json", "r", encoding="utf-8") as file:
        metadata = json.load(file)

    features_list = metadata.get("features") or metadata.get("feature_names")
    dummy_features = {feat: 1.0 for feat in features_list}

    with TestClient(app) as client:
        response = client.post("/predict", json={"features": dummy_features})
        assert response.status_code == 200
        data = response.json()
        assert data["feature_source"] == "direct_payload"
        assert data["inference_time_ms"] < 100.0


def test_predict_customer_not_found():
    """Проверка возврата кода 404 при запросе несуществующего клиента."""
    with TestClient(app) as client:
        response = client.post("/predict", json={"customer_id": 99999999})
        assert response.status_code == 404


def test_predict_validation_error():
    """Проверка валидации Pydantic (код 422 при передаче неверного типа customer_id)."""
    with TestClient(app) as client:
        response = client.post("/predict", json={"customer_id": "invalid_id"})
        assert response.status_code == 422

def test_predict_empty_payload():
    """Проверка возврата кода 400 при передаче пустого запроса без customer_id и features."""
    with TestClient(app) as client:
        response = client.post("/predict", json={})
        assert response.status_code == 400