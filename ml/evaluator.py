import pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

from ml.preprocessor import (
    load_data_from_db,
    preprocess_ice,
    preprocess_electric,
    encode_features,
    get_xy,
    load_encoders,
)

MODELS_DIR  = "models"
REPORTS_DIR = "reports"


def _load(car_type: str):
    with open(f"{MODELS_DIR}/{car_type}_model.pkl", "rb") as f:
        model = pickle.load(f)
    encoders = load_encoders(f"{MODELS_DIR}/{car_type}_encoders.pkl")
    with open(f"{MODELS_DIR}/{car_type}_meta.pkl", "rb") as f:
        meta = pickle.load(f)
    return model, encoders, meta


def evaluate(car_type: str = "ice"):
    print(f"\n{'='*55}")
    print(f"  ОЦІНКА МОДЕЛІ: {car_type.upper()}")
    print(f"{'='*55}")

    os.makedirs(REPORTS_DIR, exist_ok=True)

    model, encoders, meta = _load(car_type)

    df_raw = load_data_from_db()
    df = preprocess_ice(df_raw) if car_type == "ice" else preprocess_electric(df_raw)

    X, y, cat_cols, _ = get_xy(df, car_type)
    X, _ = encode_features(X, cat_cols, encoders=encoders, fit=False)

    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    y_pred = model.predict(X_test)
    residuals = y_test.values - y_pred

    mae  = mean_absolute_error(y_test, y_pred)
    r2   = r2_score(y_test, y_pred)
    mape = float(np.mean(np.abs(residuals / (y_test.values + 1e-9))) * 100)

    print(f"\n  Тестова вибірка: {len(y_test):,} авто")
    print(f"  MAE:   ${mae:,.0f}")
    print(f"  R²:    {r2:.4f}")
    print(f"  MAPE:  {mape:.2f}%")
    print(f"  Модель: {meta['model_name']} | Навчено на: {meta['n_samples']:,} авто")

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(
        f"Оцінка моделі: {car_type.upper()} | {meta['model_name']}\n"
        f"MAE: ${mae:,.0f} | R²: {r2:.3f} | MAPE: {mape:.1f}%",
        fontsize=13, fontweight="bold"
    )

    # ── 1. Реальна vs Передбачена ────────────────────────────
    ax = axes[0, 0]
    ax.scatter(y_test, y_pred, alpha=0.3, s=10, color="#2196F3")
    lims = [min(y_test.min(), y_pred.min()), max(y_test.max(), y_pred.max())]
    ax.plot(lims, lims, "r--", linewidth=1.5, label="Ідеал")
    ax.set_xlabel("Реальна ціна ($)")
    ax.set_ylabel("Передбачена ціна ($)")
    ax.set_title("Реальна vs Передбачена")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend()

    # ── 2. Розподіл помилок ──────────────────────────────────
    ax = axes[0, 1]
    ax.hist(residuals, bins=60, color="#4CAF50", alpha=0.8, edgecolor="white")
    ax.axvline(0, color="red", linestyle="--", linewidth=1.5)
    ax.axvline(residuals.mean(), color="orange", linestyle="--",
               linewidth=1.5, label=f"Середня: ${residuals.mean():,.0f}")
    ax.set_xlabel("Помилка ($)")
    ax.set_ylabel("Кількість")
    ax.set_title("Розподіл помилок")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.legend()

    # ── 3. Важливість ознак ──────────────────────────────────
    ax = axes[1, 0]
    try:
        importances = model.feature_importances_
        feat_names  = X_test.columns.tolist()
        feat_imp    = pd.Series(importances, index=feat_names).sort_values(ascending=True)
        colors = ["#FF5722" if v == feat_imp.max() else "#2196F3" for v in feat_imp.values]
        feat_imp.plot(kind="barh", ax=ax, color=colors)
        ax.set_title("Важливість ознак")
        ax.set_xlabel("Importance")
    except Exception:
        ax.text(0.5, 0.5, "Недоступно", ha="center", va="center")

    # ── 4. Помилка по діапазонах цін ────────────────────────
    ax = axes[1, 1]
    price_bins = [0, 3_000, 7_000, 15_000, 30_000, 60_000, float("inf")]
    labels = ["<$3k", "$3-7k", "$7-15k", "$15-30k", "$30-60k", ">$60k"]
    bin_idx = pd.cut(y_test, bins=price_bins, labels=labels)
    bin_mae = pd.Series(np.abs(residuals), index=y_test.index).groupby(bin_idx).mean()
    bin_mae.plot(kind="bar", ax=ax, color="#9C27B0", alpha=0.85, edgecolor="white")
    ax.set_title("MAE по діапазонах цін")
    ax.set_xlabel("Діапазон ціни")
    ax.set_ylabel("MAE ($)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    ax.tick_params(axis="x", rotation=30)

    plt.tight_layout()
    out_path = f"{REPORTS_DIR}/{car_type}_evaluation.png"
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"\n  📊 Графік збережено: {out_path}")

    return {"mae": mae, "r2": r2, "mape": mape}