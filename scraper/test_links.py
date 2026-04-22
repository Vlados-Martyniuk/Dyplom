from scraper import parser

def test_search_page():
    page = 1
    search_url = "https://rst.ua/ukr/oldcars/{page}.html"
    
    print(f"Завантажуємо сторінку пошуку: {search_url}")
    print("Чекаємо 1-2 секунди, щоб не заблокували...")
    
    html = parser.get_html(search_url)

    if html:
        car_links = parser.parse_search_page(html)
        print(f"Розмір HTML: {len(html)} символів")

        
        print(f"\n✅ Успіх! Знайдено {len(car_links)} автомобілів на сторінці.")
        print("-" * 50)
        
        for i, link in enumerate(car_links):
            print(f"{i}. {link}")
            
    else:
        print("❌ Не вдалося завантажити сторінку пошуку. Перевірте інтернет або URL.")

if __name__ == "__main__":
    test_search_page()