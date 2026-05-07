from fastapi import APIRouter, HTTPException
from backend.schemas import ICEPredictRequest, ElectricPredictRequest, PredictResponse
from ml.predictor import predict_price_ice, predict_price_electric

router = APIRouter()


@router.post("/ice", response_model=PredictResponse)
def predict_ice(data: ICEPredictRequest):
    try:
        result = predict_price_ice(**data.dict())
        return result
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Модель ще не навчена. Запустіть: python train.py --type ice"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/electric", response_model=PredictResponse)
def predict_electric(data: ElectricPredictRequest):
    try:
        result = predict_price_electric(**data.dict())
        return result
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Модель ще не навчена. Запустіть: python train.py --type ev"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fuel-types")
def get_fuel_types():
    return ["Бензин", "Дизель", "Газ/Бензин", "Гібрид"]


@router.get("/transmissions")
def get_transmissions():
    return ["Механіка", "Автомат"]


@router.get("/drive-types")
def get_drive_types():
    return ["Передній", "Задній", "Повний"]