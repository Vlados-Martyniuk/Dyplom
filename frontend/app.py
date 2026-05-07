import streamlit as st
import requests
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import json

API = "http://localhost:8000"

st.set_page_config(
    page_title="AutoPrice — Прогнозування ціни авто",
    page_icon="🚗",
    layout="wide",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    div[data-testid="metric-container"] {
        background: #1e1e2e;
        border: 1px solid #2d2d44;
        border-radius: 12px;
        padding: 16px;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=300)
def fetch(endpoint: str):
    try:
        r = requests.get(f"{API}{endpoint}", timeout=5)
        r.raise_for_status()
        return r.json()
    except requests.ConnectionError:
        st.error("❌ Бекенд не запущений! Запустіть: uvicorn backend.main:app --reload")
        return None
    except Exception as e:
        st.error(f"Помилка API: {e}")
        return None


def post(endpoint: str, payload: dict):
    try:
        r = requests.post(f"{API}{endpoint}", json=payload, timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.HTTPError as e:
        st.error(f"Помилка: {e.response.json().get('detail', str(e))}")
        return None
    except Exception as e:
        st.error(f"Не вдалось з'єднатись з сервером: {e}")
        return None


@st.cache_data
def load_car_rules() -> dict:
    try:
        with open("data/car_rules.json", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        st.warning("⚠️ car_rules.json не знайдено. Запустіть: python generate_car_rules.py")
        return {}


def get_rules(car_rules: dict, brand: str, model: str) -> dict:
    return car_rules.get(f"{brand}|{model}", {})


def show_prediction_result(result: dict):
    st.markdown("---")
    st.subheader("📊 Результат прогнозування")

    c1, c2, c3 = st.columns(3)
    c1.metric("📉 Мінімум",  f"${result['price_min']:,.0f}")
    c2.metric("💰 Прогноз",  f"${result['price_usd']:,.0f}", delta="середня ринкова")
    c3.metric("📈 Максимум", f"${result['price_max']:,.0f}")

    st.info(
        f"🤖 Модель: **{result['model_used']}** | "
        f"📐 Середня похибка: **${result['mae']:,.0f}**"
    )

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=result['price_usd'],
        delta={'reference': result['price_min'], 'increasing': {'color': "#00d4aa"}},
        title={'text': "Прогнозована ціна ($)", 'font': {'size': 18}},
        number={'prefix': "$", 'valueformat': ",.0f"},
        gauge={
            'axis': {
                'range': [result['price_min'] * 0.7, result['price_max'] * 1.3],
                'tickformat': "$,.0f",
            },
            'bar': {'color': "#00d4aa", 'thickness': 0.25},
            'steps': [
                {'range': [result['price_min'] * 0.7, result['price_min']], 'color': "#2d2d44"},
                {'range': [result['price_min'], result['price_max']], 'color': "#1a3a2a"},
                {'range': [result['price_max'], result['price_max'] * 1.3], 'color': "#2d2d44"},
            ],
            'threshold': {
                'line': {'color': "white", 'width': 3},
                'thickness': 0.75,
                'value': result['price_usd'],
            }
        }
    ))
    fig.update_layout(height=280, margin=dict(t=60, b=0, l=30, r=30))
    st.plotly_chart(fig, width="stretch")


st.sidebar.image("https://img.icons8.com/fluency/96/car.png", width=70)
st.sidebar.title("AutoPrice 🚗")
st.sidebar.markdown("Інтелектуальна система прогнозування вартості авто")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Навігація",
    ["🔮 Прогноз ціни", "📊 Статистика"]
)

car_rules = load_car_rules()
brands    = fetch("/api/stats/brands-list") or []

DEFAULT_DRIVES = fetch("/api/predict/drive-types") or ["Передній", "Задній", "Повний"]
DEFAULT_FUELS  = fetch("/api/predict/fuel-types") or["Бензин", "Дизель", "Газ/Бензин", "Гібрид"]
DEFAULT_TRANS  = fetch("/api/predict/transmissions") or["Механіка", "Автомат"]


if page == "🔮 Прогноз ціни":
    st.title("🔮 Прогнозування ціни автомобіля")
    st.markdown("Введіть параметри авто — система розрахує ринкову вартість")

    car_type = st.radio(
        "Тип авто",
        ["🔥 З двигуном (ДВЗ)", "⚡ Електромобіль"],
        horizontal=True,
    )
    st.markdown("---")

    if car_type == "🔥 З двигуном (ДВЗ)":
        col1, col2 = st.columns(2)

        with col1:
            brand = st.selectbox("Марка", brands, key="ice_brand")
            models_list = fetch(f"/api/stats/models-list/{brand}") or []
            model = st.selectbox("Модель", models_list, key="ice_model")
            rules = get_rules(car_rules, brand, model)

            all_fuels = rules.get("fuel_types", [])
            if all_fuels == ["Електро"]:
                st.error(
                    f"⚡ {brand} {model} існує тільки як електромобіль! "
                    "Переключіться на форму електро."
                )
                st.stop()

            years = rules.get("years",[])
            if not years:
                years = list(range(1990, 2027))
                
            if len(years) == 1:
                year = st.selectbox("Рік випуску", options=years, key="ice_year")
            else:
                year = st.select_slider("Рік випуску", options=years, key="ice_year")

            mileage = st.number_input(
                "Пробіг (км)", min_value=0, max_value=1_000_000,
                value=85_000, step=1_000, key="ice_mileage"
            )

        with col2:
            fuel_types =[]
            
            for f in all_fuels:
                if f != "Електро":
                    fuel_types.append(f)

            if not fuel_types:                               
                fuel_types = DEFAULT_FUELS

            fuel_type = st.selectbox("Тип палива", fuel_types, key="ice_fuel")

            volumes = rules.get("engine_volumes", [])
            if volumes:
                engine_volume = st.selectbox(
                    f"Об'єм двигуна (л) — {len(volumes)} варіантів",
                    volumes,
                    key="ice_volume"
                )
            else:
                engine_volume = st.number_input(
                    "Об'єм двигуна (л)",
                    min_value=0.5, max_value=10.0,
                    value=2.0, step=0.1,
                    key="ice_volume_manual"
                )

            
            trans_list = rules.get("transmissions",[])
            if not trans_list:
                trans_list = DEFAULT_TRANS
            transmission = st.selectbox("КПП", trans_list, key="ice_trans")

            drive_list = rules.get("drive_types",[])
            if not drive_list:
                drive_list = DEFAULT_DRIVES
            drive_type = st.selectbox("Привід", drive_list, key="ice_drive")

        st.markdown("---")
        if st.button("🔮 Розрахувати ціну", width="stretch", type="primary"):
            with st.spinner("Розраховуємо..."):
                result = post("/api/predict/ice", {
                    "brand": brand, "model": model,
                    "year": year, "mileage": mileage,
                    "fuel_type": fuel_type,
                    "engine_volume": float(engine_volume),
                    "transmission": transmission,
                    "drive_type": drive_type,
                })
            if result:
                show_prediction_result(result)

    else:
        col1, col2 = st.columns(2)

        with col1:
            brand = st.selectbox("Марка", brands, key="ev_brand")
            models_list = fetch(f"/api/stats/models-list/{brand}") or []
            model = st.selectbox("Модель", models_list, key="ev_model")
            rules = get_rules(car_rules, brand, model)

            fuel_types = rules.get("fuel_types", [])
            if fuel_types and "Електро" not in fuel_types:
                st.error(
                    f"🔥 {brand} {model} не існує як електромобіль! "
                    "Переключіться на форму ДВЗ."
                )
                st.stop()

            years = rules.get("years",[])
            if not years:
                years = list(range(1990, 2027))
                
            if len(years) == 1:
                year = st.selectbox("Рік випуску", options=years, key="ev_year")
            else:
                year = st.select_slider("Рік випуску", options=years, key="ev_year")

            mileage = st.number_input(
                "Пробіг (км)", min_value=0, max_value=500_000,
                value=45_000, step=1_000, key="ev_mileage"
            )

        with col2:
            battery_list = rules.get("battery_powers",[])
            
            if len(battery_list) > 0:
                min_bat = min(battery_list)
                max_bat = max(battery_list)

                if min_bat >= max_bat:
                    max_bat = min_bat + 1
                    
                def_bat = battery_list[len(battery_list) // 2]
            else:
                min_bat, max_bat, def_bat = 10, 200, 75

            battery_power = st.number_input(
                "Ємність батареї (кВт·г)", 
                min_value=int(min_bat), 
                max_value=int(max_bat),
                value=int(def_bat), 
                step=5, 
                key="ev_battery"
            )

            range_list = rules.get("range_kms",[])
            
            if len(range_list) > 0:
                min_range = min(range_list)
                max_range = max(range_list)
                if min_range >= max_range:
                    max_range = min_range + 1
                    
                def_range = range_list[len(range_list) // 2]
            else:
                min_range, max_range, def_range = 50, 1000, 400

            range_km = st.number_input(
                "Запас ходу (км)", 
                min_value=int(min_range), 
                max_value=int(max_range),
                value=int(def_range), 
                step=10, 
                key="ev_range"
            )
            
            drive_list = rules.get("drive_types",[])
            if not drive_list:
                drive_list = DEFAULT_DRIVES
            drive_type = st.selectbox("Привід", drive_list, key="ev_drive")

        st.markdown("---")
        if st.button("🔮 Розрахувати ціну", width="stretch", type="primary"):
            with st.spinner("Розраховуємо..."):
                result = post("/api/predict/electric", {
                    "brand": brand, "model": model,
                    "year": year, "mileage": mileage,
                    "battery_power": battery_power,
                    "range_km": range_km,
                    "drive_type": drive_type,
                })
            if result:
                show_prediction_result(result)



elif page == "📊 Статистика":
    st.title("📊 Статистика бази даних")

    overview = fetch("/api/stats/overview")
    if overview:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("🚗 Всього авто",     f"{overview['total_cars']:,}")
        c2.metric("💰 Середня ціна",    f"${overview['avg_price_usd']:,.0f}")
        c3.metric("📍 Середній пробіг", f"{overview['avg_mileage']:,.0f} км")
        c4.metric("⚡ Електро",          f"{overview['electric_count']:,}")
        c5.metric("🔥 ДВЗ",             f"{overview['ice_count']:,}")

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🏆 Топ брендів")
        by_brand = fetch("/api/stats/by-brand")
        if by_brand:
            df = pd.DataFrame(by_brand)
            fig = px.bar(
                df, x="count", y="brand", orientation="h",
                color="avg_price", color_continuous_scale="Viridis",
                labels={"count": "Кількість", "brand": "Бренд", "avg_price": "Ср. ціна $"},
            )
            fig.update_layout(height=420, yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, width="stretch")

    with col2:
        st.subheader("⛽ Тип палива")
        by_fuel = fetch("/api/stats/by-fuel")
        if by_fuel:
            df = pd.DataFrame(by_fuel)
            fig = px.pie(
                df, values="count", names="fuel_type",
                color_discrete_sequence=px.colors.qualitative.Set3,
                hole=0.4,
            )
            fig.update_layout(height=420)
            st.plotly_chart(fig, width="stretch")

    st.subheader("📅 Середня ціна по роках")
    by_year = fetch("/api/stats/by-year")
    if by_year:
        df = pd.DataFrame(by_year)
        fig = px.area(
            df, x="year", y="avg_price",
            color_discrete_sequence=["#00d4aa"],
            labels={"year": "Рік", "avg_price": "Середня ціна ($)"},
        )
        fig.update_layout(height=320)
        st.plotly_chart(fig, width="stretch")

    col3, col4, col5 = st.columns(3)

    with col3:
        st.subheader("⚙️ Тип КПП")
        by_trans = fetch("/api/stats/by-transmission")
        if by_trans:
            df = pd.DataFrame(by_trans)
            fig = px.bar(
                df, x="transmission", y="count",
                color="avg_price", color_continuous_scale="Blues",
                labels={"count": "Кількість", "transmission": "КПП", "avg_price": "Ср. ціна $"},
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, width="stretch")

    with col4:
        st.subheader("🏅 Топ моделей")
        top_models = fetch("/api/stats/top-models")
        if top_models:
            df = pd.DataFrame(top_models)
            df["Авто"] = df["brand"] + " " + df["model"]
            fig = px.bar(
                df, x="count", y="Авто", orientation="h",
                color="avg_price", color_continuous_scale="Plasma",
                labels={"count": "Кількість", "avg_price": "Ср. ціна $"},
            )
            fig.update_layout(height=300, yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, width="stretch")

    with col5:
        st.subheader("🚘 Тип приводу")
        by_drive = fetch("/api/stats/by-drive")
        if by_drive:
            df = pd.DataFrame(by_drive)
            fig = px.pie(
                df, values="count", names="drive_type",
                color_discrete_sequence=px.colors.qualitative.Set3,
                hole=0.4,
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, width="stretch")

    st.subheader("💰 Розподіл цін")
    prices = fetch("/api/stats/price-distribution")
    if prices:
        fig = px.histogram(
            x=prices, nbins=60,
            color_discrete_sequence=["#00d4aa"],
            labels={"x": "Ціна ($)", "y": "Кількість авто"},
        )
        fig.update_layout(height=320)
        st.plotly_chart(fig, width="stretch")

        c1, c2, c3, c4 = st.columns(4)
        sorted_prices = sorted(prices)
        c1.metric("Мінімальна",  f"${min(prices):,.0f}")
        c2.metric("Медіанна",    f"${sorted_prices[len(prices)//2]:,.0f}")
        c3.metric("Середня",     f"${sum(prices)/len(prices):,.0f}")
        c4.metric("Максимальна", f"${max(prices):,.0f}")
