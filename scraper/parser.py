from bs4 import BeautifulSoup
from DrissionPage import ChromiumPage, ChromiumOptions
import re
import time
import random
import winsound  

FUEL_MAP = {
    'газ': 'Газ/Бензин',
    'бензин': 'Бензин',
    'дизель': 'Дизель',
    'електро': 'Електро',
    'гібрид': 'Гібрид'
}

TRANSMISSION_MAP = {
    'автомат': 'Автомат',
    'типтроник': 'Автомат',
    'варіатор': 'Автомат',
    'робот': 'Автомат',
    'механіка': 'Механіка',
    'ручна': 'Механіка'
}

DRIVE_MAP = {
    'передній пр': 'Передній',
    'задній пр': 'Задній',
    'повний пр': 'Повний',
    '4x4': 'Повний'
}


co = ChromiumOptions()
page = ChromiumPage(co)


def _alert_user():
    print("\n" + "!"*55)
    print("  Перейдіть у вікно браузера і пройдіть капчу вручну.")
    print("  Парсер автоматично продовжить після проходження.")
    print("!"*55 + "\n")

    try:
        for _ in range(8):
            winsound.PlaySound("SystemHand", winsound.SND_ALIAS)
            time.sleep(1.5)
    except Exception:
        pass  

def is_turnstile(page: ChromiumPage) -> bool:
    
    title = page.title.lower()
    if "just a moment" in title or "attention required" in title:
        return True

    html_lower = page.html.lower()
    if "триває перевірка безпеки" in html_lower or "зловмисних ботів" in html_lower:
        return True

    return False

def wait_for_human(page: ChromiumPage, timeout: int = 120) -> bool:
    _alert_user()

    start = time.time()
    while time.time() - start < timeout:
        time.sleep(1)

        if not is_turnstile(page):
            if "just a moment" not in page.html.lower():
                print("Перевірку пройдено! Продовжуємо парсинг...")
                time.sleep(1.5)  
                return True

        elapsed = int(time.time() - start)
        if elapsed % 15 == 0 and elapsed > 0:
            remaining = timeout - elapsed
            print(f"Очікування проходження капчі... залишилось {remaining}с")

    print("Час очікування вичерпано (2 хв). Пропускаємо сторінку.")
    return False

def get_html(url: str, retries: int = 3):

    for attempt in range(retries):
        try:
            time.sleep(random.uniform(1.0, 2.0))
            
            page.get(url)
            
            if is_turnstile(page):
                success = wait_for_human(page, timeout=120)
                if success:
                    print(f"Перезавантажую: {url}")
                    time.sleep(2)
                else:
                    raise Exception("Cloudflare не пройдено вчасно")
                    
            return page.html
            
        except Exception as e:
            print(f"Збій мережі (Спроба {attempt + 1}/{retries}): {e}")
            print("Чекаємо 5 секунд перед повтором...")
            time.sleep(5)
        
    print(f"Не вдалося завантажити сторінку після {retries} спроб.")
    return None

def parse_search_page(html: str):
    soup = BeautifulSoup(html, 'lxml')
    car_links = set()

    for link_tag in soup.find_all('a', href=True):
        href = link_tag['href']

        if re.search(r'_\d+\.html$', href):
            if href.startswith('/'):
                full_link = "https://rst.ua" + href
            elif href.startswith('http'):
                full_link = href
            else:
                full_link = "https://rst.ua/" + href

            car_links.add(full_link)

    return list(car_links)

def find_value(text, mapping):
    for key, value in mapping.items():
        if key in text:
            return value
    return None

def parse_car_details(html: str, url: str):
    soup = BeautifulSoup(html, 'lxml')

    data = {
        "link": url,
        "rst_id": None,
        "brand": None,
        "model": None,
        "year": None,
        "price_usd": None,
        "mileage": None,
        "engine_volume": None,
        "fuel_type": None,
        "battery_power": None,
        "range_km": None,
        "transmission": None,
        "drive_type": None,
    }

    try:

        id_match = re.search(r'_(\d+)\.html', url)
        if id_match:
            data['rst_id'] = int(id_match.group(1))

        parts = [p for p in url.split('/') if p]
        if len(parts) >= 3:
            data['brand'] = parts[-3].capitalize()
            data['model'] = parts[-2].capitalize()


        main_container = soup.select_one('div.col-12.col-lg-8.p-0')
        
        area_to_search = main_container if main_container else soup

        text_blocks = [
            tag.text.strip()
            for tag in area_to_search.find_all(['li', 'div', 'span', 'h1', 'p'])
            if tag.text.strip()
        ]

        for text in text_blocks:
            text_lower = text.lower()

            if data['price_usd'] is None:
                price_match = re.search(r'\$\s*([\d\']+)', text)
                if price_match:
                    price_str = price_match.group(1).replace("'", "")
                    if price_str.isdigit():
                        data['price_usd'] = float(price_str)

            if data['year'] is None:
                year_match = re.search(r'\b(19\d{2}|20\d{2})\b', text)
                if year_match:
                    data['year'] = int(year_match.group(1))

            if data['mileage'] is None:
                mileage_match = re.search(
                    r"(\d{1,3}(?:'\d{3})+)\s*(km|км)",
                    text_lower
                )
                if mileage_match:
                    m_str = mileage_match.group(1)
                    data['mileage'] = int(m_str.replace("'", ""))

            if data['fuel_type'] is None:
                fuel = find_value(text_lower, FUEL_MAP)
                if fuel:
                    data['fuel_type'] = fuel

                    if fuel == 'Електро':
                        data['engine_volume'] = None
                        data['transmission'] = 'Автомат'

            if data['engine_volume'] is None and data.get('fuel_type') != 'Електро':
                vol_match = re.search(r'(\d+\.\d+)', text)

                if vol_match:
                    data['engine_volume'] = float(vol_match.group(1))

            if data['battery_power'] is None:
                bat_match = re.search(r'(\d+)\s*(квт|kwh)', text_lower)
                if bat_match:
                    data['battery_power'] = int(bat_match.group(1))
                    data['fuel_type'] = 'Електро'
                    data['engine_volume'] = None
                    data['transmission'] = 'Автомат'


            if data['range_km'] is None:
                range_match = re.search(r'(\d+)\s*км.*(запас|range)', text_lower)
                if range_match:
                    val = int(range_match.group(1))
                    if 30 <= val <= 1000:
                        data['range_km'] = val

            if data['transmission'] is None:
                transmission = find_value(text_lower, TRANSMISSION_MAP)
                if transmission:
                    data['transmission'] = transmission

            if data['drive_type'] is None:
                drive = find_value(text_lower, DRIVE_MAP)
                if drive:
                    data['drive_type'] = drive

    except Exception as e:
        print(f"Помилка обробки: {e}")

    return data