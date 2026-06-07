from __future__ import annotations

import os
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.schema import ensure_phase3_schema
from app.radiology.routes import router as radiology_router
from app.routes.auth import router as auth_router
from app.routes.chat import router as chat_router
from app.routes.history import router as history_router
from app.routes.patients import router as patients_router
from app.routes.upload import router as upload_router


def _radiology_health() -> dict:
    try:
        from app.radiology.service import model_status

        return model_status()
    except Exception:
        return {"model_loaded": False}


def create_app() -> FastAPI:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )

    app = FastAPI(title="Medical AI Platform API", version="2.0.0")

    @app.on_event("startup")
    def _ensure_db_schema() -> None:
        ensure_phase3_schema()

    frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router)
    app.include_router(upload_router, tags=["upload"])
    app.include_router(history_router, tags=["history"])
    app.include_router(chat_router, tags=["chat"])
    app.include_router(patients_router, tags=["patients"])
    app.include_router(radiology_router)

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "engine": "universal_nlp_v2",
            "features": [
                "hybrid_ocr",
                "german_labs",
                "image_upload",
                "rag",
                "chat_stream",
                "clinical_reasoning",
                "radiology_chest_xray",
            ],
            "radiology": _radiology_health(),
        }

    return app


app = create_app()
