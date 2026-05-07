import pickle
import pandas as pd
import numpy as np
from ml.preprocessor import encode_features, load_encoders

MODELS_DIR = "models"


def _load(car_type: str):
    with open(f"{MODELS_DIR}/{car_type}_model.pkl", "rb") as f:
        model = pickle.load(f)
    encoders = load_encoders(f"{MODELS_DIR}/{car_type}_encoders.pkl")
    with open(f"{MODELS_DIR}/{car_type}_meta.pkl", "rb") as f:
        meta = pickle.load(f)
    return model, encoders, meta


def predict_price_ice(
    brand: str,
    model: str,
    year: int,
    mileage: int,
    fuel_type: str,
    engine_volume: float,
    transmission: str = "Механіка",
    drive_type: str = "Передній",
) -> dict:
    ml_model, encoders, meta = _load("ice")

    row = pd.DataFrame([{
        "brand":         brand,
        "model":         model,
        "year":          year,
        "mileage":       mileage,
        "fuel_type":     fuel_type,
        "engine_volume": engine_volume,
        "transmission":  transmission,
        "drive_type":    drive_type,
    }])

    cat_cols = ["brand", "model", "fuel_type", "transmission", "drive_type"]
    row_enc, _ = encode_features(row, cat_cols, encoders=encoders, fit=False)

    row_enc = row_enc[meta["features"]]

    price = float(ml_model.predict(row_enc)[0])
    price = max(300.0, price)

    confidence = meta["metrics"]["MAE"]

    return {
        "price_usd":  round(price, 2),
        "price_min":  round(max(0, price - confidence), 2),
        "price_max":  round(price + confidence, 2),
        "car_type":   "ice",
        "model_used": meta["model_name"],
        "mae":        round(confidence, 2),
        "input": {
            "brand": brand, "model": model, "year": year,
            "mileage": mileage, "fuel_type": fuel_type,
            "engine_volume": engine_volume,
            "transmission": transmission, "drive_type": drive_type,
        },
    }


def predict_price_electric(
    brand: str,
    model: str,
    year: int,
    mileage: int,
    battery_power: float = None,
    range_km: int = None,
    drive_type: str = "Передній",
) -> dict:
    ml_model, encoders, meta = _load("electric")

    row = pd.DataFrame([{
        "brand":         brand,
        "model":         model,
        "year":          year,
        "mileage":       mileage,
        "battery_power": battery_power if battery_power is not None else 60.0,
        "range_km":      range_km if range_km is not None else 350,
        "drive_type":    drive_type,
    }])

    cat_cols = ["brand", "model", "drive_type"]
    row_enc, _ = encode_features(row, cat_cols, encoders=encoders, fit=False)
    row_enc = row_enc[meta["features"]]

    price = float(ml_model.predict(row_enc)[0])
    price = max(1000.0, price)

    confidence = meta["metrics"]["MAE"]

    return {
        "price_usd":  round(price, 2),
        "price_min":  round(max(0, price - confidence), 2),
        "price_max":  round(price + confidence, 2),
        "car_type":   "electric",
        "model_used": meta["model_name"],
        "mae":        round(confidence, 2),
        "input": {
            "brand": brand, "model": model, "year": year,
            "mileage": mileage, "battery_power": battery_power,
            "range_km": range_km, "drive_type": drive_type,
        },
    }


def predict_price(fuel_type: str, **kwargs) -> dict:
    
    if fuel_type == "Електро":
        return predict_price_electric(**kwargs)
    return predict_price_ice(fuel_type=fuel_type, **kwargs)


def format_prediction(result: dict) -> str:
    inp  = result["input"]
    name = f"{inp['brand']} {inp['model']} {inp['year']}"

    lines = [
        f"\n{'='*48}",
        f"  Авто:     {name}",
        f"  Пробіг:   {inp['mileage']:,} км",
    ]

    if result["car_type"] == "ice":
        lines.append(f"  Двигун:   {inp['engine_volume']} л  {inp['fuel_type']}")
        lines.append(f"  КПП:      {inp['transmission']}")
        lines.append(f"  Привід:   {inp['drive_type']}")
    else:
        lines.append(f"  Батарея:  {inp.get('battery_power')} кВт·г")
        lines.append(f"  Запас:    {inp.get('range_km')} км")
        lines.append(f"  Привід:   {inp['drive_type']}")

    lines += [
        f"{'─'*48}",
        f"  💰 Ціна:   ${result['price_usd']:>10,.0f}",
        f"  📉 Мін:    ${result['price_min']:>10,.0f}",
        f"  📈 Макс:   ${result['price_max']:>10,.0f}",
        f"  📐 MAE:    ${result['mae']:>10,.0f}",
        f"  🤖 Модель: {result['model_used']}",
        f"{'='*48}\n",
    ]

    return "\n".join(lines)