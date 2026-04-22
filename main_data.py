import time
import random
import re
from database.db import SessionLocal, engine
from database import models, crud
from scraper import parser

models.Base.metadata.create_all(bind=engine)

CAR_BRANDS =[ "dodge", "fiat", "ford", "geely", "honda", "hyundai", "jeep", "kia", "infiniti",  "lexus", "lada", "mazda", "mercedes", 
             "mitsubishi", "nissan", "opel", "peugeot", "jaguar", "porsche", "renault", "skoda", "ssangyong", "subaru", "suzuki", 
             "toyota", "volkswagen", "volvo", "landrover", "mini", "seat", "saab", "tesla"
]

def start_scraping(start_page=1, target_cars=20000):
    db = SessionLocal()
    cars_saved = 0
    
    print(f"Запуск парсера. Ціль: {target_cars} авто.")

    try:
        for brand in CAR_BRANDS:

            page = start_page
            
            print(f"Початок обробки бренду: {brand}")
            base_url = "https://rst.ua/ukr/oldcars/{}/{}.html"
            
            while cars_saved < target_cars:
                print(f"\n{'='*50}")
                print(f"ОБРОБКА СТОРІНКИ {page} (Всього збережено: {cars_saved}/{target_cars})")
                print(f"{'='*50}")
                
                search_url = base_url.format(brand, page)
                html = parser.get_html(search_url)
                
                if not html:
                    print(f"Не вдалося завантажити сторінку {page}.")
                    print("Можливо, сайт нас тимчасово заблокував. Робимо паузу 60 секунд...")
                    time.sleep(1800)
                        
                    continue
                    
                car_links = parser.parse_search_page(html)
                
                if not car_links:
                    print("Посилань не знайдено. Або ми дійшли до кінця сайту, або змінився дизайн.")
                    break
                    
                print(f"Знайдено {len(car_links)} авто. Перевіряємо базу...")
                
                for link in car_links:
                    rst_id_match = re.search(r'_(\d+)\.html', link)
                    if rst_id_match:
                        rst_id = int(rst_id_match.group(1))
                        existing_car = crud.get_car_by_rst_id(db, rst_id)
                        if existing_car:
                            print(f"Пропуск (вже є в БД): ID {rst_id}")
                            continue
                    
                    car_html = parser.get_html(link)
                    if not car_html:
                        continue
                        
                    car_data = parser.parse_car_details(car_html, link)
                    
                    if car_data.get('brand') and car_data.get('price_usd'):
                        saved_car = crud.create_car(db, car_data)
                        if saved_car:
                            print(f"Збережено: {car_data['brand']} {car_data.get('model')} - ${car_data['price_usd']}")
                            cars_saved += 1
                            
                            if cars_saved >= target_cars:
                                print("\nДОСЯГНУТО ЦІЛЬ АВТОМОБІЛІВ!")
                                return
                    else:
                        print(f"Пропущено (немає ціни/марки): {link}")
                        
                page += 1
                time.sleep(random.uniform(2.0, 4.0))
            
    except KeyboardInterrupt:
        print("\nПарсинг зупинено вручну! Всі дані до цього моменту збережено в БД.")
    finally:
        db.close()
        print("Базу даних закрито.")

if __name__ == "__main__":
    start_scraping(start_page=1, target_cars=100000)