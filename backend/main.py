from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes import predict, stats

app = FastAPI(
    title="AutoPrice API",
    description="Інтелектуальна система прогнозування вартості авто",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict.router, prefix="/api/predict", tags=["Прогнозування"])
app.include_router(stats.router,   prefix="/api/stats",   tags=["Статистика"])


@app.get("/")
def root():
    return {
        "message": "AutoPrice API працює",
        "docs": "/docs",
        "stats": "/api/stats/overview",
    }


@app.get("/health")
def health():
    return {"status": "ok"}