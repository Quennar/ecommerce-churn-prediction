import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Загрузка переменных окружения и создание подключения к PostgreSQL
load_dotenv()
DB_URL = (
    f"postgresql://{os.getenv('POSTGRES_USER', 'postgres')}:"
    f"{os.getenv('POSTGRES_PASSWORD', 'postgres')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB', 'ecommerce_churn')}"
)
engine = create_engine(DB_URL)


# Выполнение полного цикла очистки данных и генерации признаков (Raw -> Cleaned -> Features)
def run_etl() -> None:
    # Чтение сырых данных из слоя raw_layer
    df = pd.read_sql("SELECT * FROM raw_layer.customer_churn_raw", engine)
    df = df.drop(columns=["loaded_at"], errors="ignore")

    # Удаление полных дубликатов и дубликатов по идентификатору клиента
    df_clean = df.drop_duplicates().drop_duplicates(subset=["customerid"], keep="first").copy()

    # Унификация неявных дубликатов в категориальных признаках
    df_clean["preferredlogindevice"] = df_clean["preferredlogindevice"].replace({"Phone": "Mobile Phone"})
    df_clean["preferredpaymentmode"] = df_clean["preferredpaymentmode"].replace({
        "CC": "Credit Card",
        "COD": "Cash on Delivery"
    })
    df_clean["preferedordercat"] = df_clean["preferedordercat"].replace({"Mobile": "Mobile Phone"})

    # Заполнение пропусков в числовых признаках медианными значениями
    num_cols_with_na = [
        "tenure", "warehousetohome", "hourspendonapp",
        "orderamounthikefromlastyear", "couponused", "ordercount", "daysincelastorder"
    ]
    for col in num_cols_with_na:
        df_clean[col] = df_clean[col].fillna(df_clean[col].median())

    # Ограничение выбросов по 1% и 99% перцентилям без потери строк
    outlier_cols = ["tenure", "warehousetohome", "ordercount", "daysincelastorder", "cashbackamount"]
    for col in outlier_cols:
        lower_cap = df_clean[col].quantile(0.01)
        upper_cap = df_clean[col].quantile(0.99)
        df_clean[col] = df_clean[col].clip(lower=lower_cap, upper=upper_cap)

    # Запись очищенных данных в слой cleaned_layer
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE cleaned_layer.customer_churn_cleaned;"))
    df_clean.to_sql(
        name="customer_churn_cleaned",
        con=engine,
        schema="cleaned_layer",
        if_exists="append",
        index=False
    )

    # Расчет новых поведенческих и финансовых признаков
    df_features = df_clean.copy()
    df_features["cashbackperorder"] = (df_features["cashbackamount"] / (df_features["ordercount"] + 1)).round(4)
    df_features["couponusageratio"] = (df_features["couponused"] / (df_features["ordercount"] + 1)).round(4)
    df_features["isnewcustomer"] = (df_features["tenure"] <= 3).astype(int)
    df_features["highriskcomplainscore"] = (df_features["complain"] * (6 - df_features["satisfactionscore"])).astype(float)

    # Бинарное кодирование категориальных признаков (One-Hot Encoding)
    df_features["device_mobilephone"] = (df_features["preferredlogindevice"] == "Mobile Phone").astype(int)
    df_features["device_computer"] = (df_features["preferredlogindevice"] == "Computer").astype(int)

    df_features["payment_debitcard"] = (df_features["preferredpaymentmode"] == "Debit Card").astype(int)
    df_features["payment_creditcard"] = (df_features["preferredpaymentmode"] == "Credit Card").astype(int)
    df_features["payment_ewallet"] = (df_features["preferredpaymentmode"] == "E wallet").astype(int)
    df_features["payment_upi"] = (df_features["preferredpaymentmode"] == "UPI").astype(int)
    df_features["payment_cod"] = (df_features["preferredpaymentmode"] == "Cash on Delivery").astype(int)

    df_features["gender_male"] = (df_features["gender"] == "Male").astype(int)

    df_features["cat_laptopaccessory"] = (df_features["preferedordercat"] == "Laptop & Accessory").astype(int)
    df_features["cat_mobilephone"] = (df_features["preferedordercat"] == "Mobile Phone").astype(int)
    df_features["cat_fashion"] = (df_features["preferedordercat"] == "Fashion").astype(int)
    df_features["cat_grocery"] = (df_features["preferedordercat"] == "Grocery").astype(int)
    df_features["cat_others"] = (df_features["preferedordercat"] == "Others").astype(int)

    df_features["marital_single"] = (df_features["maritalstatus"] == "Single").astype(int)
    df_features["marital_married"] = (df_features["maritalstatus"] == "Married").astype(int)
    df_features["marital_divorced"] = (df_features["maritalstatus"] == "Divorced").astype(int)

    # Удаление исходных текстовых столбцов и запись витрины в features_layer
    cols_to_drop = [
        "preferredlogindevice", "preferredpaymentmode", "gender",
        "preferedordercat", "maritalstatus"
    ]
    df_features = df_features.drop(columns=cols_to_drop)

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE features_layer.customer_churn_features;"))
    df_features.to_sql(
        name="customer_churn_features",
        con=engine,
        schema="features_layer",
        if_exists="append",
        index=False
    )

    # Сохранение локальной копии подготовленного набора данных
    os.makedirs("data/processed", exist_ok=True)
    df_features.to_csv("data/processed/customer_features.csv", index=False)
    print(f"ETL-пайплайн успешно выполнен. Обработано строк: {len(df_features)}")


# Точка входа для запуска скрипта из командной строки
if __name__ == "__main__":
    run_etl()