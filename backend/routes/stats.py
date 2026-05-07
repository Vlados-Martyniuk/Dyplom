from fastapi import APIRouter
from sqlalchemy import func
from database.db import SessionLocal
from database.models import Car

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        return db
    finally:
        pass  


@router.get("/overview")
def get_overview():
    db = SessionLocal()
    try:
        total        = db.query(Car).count()
        avg_price    = db.query(func.avg(Car.price_usd)).scalar() or 0
        avg_mileage  = db.query(func.avg(Car.mileage)).scalar() or 0
        electric     = db.query(Car).filter(Car.fuel_type == "Електро").count()
        min_price    = db.query(func.min(Car.price_usd)).scalar() or 0
        max_price    = db.query(func.max(Car.price_usd)).scalar() or 0

        return {
            "total_cars":    total,
            "avg_price_usd": round(avg_price, 2),
            "avg_mileage":   round(avg_mileage),
            "electric_count": electric,
            "ice_count":     total - electric,
            "min_price":     round(min_price, 2),
            "max_price":     round(max_price, 2),
        }
    finally:
        db.close()


@router.get("/by-brand")
def get_by_brand(limit: int = 15):
    db = SessionLocal()
    try:
        results = (
            db.query(Car.brand, func.count(Car.id), func.avg(Car.price_usd))
            .group_by(Car.brand)
            .order_by(func.count(Car.id).desc())
            .limit(limit)
            .all()
        )
        return [
            {"brand": r[0], "count": r[1], "avg_price": round(r[2] or 0, 2)}
            for r in results
        ]
    finally:
        db.close()


@router.get("/by-fuel")
def get_by_fuel():
    db = SessionLocal()
    try:
        results = (
            db.query(Car.fuel_type, func.count(Car.id), func.avg(Car.price_usd))
            .group_by(Car.fuel_type)
            .order_by(func.count(Car.id).desc())
            .all()
        )
        return [
            {"fuel_type": r[0] or "Невідомо", "count": r[1], "avg_price": round(r[2] or 0, 2)}
            for r in results
        ]
    finally:
        db.close()


@router.get("/by-year")
def get_by_year():
    db = SessionLocal()
    try:
        results = (
            db.query(Car.year, func.count(Car.id), func.avg(Car.price_usd))
            .filter(Car.year >= 2000, Car.year.isnot(None))
            .group_by(Car.year)
            .order_by(Car.year)
            .all()
        )
        return [
            {"year": r[0], "count": r[1], "avg_price": round(r[2] or 0, 2)}
            for r in results
        ]
    finally:
        db.close()


@router.get("/by-transmission")
def get_by_transmission():
    db = SessionLocal()
    try:
        results = (
            db.query(Car.transmission, func.count(Car.id), func.avg(Car.price_usd))
            .filter(Car.transmission.isnot(None))
            .group_by(Car.transmission)
            .all()
        )
        return [
            {"transmission": r[0], "count": r[1], "avg_price": round(r[2] or 0, 2)}
            for r in results
        ]
    finally:
        db.close()

@router.get("/by-drive")
def stats_by_drive():
    db = SessionLocal()
    try:
        results = (
            db.query(Car.drive_type, func.count(Car.id), func.avg(Car.price_usd))
            .filter(Car.drive_type.isnot(None))
            .group_by(Car.drive_type)
            .all()
        )
        return [
            {"drive_type": r[0], "count": r[1], "avg_price": round(r[2], 0)} 
            for r in results]
    finally:
        db.close()


@router.get("/price-distribution")
def get_price_distribution():
    db = SessionLocal()
    try:
        results = (
            db.query(Car.price_usd)
            .filter(Car.price_usd.isnot(None), Car.price_usd.between(500, 100_000))
            .all()
        )
        return [r[0] for r in results]
    finally:
        db.close()


@router.get("/brands-list")
def get_brands_list():
    db = SessionLocal()
    try:
        results = (
            db.query(Car.brand)
            .filter(Car.brand.isnot(None))
            .distinct()
            .order_by(Car.brand)
            .all()
        )
        return [r[0] for r in results if r[0]]
    finally:
        db.close()


@router.get("/models-list/{brand}")
def get_models_list(brand: str):
    db = SessionLocal()
    try:
        results = (
            db.query(Car.model)
            .filter(Car.brand == brand, Car.model.isnot(None))
            .distinct()
            .order_by(Car.model)
            .all()
        )
        return [r[0] for r in results if r[0]]
    finally:
        db.close()


@router.get("/top-models")
def get_top_models(limit: int = 10):
    db = SessionLocal()
    try:
        results = (
            db.query(
                Car.brand, Car.model,
                func.count(Car.id),
                func.avg(Car.price_usd)
            )
            .group_by(Car.brand, Car.model)
            .order_by(func.count(Car.id).desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "brand": r[0], "model": r[1],
                "count": r[2], "avg_price": round(r[3] or 0, 2)
            }
            for r in results
        ]
    finally:
        db.close()


@router.get("/mileage-vs-price")
def get_mileage_vs_price(brand: str = None, limit: int = 500):
    db = SessionLocal()
    try:
        query = (
            db.query(Car.mileage, Car.price_usd, Car.brand, Car.year)
            .filter(
                Car.mileage.isnot(None),
                Car.price_usd.isnot(None),
                Car.mileage.between(0, 500_000),
                Car.price_usd.between(500, 100_000),
            )
        )
        if brand:
            query = query.filter(Car.brand == brand)

        results = query.limit(limit).all()
        return [
            {"mileage": r[0], "price": r[1], "brand": r[2], "year": r[3]}
            for r in results
        ]
    finally:
        db.close()