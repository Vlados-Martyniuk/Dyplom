"""
Запуск навчання:
    python train.py               — навчає обидві моделі
    python train.py --type ice    — тільки ДВЗ
    python train.py --type ev     — тільки електро
    python train.py --eval        — тільки оцінка (без навчання)
"""
import argparse
from ml.trainer   import train_model
from ml.evaluator import evaluate


def main():
    parser = argparse.ArgumentParser(description="Навчання моделей прогнозування ціни авто")
    parser.add_argument("--type", choices=["ice", "ev", "both"], default="both")
    parser.add_argument("--eval", action="store_true", help="Тільки оцінка без навчання")
    args = parser.parse_args()

    types = []
    if args.type == "both":
        types = ["ice", "electric"]
    elif args.type == "ice":
        types = ["ice"]
    else:
        types = ["electric"]

    for car_type in types:
        if not args.eval:
            try:
                train_model(car_type)
            except ValueError as e:
                print(f"{car_type}: {e}")
                continue

        try:
            evaluate(car_type)
        except FileNotFoundError:
            print(f" Модель {car_type} не знайдена. Спочатку запустіть навчання.")


if __name__ == "__main__":
    main()