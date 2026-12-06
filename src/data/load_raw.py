import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Загрузка переменных окружения и настройка подключения к PostgreSQL
load_dotenv()
DB_URL = (
    f"postgresql://{os.getenv('POSTGRES_USER', 'postgres')}:"
    f"{os.getenv('POSTGRES_PASSWORD', 'postgres')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB', 'ecommerce_churn')}"
)
engine = create_engine(DB_URL)

# Выполнение SQL-скрипта для создания схем и таблиц в PostgreSQL
def init_database(schema_path: str) -> None:
    with open(schema_path, "r", encoding="utf-8-sig") as file:
        sql_script = file.read()
    with engine.begin() as connection:
        for statement in sql_script.split(";"):
            if statement.strip():
                connection.execute(text(statement))

# Чтение исходного Excel-файла и приведение имен столбцов к нижнему регистру
def read_raw_dataset(file_path: str) -> pd.DataFrame:
    df = pd.read_excel(file_path, sheet_name="E Comm")
    df.columns = [col.strip().lower() for col in df.columns]
    return df

# Очистка таблицы Raw перед загрузкой и запись необработанных данных
def load_to_raw(df: pd.DataFrame) -> None:
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE raw_layer.customer_churn_raw;"))
    df.to_sql(
        name="customer_churn_raw",
        con=engine,
        schema="raw_layer",
        if_exists="append",
        index=False,
    )

# Запуск инициализации структуры БД и загрузки данных в слой Raw
if __name__ == "__main__":
    init_database("sql/schema.sql")
    raw_df = read_raw_dataset("data/raw/E Commerce Dataset.xlsx")
    load_to_raw(raw_df)
    print(f"Загрузка завершена. Добавлено строк в raw_layer.customer_churn_raw: {len(raw_df)}")
