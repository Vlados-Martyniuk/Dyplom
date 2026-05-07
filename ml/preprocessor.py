import pandas as pd
import numpy as np
import pickle
import os
from sklearn.preprocessing import OrdinalEncoder
from database.db import SessionLocal
from database.models import Car


def load_data_from_db() -> pd.DataFrame:

    db = SessionLocal()
    try:
        query = db.query(Car).filter(Car.price_usd.isnot(None))
        df = pd.read_sql(query.statement, db.get_bind())

        return df
    finally:
        db.close()

def smart_fillna(df: pd.DataFrame, col: str, group_col: str, fallback: str) -> pd.DataFrame:
    
    mode_by_group = (
        df.dropna(subset=[col])
        .groupby(group_col)[col]
        .agg(lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else np.nan)
    )
 
    df[col] = df[col].fillna(df[group_col].map(mode_by_group))
    df[col] = df[col].fillna(fallback)
    return df
 
def smart_fillna_two_levels(
    df: pd.DataFrame, col: str,
    group1: str, group2: str,
    fallback: str,
) -> pd.DataFrame:
    
    mode_by_model = (
        df.dropna(subset=[col])
        .groupby([group1, group2])[col]
        .agg(lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else np.nan)
    )
 
    mode_by_brand = (
        df.dropna(subset=[col])
        .groupby(group1)[col]
        .agg(lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else np.nan)
    )
 
    temp_keys = pd.Series(list(zip(df[group1], df[group2])), index=df.index)
    df[col] = df[col].fillna(temp_keys.map(mode_by_model))
    df[col] = df[col].fillna(df[group1].map(mode_by_brand))
    df[col] = df[col].fillna(fallback)

    return df

def smart_fillna_numeric_two_levels(
    df: pd.DataFrame, col: str, group1: str, group2: str
) -> pd.DataFrame:
    
    df[col] = df[col].fillna(df.groupby([group1, group2])[col].transform('median'))
    df[col] = df[col].fillna(df.groupby(group1)[col].transform('median'))
    df[col] = df[col].fillna(df[col].median())
    
    return df

ICE_CAT_COLS = ["brand", "model", "fuel_type", "transmission", "drive_type"]
ICE_NUM_COLS = ["year", "mileage", "engine_volume"]

def preprocess_ice(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df["fuel_type"] != "Електро"].copy()

    cols = ICE_CAT_COLS + ICE_NUM_COLS + ["price_usd"]
    df = df[[c for c in cols if c in df.columns]].copy()

    df = df.dropna(subset=["price_usd"])

    df = df[df["price_usd"].between(300, 250_000)]
    df = df[df["mileage"].between(0, 1_000_000)]
    df = df[df["engine_volume"].between(0.5, 6.5)]
    df = df[df["year"].between(1985, 2026)]

    df = smart_fillna_two_levels(df, "transmission", "brand", "model", "Механіка")
    df = smart_fillna_two_levels(df, "drive_type", "brand", "model", "Передній")
    df = smart_fillna(df, "fuel_type", "brand", "Бензин")

    for col, min_count in [("brand", 30), ("model", 10)]:
        counts = df[col].value_counts()
        df = df[df[col].isin(counts[counts >= min_count].index)]

    df = df.reset_index(drop=True)
    return df

EV_CAT_COLS = ["brand", "model", "drive_type"]
EV_NUM_COLS = ["year", "mileage", "battery_power", "range_km"]

def preprocess_electric(df: pd.DataFrame) -> pd.DataFrame:
    df = df[df["fuel_type"] == "Електро"].copy()

    cols = EV_CAT_COLS + EV_NUM_COLS + ["price_usd"]
    df = df[[c for c in cols if c in df.columns]].copy()

    df = df.dropna(subset=["price_usd"])

    df = df[df["price_usd"].between(2_000, 350_000)]
    df = df[df["mileage"].between(0, 500_000)]
    df = df[df["year"].between(2005, 2026)]

    df = smart_fillna_numeric_two_levels(df, "battery_power", "brand", "model")
    df = smart_fillna_numeric_two_levels(df, "range_km", "brand", "model")
    df = smart_fillna_two_levels(df, "drive_type", "brand", "model", "Передній")


    df = df.reset_index(drop=True)
    return df

def encode_features(
    df: pd.DataFrame,
    cat_cols: list,
    encoders: dict = None,
    fit: bool = True,
) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    if encoders is None:
        encoders = {}

    for col in cat_cols:
        if col not in df.columns:
            continue

        if fit:
            unique_vals = df[col].dropna().astype(str).unique().tolist()
 
            enc = OrdinalEncoder(
                categories=[unique_vals],
                handle_unknown="use_encoded_value",
                unknown_value=-1,          
                encoded_missing_value=-2,  
            )
            df[col] = enc.fit_transform(df[[col]].astype(str))
            encoders[col] = enc
        else:
            enc = encoders[col]
            df[col] = enc.transform(df[[col]].astype(str))

    return df, encoders

def get_xy(df: pd.DataFrame, car_type: str) -> tuple:
    if car_type == "ice":
        cat_cols, num_cols = ICE_CAT_COLS, ICE_NUM_COLS
    else:
        cat_cols, num_cols = EV_CAT_COLS, EV_NUM_COLS

    all_features = [f for f in cat_cols + num_cols if f in df.columns]
    return df[all_features], df["price_usd"], cat_cols, num_cols

def save_encoders(encoders: dict, path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        pickle.dump(encoders, f)

def load_encoders(path: str) -> dict:
    with open(path, "rb") as f:
        return pickle.load(f)