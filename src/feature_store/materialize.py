from src.feature_store.store import ChurnFeatureStore


def run_materialization():
    store = ChurnFeatureStore()

    # Фиксация исторического среза в Offline Feature Store
    snapshot_count = store.create_historical_snapshot(version="v1.0")
    print(f"[Offline Store] Записано строк в историю признаков: {snapshot_count}")

    # Перенос признаков в Online Feature Store (Redis)
    synced_count = store.materialize_to_online()
    print(f"[Online Store] Материализовано профилей клиентов в Redis: {synced_count}")

    # Проверка скорости чтения (SLA < 10 мс) на примере клиента
    sample_id = 50001
    vector, latency_ms = store.get_feature_vector(sample_id)
    if vector:
        print(f"[SLA Check] Клиент {sample_id}: получено {len(vector)} признаков за {latency_ms:.3f} мс")
    else:
        print(f"[SLA Check] Клиент {sample_id} не найден в Redis")


if __name__ == "__main__":
    run_materialization()