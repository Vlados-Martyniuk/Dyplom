from sqlalchemy.orm import Session
from database import models


def get_car_by_rst_id(db: Session, rst_id: int):
    return db.query(models.Car).filter(models.Car.rst_id == rst_id).first()

def get_all_cars(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Car).offset(skip).limit(limit).all()

def get_cars_by_brand(db: Session, brand: str):
    return db.query(models.Car).filter(models.Car.brand.ilike(f"%{brand}%")).all()

def create_car(db: Session, car_data: dict):
    
    if get_car_by_rst_id(db, car_data.get('rst_id')):
        return None 

    db_car = models.Car(**car_data)
    db.add(db_car)
    db.commit()
    db.refresh(db_car)
    return db_car

def update_car_price(db: Session, rst_id: int, new_price: float):
    
    db_car = get_car_by_rst_id(db, rst_id)
    if db_car:
        db_car.price_usd = new_price
        db.commit()
        db.refresh(db_car)
    return db_car

def delete_car(db: Session, rst_id: int):
    
    db_car = get_car_by_rst_id(db, rst_id)
    if db_car:
        db.delete(db_car)
        db.commit()
        return True
    return False

