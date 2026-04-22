from curl_cffi import requests
from bs4 import BeautifulSoup
import re
import time
import random

HEADERS = {
    "User-Agent": "'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'"
}

COOKIES = {
    "cf_clearance": "OtkEiHlpmEM3.kNjTzrfvGtywl77_Fshl8Vz_zq1hP8-1776842497-1.2.1.1-EgDAMwQ7H4zr0FkT9TveBeZ6pwidS0jvMMI5iLr0e90u2noyEiJO.uZ5YVflYA8VqOPRkTiAew6rQJWLF76uTk45W1SduIBnKPo1xhN7_MdVVUrndgoJcJL6HenRAgro_zsyO6yqxP_BUPt4.19MmKGThmBeR1WfOlayYOwWJp9QsSZpGnB646sSaLsDW1aAoqt_aYGIUNgQG7OZq3Q7gccwL.QJZUZAjdpbYtEC1wRPo.z3MQBHivxRiNjgkP9osf9qvVYuC9ekcrTSJ7h8Xrl8uOHshMUYobuqg.Y65cPnRg91oxkHyzL8DEmPvt8eNemC8yQzpxQ67PUxGu02Vg"
}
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

def get_html(url: str, retries: int = 3):

    for attempt in range(retries):
        try:
            time.sleep(random.uniform(1.5, 3.5))
            

            response = requests.get(
                url, 
                headers=HEADERS,
                cookies=COOKIES,
                impersonate="chrome120", 
                timeout=15
            )
            response.encoding = 'windows-1251'
            
            if response.status_code == 200:
                return response.text
                
            if response.status_code == 403:
                print("Сайт видав 403 Forbidden (Блокування IP).")
                return None
                
            return None
            
        except requests.errors.RequestsError as e:
            print(f"Збій мережі (Спроба {attempt + 1}/{retries}): {e}")
            print("Чекаємо 5 секунд перед повтором...")
            time.sleep(5)
            
        except Exception as e:
            print(f" Невідома помилка: {e}")
            return None
        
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