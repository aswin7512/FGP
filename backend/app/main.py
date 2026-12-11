from fastapi import FastAPI
from app.api.risk import router as risk_router

app = FastAPI(
    title="Financial Goal Planner API",
    description="Risk Profiling and Assessment API",
    version="1.0.0"
)

app.include_router(risk_router)


@app.get("/")
def home():
    return {"message": "Financial Goal Planner API is running"}