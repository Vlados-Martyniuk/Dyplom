from scraper import parser


url = "https://rst.ua/ukr/oldcars/volkswagen/id4/volkswagen_id4_15135620.html" 
html = parser.get_html(url)

if html:
    data = parser.parse_car_details(html, url)
    print("Витягнуті дані:")
    for key, value in data.items():
        print(f"{key}: {value}")
else:
    print("Не вдалося завантажити сторінку") 