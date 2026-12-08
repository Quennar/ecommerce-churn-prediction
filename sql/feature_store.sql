CREATE SCHEMA IF NOT EXISTS features_layer;

-- Таблица метаданных признаков Feature Store
CREATE TABLE IF NOT EXISTS features_layer.feature_metadata (
    feature_name VARCHAR(100) PRIMARY KEY,
    feature_group VARCHAR(50) NOT NULL,
    data_type VARCHAR(30) NOT NULL,
    description TEXT,
    version VARCHAR(20) DEFAULT 'v1.0',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Пересоздание таблицы исторических значений признаков (Time-Travel)
DROP TABLE IF EXISTS features_layer.customer_features_history;
CREATE TABLE features_layer.customer_features_history (
    history_id SERIAL PRIMARY KEY,
    customerid INTEGER NOT NULL,
    as_of_date DATE NOT NULL DEFAULT CURRENT_DATE,
    feature_version VARCHAR(20) NOT NULL DEFAULT 'v1.0',
    features_payload JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Функция записи исторического среза признаков из витрины features_layer
CREATE OR REPLACE FUNCTION features_layer.backfill_feature_history(
    p_as_of_date DATE DEFAULT CURRENT_DATE,
    p_version VARCHAR DEFAULT 'v1.0'
)
RETURNS INTEGER AS $$
DECLARE
    inserted_rows INTEGER;
BEGIN
    DELETE FROM features_layer.customer_features_history
    WHERE as_of_date = p_as_of_date AND feature_version = p_version;

    INSERT INTO features_layer.customer_features_history (
        customerid,
        as_of_date,
        feature_version,
        features_payload
    )
    SELECT
        customerid,
        p_as_of_date,
        p_version,
        to_jsonb(t) - 'customerid'
    FROM features_layer.customer_churn_features t;

    GET DIAGNOSTICS inserted_rows = ROW_COUNT;
    RETURN inserted_rows;
END;
$$ LANGUAGE plpgsql;
