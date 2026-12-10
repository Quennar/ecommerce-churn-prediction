# Использование официального облегченного образа Python 3.11
FROM python:3.11-slim

# Установка рабочей директории внутри контейнера
WORKDIR /app

# Отключение буферизации вывода Python для мгновенного отображения логов в Docker
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Установка системных библиотек, необходимых для работы psycopg2 и ML-моделей
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Копирование списка зависимостей и установка Python-библиотек
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование исходного кода API, Feature Store, стриминга и обученных моделей
COPY api/ ./api/
COPY src/ ./src/
COPY streaming/ ./streaming/
COPY models/ ./models/

# Открытие порта для REST API сервиса
EXPOSE 8000

# Запуск FastAPI-приложения через Uvicorn
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]