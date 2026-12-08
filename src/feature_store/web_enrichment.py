import logging
from datetime import datetime
import requests
from bs4 import BeautifulSoup

# Настройка логирования для модуля внешнего обогащения
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def fetch_ecommerce_context_index() -> dict:
    """Получение внешнего контекстного показателя через парсинг веб-страницы (ЦБ РФ)."""
    url = "https://cbr.ru"
    headers = {"User-Agent": "Mozilla/5.0"}

    # Установка резервного значения на случай недоступности внешнего сайта
    usd_rate = 90.0
    source_status = "fallback"

    try:
        # Загрузка HTML-страницы с официальными курсами валют
        response = requests.get(url, headers=headers, timeout=5)
        response.raise_for_status()

        # Разбор HTML-таблицы и поиск строки с курсом доллара США
        soup = BeautifulSoup(response.text, "html.parser")
        rows = soup.find_all("tr")

        for row in rows:
            cols = [col.get_text(strip=True) for col in row.find_all("td")]
            if len(cols) >= 5 and cols[1] == "USD":
                usd_rate = float(cols[4].replace(",", "."))
                source_status = "live_scraped"
                break

        logger.info("Внешний показатель успешно получен (%s): USD = %.2f", source_status, usd_rate)
    except Exception as exc:
        logger.warning("Ошибка парсинга веб-страницы (%s). Использовано резервное значение.", exc)

    # Расчет нормализованного индекса покупательной активности для e-commerce
    purchasing_index = round(100.0 / usd_rate, 4)

    return {
        "usd_rate": usd_rate,
        "external_purchasing_index": purchasing_index,
        "source_status": source_status,
        "scraped_at": datetime.utcnow().isoformat()
    }


if __name__ == "__main__":
    # Тестовый запуск модуля обогащения признаков
    print(fetch_ecommerce_context_index())