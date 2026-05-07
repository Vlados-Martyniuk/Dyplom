from pydantic import BaseModel, Field
from typing import Optional


class ICEPredictRequest(BaseModel):
    brand: str
    model: str
    year: int = Field(ge=1985, le=2026)
    mileage: int = Field(ge=0, le=1_000_000)
    fuel_type: str
    engine_volume: float = Field(ge=0.5, le=10.0)
    transmission: str = "Механіка"
    drive_type: str = "Передній"


class ElectricPredictRequest(BaseModel):
    brand: str
    model: str
    year: int = Field(ge=2010, le=2026)
    mileage: int = Field(ge=0, le=500_000)
    battery_power: Optional[float] = None
    range_km: Optional[int] = None
    drive_type: str = "Передній"


class PredictResponse(BaseModel):
    price_usd: float
    price_min: float
    price_max: float
    car_type: str
    model_used: str
    mae: float