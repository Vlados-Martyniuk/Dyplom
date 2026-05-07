# 🚗 AutoPrice — Інтелектуальна система прогнозування вартості авто

> Система збирає дані з українського авторинку rst.ua,
> навчає ML модель і надає веб-інтерфейс для прогнозування ціни автомобіля.

---

## 📋 Зміст

- [Загальна архітектура](#загальна-архітектура)
- [Структура проекту](#структура-проекту)
- [Встановлення](#встановлення)
- [Запуск](#запуск)
- [Модулі](#модулі)
  - [База даних](#база-даних)
  - [Парсер](#парсер)
  - [ML модуль](#ml-модуль)
  - [Backend](#backend)
  - [Frontend](#frontend)
- [Команди](#команди)

---

## Загальна архітектура

**Потік даних:**
1. Парсер збирає оголошення з rst.ua → зберігає в PostgreSQL
2. ML модуль завантажує дані з БД → навчає модель → зберігає в `models/`
3. FastAPI завантажує навчену модель → надає API для прогнозування і статистики
4. Streamlit звертається до FastAPI → відображає результати користувачу

---

## Структура проекту

```
PROJECT/
│
│
├── backend/                    # FastAPI сервер
│   └── routes/
│       ├── __init__.py
│       ├── predict.py          # /api/predict — прогнозування
│       └── stats.py            # /api/stats — статистика
│   ├── __init__.py
│   ├── main.py                 # Ініціалізація FastAPI, CORS
│   ├── schemas.py              # Pydantic моделі (валідація)
│
├── data/
│   └── car_rules.json          # Правила валідації форми (з БД)
│
├── database/                   # Шар роботи з базою даних
│   ├── __init__.py
│   ├── crud.py                 # CRUD операції (читання/запис)
│   ├── db.py                   # Підключення до PostgreSQL (SQLAlchemy)
│   └── models.py               # ORM модель таблиці cars
│
├── frontend/
│   └── app.py                  # Streamlit веб-інтерфейс
│
├── ml/                         # ML модуль
│   ├── __init__.py
│   ├── preprocessor.py         # Підготовка даних, кодування ознак
│   ├── trainer.py              # Навчання XGBoost і LightGBM
│   ├── evaluator.py            # Оцінка моделі, графіки
│   ├── predictor.py            # Передбачення ціни
│   └── train.py                # Точка входу для навчання
│
├── models/                     # Навчені моделі (генеруються автоматично)
│   ├── ice_model.pkl           # XGBoost/LightGBM для ДВЗ
│   ├── ice_encoders.pkl        # OrdinalEncoder для категорій
│   ├── ice_meta.pkl            # Метрики, список ознак
│   ├── electric_model.pkl
│   ├── electric_encoders.pkl
│   └── electric_meta.pkl
│
├── reports/                    # Графіки оцінки моделі (генеруються)
│   ├── ice_evaluation.png
│   └── electric_evaluation.png
│
├── scraper/                    # Модуль парсингу
│   ├── __init__.py
│   ├── parser.py               # Парсер rst.ua (DrissionPage + BeautifulSoup)
│   └── test.py                 # Тести парсера
│
│
├── scripts/
│   │── build_car_rules.py      # Генерація правил валідації форми
│   └── get_cars_data.py        # Запуск парсингу
│
├── run.py                      # Запуск всього одною командою
└── requirements.txt            # Залежності

---

## Встановлення

### 1. Клонувати репозиторій
```bash
git clone <url>
cd Project
```

### 2. Створити віртуальне середовище
```bash
python -m venv env
env\Scripts\activate        # Windows
source env/bin/activate     # Mac/Linux
```

### 3. Встановити залежності
```bash
pip install -r requirements.txt
```

### 4. Налаштувати `.env`
```env
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=autoprice
```

### 5. Створити таблиці в БД
```bash
python -c "from database.db import engine; from database import models; models.Base.metadata.create_all(bind=engine)"
```

---

## Запуск

### Повний цикл з нуля

```bash
# 1. Збір даних (займає кілька годин)
python main_data.py

# 2. Генерація правил валідації форми
python scripts/build_car_rules.py

# 3. Навчання ML моделі
python train.py

# 4. Запуск сервісів
python run.py
```

### Або окремо

```bash
# Бекенд (термінал 1)
uvicorn backend.main:app --reload

# Фронтенд (термінал 2)
streamlit run frontend/app.py
```

**Адреси:**
- Сайт: http://localhost:8501
- API: http://localhost:8000
- Документація API: http://localhost:8000/docs

---

## Модулі

---

### База даних

#### `database/db.py` — підключення до PostgreSQL

```python
# Читає параметри підключення з .env файлу
# Створює SQLAlchemy engine і SessionLocal фабрику сесій

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
```

**Патерн:** Singleton — один engine на весь застосунок.

**Як використовується:**
```python
from database.db import SessionLocal
db = SessionLocal()
# ... робота з БД ...
db.close()
```

---

#### `database/models.py` — структура таблиці

```python
class Car(Base):
    __tablename__ = "cars"
    id            = Column(Integer, primary_key=True)
    rst_id        = Column(Integer, unique=True)   # ID на сайті rst.ua
    brand         = Column(String)                  # Марка: "Toyota"
    model         = Column(String)                  # Модель: "Camry"
    year          = Column(Integer)                 # Рік: 2018
    price_usd     = Column(Float)                   # Ціна в доларах
    mileage       = Column(Integer)                 # Пробіг в км
    engine_volume = Column(Float, nullable=True)    # Об'єм двигуна (немає у електро)
    fuel_type     = Column(String)                  # Бензин/Дизель/Електро/...
    battery_power = Column(Float, nullable=True)    # Тільки для електро (кВт·г)
    range_km      = Column(Integer, nullable=True)  # Тільки для електро (км)
    transmission  = Column(String, nullable=True)   # Механіка/Автомат
    drive_type    = Column(String, nullable=True)   # Передній/Задній/Повний
```

**Чому `nullable=True` для деяких полів:**
- Електромобілі не мають `engine_volume`
- ДВЗ не мають `battery_power` і `range_km`
- Деякі оголошення не вказують `transmission` і `drive_type`

---

#### `database/crud.py` — операції з БД

```python
# Перевірка чи авто вже є в БД (щоб не дублювати)
get_car_by_rst_id(db, rst_id)

# Збереження нового авто
create_car(db, car_data)

# Читання з фільтрами
get_cars_by_brand(db, brand)
```

---

### Парсер

#### `scraper/parser.py` — збір даних з rst.ua

**Технології:**
- `DrissionPage` — керує реальним браузером Chrome (обходить Cloudflare)
- `BeautifulSoup` — парсить HTML структуру сторінки

**Як працює:**

```
1. get_html(url)
   └── Відкриває URL в Chrome через DrissionPage
   └── Перевіряє чи є Cloudflare Turnstile (is_turnstile)
   └── Якщо є — сигналізує користувачу (звук + повідомлення)
   └── Чекає поки людина пройде капчу вручну (wait_for_human)
   └── Повертає HTML сторінки

2. parse_search_page(html)
   └── Знаходить всі посилання на оголошення (regex: _\d+\.html$)
   └── Повертає список URL

3. parse_car_details(html, url)
   └── Витягує бренд і модель з URL структури
   └── Знаходить ціну (regex: \$\s*[\d']+)
   └── Знаходить рік (regex: \b(19|20)\d{2}\b)
   └── Знаходить пробіг (regex: \d{1,3}(?:'\d{3})+\s*km)
   └── Визначає тип палива (FUEL_MAP словник)
   └── Визначає КПП (TRANSMISSION_MAP словник)
   └── Визначає привід (DRIVE_MAP словник)
```

**Чому DrissionPage а не requests:**
Cloudflare блокує звичайні HTTP запити. DrissionPage керує справжнім Chrome — з JS, canvas fingerprint, mouse events — тому Cloudflare не відрізняє від людини.

**Захист від блокування:**
```python
time.sleep(random.uniform(1.0, 2.5))  # випадкова пауза між запитами
```

---

#### `main_data.py` — керування парсингом

```python
CAR_BRANDS = ["toyota", "bmw", "audi", ...]  # список брендів

# Для кожного бренду:
# 1. Формує URL: https://rst.ua/ukr/oldcars/{brand}/{page}.html
# 2. Отримує список посилань на оголошення
# 3. Для кожного оголошення — парсить деталі і зберігає в БД
# 4. Зупиняється після 3 порожніх сторінок підряд (кінець бренду)

# Відновлення після перерви:
start_scraping(start_brand="toyota")  # продовжити з конкретного бренду
```

---

### ML модуль

#### `ml/preprocessor.py` — підготовка даних

**Навіщо потрібен:**
XGBoost не може працювати з текстом ("Toyota", "Бензин") і погано переносить викиди (авто за $1 або 2082 року). Препроцесор вирішує ці проблеми.

**Кроки обробки:**

```
1. load_data_from_db()
   └── pd.read_sql() — швидше ніж ручний цикл по ORM об'єктах

2. preprocess_ice() / preprocess_electric()
   └── Розділяє ДВЗ і електро (різні ознаки)
   └── Фільтрує викиди:
       - ціна: $300 — $250,000
       - пробіг: 0 — 1,000,000 км
       - об'єм: 0.5 — 10.0 л
       - рік: 1990 — 2026
   └── Розумне заповнення пропусків:
       - drive_type по бренду+моделі (BMW→Задній, Audi→Передній)
       - transmission по бренду+моделі
       - fuel_type по бренду

3. encode_features()
   └── OrdinalEncoder замість LabelEncoder
   └── unknown_value=-1 (невідома марка → -1)
   └── encoded_missing_value=-2 (NaN → окрема гілка дерева)
```

**Чому OrdinalEncoder а не LabelEncoder:**
```
LabelEncoder: Audi=1, BMW=2, Daewoo=3
  → Модель думає Daewoo(3) > BMW(2) > Audi(1) — математично неправильно

OrdinalEncoder з unknown_value=-1:
  → Невідомий бренд отримує -1
  → XGBoost навчається що -1 — окрема категорія зі своєю середньою ціною
  → Не підставляє випадковий бренд замість невідомого
```

**Розумне заповнення пропусків (векторизоване):**
```python
# Замість повільного df.apply(lambda row: ...) для кожного рядка
# Використовуємо pandas map() — одна операція на весь датафрейм

mode_by_brand = df.groupby("brand")["drive_type"].agg(lambda x: x.mode()[0])
df["drive_type"] = df["drive_type"].fillna(df["brand"].map(mode_by_brand))
```

---

#### `ml/trainer.py` — навчання моделі


```python
# Навчає XGBoost і LightGBM
# Порівнює по MAE на тестовій вибірці
# Зберігає кращу модель

models_to_try = {
    "XGBoost":  XGBRegressor(n_estimators=1000, learning_rate=0.05, ...),
    "LightGBM": LGBMRegressor(n_estimators=1000, learning_rate=0.05, ...),
}
```

**Розбивка даних:**
```
Всі дані (100%)
├── Train 72% — навчання моделі
├── Val   8%  — early stopping (зупиняємо якщо модель перестає покращуватись)
└── Test  20% — фінальна оцінка (модель ніколи не бачила ці дані)
```

**Метрики:**
- `MAE` (Mean Absolute Error) — середня похибка в доларах. Головна метрика
- `RMSE` — штрафує за великі помилки сильніше ніж MAE
- `R²` — від 0 до 1, наскільки модель пояснює варіацію цін (0.9 = добре)
- `MAPE` — середня похибка у відсотках

**Збережені файли:**
```
models/ice_model.pkl     — навчена модель
models/ice_encoders.pkl  — енкодери для категорій (потрібні при передбаченні)
models/ice_meta.pkl      — метрики, список ознак, список брендів
```

---

#### `ml/evaluator.py` — оцінка якості

Генерує 4 графіки:
```
1. Реальна vs Передбачена ціна
   → Ідеально: всі точки на діагональній лінії
   → Викиди вгорі/внизу = де модель помиляється

2. Розподіл помилок (гістограма)
   → Ідеально: симетрична навколо 0
   → Зсув вліво = модель завищує ціни

3. Важливість ознак
   → Які параметри найбільше впливають на ціну
   → Допомагає зрозуміти логіку моделі

4. MAE по діапазонах цін
   → Де модель точна, а де помиляється
   → Зазвичай дорогі авто мають більшу похибку (мало даних)
```

---

#### `ml/predictor.py` — передбачення ціни

**Патерн:** Facade — простий інтерфейс для складної логіки.

```python
# Зовні виглядає просто:
result = predict_price("Бензин", brand="Toyota", model="Camry", year=2018, ...)

# Всередині:
# 1. Завантажує model.pkl і encoders.pkl
# 2. Створює DataFrame з одного рядка
# 3. Кодує категорії через збережені енкодери
# 4. Впорядковує ознаки у правильному порядку (з meta.pkl)
# 5. Робить передбачення
# 6. Розраховує діапазон ціна ± MAE
```

**Довірчий інтервал:**
```python
# Використовуємо MAE з тренування як міру невизначеності
price_min = price - mae
price_max = price + mae
```

---

#### `ml/train.py` — точка входу

```bash
python train.py               # навчає обидві моделі + оцінка
python train.py --type ice    # тільки ДВЗ
python train.py --type ev     # тільки електро
python train.py --eval        # тільки оцінка (без навчання)
```

---

### Backend

#### `backend/main.py` — FastAPI застосунок

```python
app = FastAPI(title="AutoPrice API")

# CORS — дозволяє Streamlit (localhost:8501) звертатись до API (localhost:8000)
app.add_middleware(CORSMiddleware, allow_origins=["*"], ...)

# Реєстрація роутів
app.include_router(predict.router, prefix="/api/predict")
app.include_router(stats.router,   prefix="/api/stats")
```

---

#### `backend/schemas.py` — валідація даних


```python
class ICEPredictRequest(BaseModel):
    brand: str
    year: int = Field(ge=1985, le=2026)  # ge=greater or equal, le=less or equal
    mileage: int = Field(ge=0, le=1_000_000)
    engine_volume: float = Field(ge=0.5, le=10.0)
    ...
```

FastAPI автоматично:
- Перевіряє типи даних
- Перевіряє діапазони (ge/le)
- Повертає зрозумілу помилку якщо дані невалідні

---

#### `backend/routes/predict.py` — прогнозування

```
POST /api/predict/ice      → predict_price_ice(**data)  → ціна + діапазон
POST /api/predict/electric → predict_price_electric(**data) → ціна + діапазон
```

---

#### `backend/routes/stats.py` — статистика

```
GET /api/stats/overview              → загальна статистика БД
GET /api/stats/by-brand              → топ брендів
GET /api/stats/by-fuel               → розподіл по типу палива
GET /api/stats/by-year               → середня ціна по роках
GET /api/stats/by-transmission       → розподіл по КПП
GET /api/stats/brands-list           → список всіх брендів (для форми)
GET /api/stats/models-list/{brand}   → моделі для бренду (для форми)
GET /api/stats/mileage-vs-price      → дані для scatter plot
GET /api/stats/price-distribution    → розподіл цін (для гістограми)
GET /api/stats/top-models            → топ моделей
```

---

### Frontend

#### `frontend/app.py` — Streamlit інтерфейс

**Як працює Streamlit:**
При кожній взаємодії (клік кнопки, зміна слайдера) Python скрипт
перезапускається повністю зверху донизу. `@st.cache_data` запобігає
повторним API запитам при кожному перезапуску.

**Дві сторінки:**

```
🔮 Прогноз ціни
   └── Форма для ДВЗ або електро
   └── Динамічні поля (марка → моделі → реальні роки/об'єми з car_rules.json)
   └── Валідація: Бензинові авто не можна вибрати як електро
   └── Gauge chart з результатом

📊 Статистика
   └── 5 метрик (кількість, середня ціна, пробіг, електро, ДВЗ)
   └── Топ брендів (горизонтальний bar chart)
   └── Розподіл по паливу (pie chart)
   └── Ціни по роках (area chart)
   └── КПП і топ моделей
   └── Гістограма розподілу цін
   └── 4 метрики (мін/медіана/середня/макс)



**Кешування:**
```python
@st.cache_data(ttl=300)  # кешує на 5 хвилин
def fetch(endpoint: str):
    return requests.get(f"{API}{endpoint}").json()

@st.cache_data  # кешує назавжди (до перезапуску)
def load_car_rules() -> dict:
    with open("data/car_rules.json") as f:
        return json.load(f)
```

---

#### `scripts/build_car_rules.py` — генерація правил форми

**Навіщо:**
Замість запиту до БД при кожному виборі марки/моделі — одноразово
генеруємо JSON файл з реальними параметрами для кожної моделі.

**Важливо:** Дані пропускаються через `preprocess_ice()` і `preprocess_electric()`
перед записом — тому викиди (Skoda Octavia 2082 року) не потраплять у правила.

```python
# Результат:
{
  "Toyota|Camry": {
    "fuel_types":    ["Бензин", "Гібрид"],
    "years":         [2006, 2007, ..., 2023],
    "year_min":      2006,
    "year_max":      2023,
    "engine_volumes": [2.0, 2.5, 3.0, 3.5],
    "transmissions": ["Автомат"],
    "drive_types":   ["Передній", "Повний"]
  }
}
```

### Приклад запиту прогнозування:

```bash
curl -X POST http://localhost:8000/api/predict/ice \
  -H "Content-Type: application/json" \
  -d '{
    "brand": "Toyota",
    "model": "Camry",
    "year": 2018,
    "mileage": 85000,
    "fuel_type": "Бензин",
    "engine_volume": 2.5,
    "transmission": "Автомат",
    "drive_type": "Передній"
  }'
```

### Відповідь:
```json
{
  "price_usd": 12500.0,
  "price_min": 11321.0,
  "price_max": 13679.0,
  "car_type": "ice",
  "model_used": "XGBoost",
  "mae": 1179.0
}
```

---

## Команди

```bash
# Збір даних
python main_data.py

# ML
python train.py                  # навчити обидві моделі
python train.py --type ice       # тільки ДВЗ
python train.py --type ev        # тільки електро
python train.py --eval           # тільки оцінка

# Правила форми
python scripts/build_car_rules.py

# Запуск сервісів
python run.py                    # все одразу
uvicorn backend.main:app --reload  # тільки бекенд
streamlit run frontend/app.py      # тільки фронтенд

# Після нових даних (повний цикл оновлення)
python scripts/build_car_rules.py
python train.py
python run.py
```

---

## Технічний стек

| Компонент | Технологія | Версія |
|-----------|-----------|--------|
| БД | PostgreSQL + SQLAlchemy | 14+ |
| Парсер | DrissionPage + BeautifulSoup | latest |
| ML | XGBoost + LightGBM + scikit-learn | latest |
| Backend | FastAPI + Uvicorn | latest |
| Frontend | Streamlit + Plotly | latest |
| Мова | Python | 3.11+ |

---