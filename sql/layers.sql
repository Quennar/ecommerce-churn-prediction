-- Проверка количества записей и отсутствия дубликатов во всех трех слоях данных
SELECT 'raw_layer' AS layer_name, COUNT(*) AS row_count, COUNT(DISTINCT customerid) AS unique_customers
FROM raw_layer.customer_churn_raw
UNION ALL
SELECT 'cleaned_layer' AS layer_name, COUNT(*) AS row_count, COUNT(DISTINCT customerid) AS unique_customers
FROM cleaned_layer.customer_churn_cleaned
UNION ALL
SELECT 'features_layer' AS layer_name, COUNT(*) AS row_count, COUNT(DISTINCT customerid) AS unique_customers
FROM features_layer.customer_churn_features;

-- Проверка целевой переменной и средних значений новых расчетных признаков в витрине
SELECT
    churn,
    COUNT(*) AS clients_count,
    ROUND(AVG(cashbackperorder)::NUMERIC, 2) AS avg_cashback_per_order,
    ROUND(AVG(couponusageratio)::NUMERIC, 2) AS avg_coupon_usage_ratio,
    ROUND(AVG(isnewcustomer)::NUMERIC, 2) AS new_customers_share,
    ROUND(AVG(highriskcomplainscore)::NUMERIC, 2) AS avg_complain_score
FROM features_layer.customer_churn_features
GROUP BY churn
ORDER BY churn;