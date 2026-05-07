import json
import os
import sys
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.preprocessor import load_data_from_db, preprocess_ice, preprocess_electric

def build_car_rules():
    rules = {}
    out_path = "data/car_rules.json" 

    try:
        
        df_raw = load_data_from_db()
        print(f"Завантажено: {len(df_raw):,} авто")

        df_ice = preprocess_ice(df_raw)
        df_ev  = preprocess_electric(df_raw)

        for row in df_ice.itertuples(index=False):
            brand = row.brand
            model = row.model
            
            if pd.isna(brand) or pd.isna(model):
                continue

            key = f"{brand}|{model}"
            if key not in rules:
                rules[key] = {
                    "brand":          brand,
                    "model":          model,
                    "fuel_types":     set(),
                    "years":          set(),
                    "engine_volumes": set(),
                    "transmissions":  set(),
                    "drive_types":    set(),
                    "battery_powers": set(), 
                    "range_kms":      set(),
                }

            if pd.notna(row.fuel_type):
                rules[key]["fuel_types"].add(row.fuel_type)
            if pd.notna(row.year):
                rules[key]["years"].add(int(row.year))
            if pd.notna(row.engine_volume):
                rules[key]["engine_volumes"].add(round(float(row.engine_volume), 1))
            if pd.notna(row.transmission):
                rules[key]["transmissions"].add(row.transmission)
            if pd.notna(row.drive_type):
                rules[key]["drive_types"].add(row.drive_type)

        for row in df_ev.itertuples(index=False):
            brand = row.brand
            model = row.model
            
            if pd.isna(brand) or pd.isna(model):
                continue

            key = f"{brand}|{model}"
            if key not in rules:
                rules[key] = {
                    "brand":          brand,
                    "model":          model,
                    "fuel_types":     set(),
                    "years":          set(),
                    "engine_volumes": set(),
                    "transmissions":  set(),
                    "drive_types":    set(),
                    "battery_powers": set(), 
                    "range_kms":      set(),
                }

            rules[key]["fuel_types"].add("Електро")
            if pd.notna(row.year):
                rules[key]["years"].add(int(row.year))
            if pd.notna(row.drive_type):
                rules[key]["drive_types"].add(row.drive_type)
            
            rules[key]["transmissions"].add("Автомат")

            if pd.notna(row.battery_power):
                rules[key]["battery_powers"].add(int(row.battery_power))
            if pd.notna(row.range_km):
                rules[key]["range_kms"].add(int(row.range_km))

        result = {}
        for key, data in rules.items():
            years = sorted(data["years"])
            volumes = sorted(data["engine_volumes"])

            result[key] = {
                "brand":          data["brand"],
                "model":          data["model"],
                "fuel_types":     sorted(data["fuel_types"]),
                "years":          years,
                "year_min":       min(years) if years else None,
                "year_max":       max(years) if years else None,
                "engine_volumes": volumes,
                "transmissions":  sorted(data["transmissions"]),
                "drive_types":    sorted(data["drive_types"]),
                "battery_powers": sorted(data.get("battery_powers",[])), 
                "range_kms":      sorted(data.get("range_kms",[])), 
            }

        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        print(f" Збережено {len(result):,} моделей → {out_path}")


        count_only_ev = 0
        count_only_ice = 0
        count_both = 0

        for v in result.values():
            fuel_list = v["fuel_types"]
            
            if fuel_list == ["Електро"]:
                count_only_ev += 1
                
            elif "Електро" not in fuel_list:
                count_only_ice += 1
                
            elif "Електро" in fuel_list and len(fuel_list) > 1:
                count_both += 1
        
        print("\n Статистика бази правил:")
        print(f"   Тільки електро:  {count_only_ev}")
        print(f"   Тільки ДВЗ:      {count_only_ice}")
        print(f"   Обидва типи:     {count_both}")

    except pd.errors.DatabaseError as db_err:
        print(f"\nКритична помилка бази даних: {db_err}")
    except PermissionError as perm_err:
        print(f"\nПомилка доступу до файлу (закрийте {out_path}, якщо він відкритий): {perm_err}")
    except Exception as e:
        print(f"\nСталася непередбачувана помилка: {e}")
        
    finally:
        print("\n Роботу генератора правил завершено.")


if __name__ == "__main__":
    build_car_rules()