from sqlalchemy import Column, Integer, String, Float
from database.db import Base

class Car(Base):
    __tablename__ = "cars"

    link = Column(String)
    id = Column(Integer, primary_key=True, index=True)
    rst_id = Column(Integer, unique=True, index=True) # ID на сайті
    brand = Column(String, index=True)
    model = Column(String, index=True)
    year = Column(Integer)
    price_usd = Column(Float)
    mileage = Column(Integer) # у тисячах км
    engine_volume = Column(Float, nullable=True)
    fuel_type = Column(String)
    battery_power = Column(Float, nullable=True) 
    range_km = Column(Integer, nullable=True)
    transmission = Column(String, nullable=True)
    drive_type = Column(String, nullable=True)
    