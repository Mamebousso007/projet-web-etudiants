
from fastapi import FastAPI

from routes.etudiant import router as etudiants_router

app = FastAPI(title="Projet Intégrateur API")


app.include_router(etudiants_router, prefix="/api/v1")


@app.get("/api/v1/health")
def health_check():
    return {"status": "ok", "message": "API opérationnelle"}