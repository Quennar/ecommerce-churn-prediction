import json
from unittest.mock import MagicMock
from streaming.producer import generate_customer_event
from streaming.consumer import update_online_features

def test_generate_customer_event_structure():
    """Проверка структуры и обязательных полей генерируемого события клиента."""
    event = generate_customer_event(customer_id=50001)
    assert event["customer_id"] == 50001
    assert event["event_type"] in ("order_completed", "app_session", "complaint_opened")
    assert "timestamp" in event

def test_update_online_features_order_completed():
    """Проверка обновления счетчика заказов и давности покупки в Redis при новом заказе."""
    mock_redis = MagicMock()
    mock_redis.get.return_value = json.dumps({"ordercount": 2.0, "daysincelastorder": 15.0, "complain": 0.0})

    event = {
        "customer_id": 50001,
        "event_type": "order_completed",
        "timestamp": "2026-12-10T20:00:00",
    }
    latency = update_online_features(mock_redis, event)

    assert latency >= 0.0
    mock_redis.set.assert_called_once()
    saved_payload = json.loads(mock_redis.set.call_args[0][1])
    assert saved_payload["ordercount"] == 3.0
    assert saved_payload["daysincelastorder"] == 0.0

def test_update_online_features_complaint():
    """Проверка установки флага жалобы в профиле клиента при событии обращения в поддержку."""
    mock_redis = MagicMock()
    mock_redis.get.return_value = json.dumps({"complain": 0.0})

    event = {
        "customer_id": 50001,
        "event_type": "complaint_opened",
        "timestamp": "2026-12-10T20:05:00",
    }
    update_online_features(mock_redis, event)

    saved_payload = json.loads(mock_redis.set.call_args[0][1])
    assert saved_payload["complain"] == 1.0