import os
import pickle
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
from sklearn.model_selection import train_test_split, KFold, cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from ml.preprocessor import (
    load_data_from_db,
    preprocess_ice,
    preprocess_electric,
    encode_features,
    get_xy,
    save_encoders,
)

MODELS_DIR = "models"

XGBOOST_PARAMS = dict(
    n_estimators=1000,
    learning_rate=0.05,
    max_depth=6,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_weight=3,
    reg_alpha=0.1,
    reg_lambda=1.0,
    random_state=42,
    n_jobs=-1,
    early_stopping_rounds=50,
    eval_metric="mae",
    )

LGBM_PARAMS = dict(
    n_estimators=1000,
    learning_rate=0.05,
    max_depth=6,
    subsample=0.8,
    colsample_bytree=0.8,
    min_child_samples=20,
    reg_alpha=0.1,
    reg_lambda=1.0,
    random_state=42,
    n_jobs=-1,
    verbose=-1,
)


def _metrics(y_true, y_pred) -> dict:
    mae  = mean_absolute_error(y_true, y_pred)
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    r2   = r2_score(y_true, y_pred)
    mape = float(np.mean(np.abs((y_true - y_pred) / (y_true + 1e-9))) * 100)
    return {"MAE": mae, "RMSE": rmse, "R2": r2, "MAPE": mape}


def _print_metrics(name: str, metrics: dict):
    print(f"\n  [{name}]")
    print(f"    MAE:  ${metrics['MAE']:>10,.0f}")
    print(f"    RMSE: ${metrics['RMSE']:>10,.0f}")
    print(f"    R²:    {metrics['R2']:>10.4f}")
    print(f"    MAPE:  {metrics['MAPE']:>9.2f}%")


def train_model(car_type: str = "ice") -> tuple:
    """
    Навчає XGBoost та LightGBM, зберігає кращу модель.
    car_type: 'ice' або 'electric'
    Повертає: (best_model, encoders, metrics)
    """

    print(f"\n{'='*55}")
    print(f"  НАВЧАННЯ МОДЕЛІ: {car_type.upper()}")
    print(f"{'='*55}")

    df_raw = load_data_from_db()
    print(f"\n  Завантажено з БД: {len(df_raw):,} авто")

    df = preprocess_ice(df_raw) if car_type == "ice" else preprocess_electric(df_raw)
    print(f"  Після очистки:    {len(df):,} авто")

    if len(df) < 100:
        raise ValueError(f"Недостатньо даних для навчання ({len(df)} < 100)")

    X, y, cat_cols, num_cols = get_xy(df, car_type)
    X, encoders = encode_features(X, cat_cols, fit=True)

    print(f"  Ознаки: {list(X.columns)}")
    print(f"  Ціна — мін: ${y.min():,.0f} | макс: ${y.max():,.0f} | середня: ${y.mean():,.0f}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    X_tr, X_val, y_tr, y_val = train_test_split(
        X_train, y_train, test_size=0.1, random_state=42
    )
    print(f"\n  Train: {len(X_tr):,} | Val: {len(X_val):,} | Test: {len(X_test):,}")

    results = {}

    print("\n  Навчаємо XGBoost...")
    xgb = XGBRegressor(**XGBOOST_PARAMS)
    xgb.fit(
        X_tr, y_tr,
        eval_set=[(X_val, y_val)],
        verbose=100,
    )
    xgb_pred = xgb.predict(X_test)
    xgb_metrics = _metrics(y_test, xgb_pred)
    _print_metrics("XGBoost", xgb_metrics)
    results["XGBoost"] = (xgb, xgb_metrics)

    print("\n  Навчаємо LightGBM...")
    lgbm = LGBMRegressor(**LGBM_PARAMS)
    lgbm.fit(
        X_tr, y_tr,
        eval_set=[(X_val, y_val)],
        callbacks=[],
    )
    lgbm_pred = lgbm.predict(X_test)
    lgbm_metrics = _metrics(y_test, lgbm_pred)
    _print_metrics("LightGBM", lgbm_metrics)
    results["LightGBM"] = (lgbm, lgbm_metrics)

    best_name = min(results, key=lambda k: results[k][1]["MAE"])
    best_model, best_metrics = results[best_name]

    print(f"\n Краща модель: {best_name}")
    print(f" MAE: ${best_metrics['MAE']:,.0f} | R²: {best_metrics['R2']:.4f}")

    print(f"\n Крос-валідація {best_name} (5 фолдів)...")
    
    best_model.set_params(early_stopping_rounds=None) 

    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(
        best_model, X, y,
        scoring="neg_mean_absolute_error",
        cv=kf, n_jobs=-1
    )
    cv_mae = -cv_scores.mean()
    cv_std = cv_scores.std()
    print(f" CV MAE: ${cv_mae:,.0f} ± ${cv_std:,.0f}")

    os.makedirs(MODELS_DIR, exist_ok=True)
    model_path    = f"{MODELS_DIR}/{car_type}_model.pkl"
    encoders_path = f"{MODELS_DIR}/{car_type}_encoders.pkl"
    meta_path     = f"{MODELS_DIR}/{car_type}_meta.pkl"

    with open(model_path, "wb") as f:
        pickle.dump(best_model, f)

    save_encoders(encoders, encoders_path)

    meta = {
        "car_type":    car_type,
        "model_name":  best_name,
        "metrics":     best_metrics,
        "cv_mae":      cv_mae,
        "cv_std":      cv_std,
        "n_samples":   len(df),
        "features":    list(X.columns),
        "cat_cols":    cat_cols,
        "brands":      sorted(df["brand"].unique().tolist()),
    }
    with open(meta_path, "wb") as f:
        pickle.dump(meta, f)

    print(f"\n Збережено:")
    print(f" {model_path}")
    print(f" {encoders_path}")
    print(f" {meta_path}")

    return best_model, encoders, best_metrics