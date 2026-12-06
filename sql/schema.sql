-- Создание логических схем данных для послойного хранения
CREATE SCHEMA IF NOT EXISTS raw_layer;
CREATE SCHEMA IF NOT EXISTS cleaned_layer;
CREATE SCHEMA IF NOT EXISTS features_layer;

-- Создание таблицы сырых данных для первичной загрузки из файла
CREATE TABLE IF NOT EXISTS raw_layer.customer_churn_raw (
    CustomerID INTEGER,
    Churn INTEGER,
    Tenure FLOAT,
    PreferredLoginDevice VARCHAR(50),
    CityTier INTEGER,
    WarehouseToHome FLOAT,
    PreferredPaymentMode VARCHAR(50),
    Gender VARCHAR(20),
    HourSpendOnApp FLOAT,
    NumberOfDeviceRegistered INTEGER,
    PreferedOrderCat VARCHAR(50),
    SatisfactionScore INTEGER,
    MaritalStatus VARCHAR(30),
    NumberOfAddress INTEGER,
    Complain INTEGER,
    OrderAmountHikeFromlastYear FLOAT,
    CouponUsed FLOAT,
    OrderCount FLOAT,
    DaySinceLastOrder FLOAT,
    CashbackAmount FLOAT,
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание таблицы очищенных данных после обработки пропусков, дубликатов и выбросов
CREATE TABLE IF NOT EXISTS cleaned_layer.customer_churn_cleaned (
    CustomerID INTEGER PRIMARY KEY,
    Churn INTEGER NOT NULL,
    Tenure FLOAT NOT NULL,
    PreferredLoginDevice VARCHAR(50) NOT NULL,
    CityTier INTEGER NOT NULL,
    WarehouseToHome FLOAT NOT NULL,
    PreferredPaymentMode VARCHAR(50) NOT NULL,
    Gender VARCHAR(20) NOT NULL,
    HourSpendOnApp FLOAT NOT NULL,
    NumberOfDeviceRegistered INTEGER NOT NULL,
    PreferedOrderCat VARCHAR(50) NOT NULL,
    SatisfactionScore INTEGER NOT NULL,
    MaritalStatus VARCHAR(30) NOT NULL,
    NumberOfAddress INTEGER NOT NULL,
    Complain INTEGER NOT NULL,
    OrderAmountHikeFromlastYear FLOAT NOT NULL,
    CouponUsed FLOAT NOT NULL,
    OrderCount FLOAT NOT NULL,
    DaySinceLastOrder FLOAT NOT NULL,
    CashbackAmount FLOAT NOT NULL,
    cleaned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание витрины подготовленных признаков для машинного обучения
CREATE TABLE IF NOT EXISTS features_layer.customer_churn_features (
    CustomerID INTEGER PRIMARY KEY,
    Churn INTEGER NOT NULL,
    Tenure FLOAT NOT NULL,
    CityTier INTEGER NOT NULL,
    WarehouseToHome FLOAT NOT NULL,
    HourSpendOnApp FLOAT NOT NULL,
    NumberOfDeviceRegistered INTEGER NOT NULL,
    SatisfactionScore INTEGER NOT NULL,
    NumberOfAddress INTEGER NOT NULL,
    Complain INTEGER NOT NULL,
    OrderAmountHikeFromlastYear FLOAT NOT NULL,
    CouponUsed FLOAT NOT NULL,
    OrderCount FLOAT NOT NULL,
    DaySinceLastOrder FLOAT NOT NULL,
    CashbackAmount FLOAT NOT NULL,
    -- Новые расчетные признаки (Feature Engineering)
    CashbackPerOrder FLOAT NOT NULL,
    CouponUsageRatio FLOAT NOT NULL,
    IsNewCustomer INTEGER NOT NULL,
    HighRiskComplainScore FLOAT NOT NULL,
    -- Закодированные категориальные признаки (One-Hot Encoding)
    Device_MobilePhone INTEGER NOT NULL,
    Device_Computer INTEGER NOT NULL,
    Payment_DebitCard INTEGER NOT NULL,
    Payment_CreditCard INTEGER NOT NULL,
    Payment_EWallet INTEGER NOT NULL,
    Payment_UPI INTEGER NOT NULL,
    Payment_COD INTEGER NOT NULL,
    Gender_Male INTEGER NOT NULL,
    Cat_LaptopAccessory INTEGER NOT NULL,
    Cat_MobilePhone INTEGER NOT NULL,
    Cat_Fashion INTEGER NOT NULL,
    Cat_Grocery INTEGER NOT NULL,
    Cat_Others INTEGER NOT NULL,
    Marital_Single INTEGER NOT NULL,
    Marital_Married INTEGER NOT NULL,
    Marital_Divorced INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
