from unittest.mock import patch
from src.feature_store.store import ChurnFeatureStore
from src.feature_store.web_enrichment import fetch_ecommerce_context_index

def test_web_enrichment_fallback_on_error():
    """Проверка возврата резервного индекса при недоступности внешнего веб-ресурса."""
    with patch("src.feature_store.web_enrichment.requests.get", side_effect=Exception("Connection error")):
        result = fetch_ecommerce_context_index()
        assert result["source_status"] == "fallback"
        assert result["usd_rate"] == 90.0
        assert "external_purchasing_index" in result

def test_feature_store_online_read():
    """Интеграционная проверка чтения вектора признаков клиента из Redis."""
    store = ChurnFeatureStore()
    profile = store.get_online_features(customer_id=50001)

    assert profile is not None
    assert profile["customer_id"] == 50001
    assert len(profile["feature_vector"]) == len(store.feature_names)
    assert profile["latency_ms"] < 50.0

def test_feature_store_missing_customer():
    """Проверка корректного поведения при запросе несуществующего клиента из Redis."""
    store = ChurnFeatureStore()
    profile = store.get_online_features(customer_id=99999999)
    assert profile is None