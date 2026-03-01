from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.home import home_router
from routes.auth import auth_router
from routes.balance import balance_router
from routes.predict import predict_router
from routes.history import history_router
from routes.web import web_router
from database.database import init_db
from database.config import get_settings
import uvicorn
import logging
from database.database import engine
from sqlmodel import Session, select
from models.ml_model import MLModel

logger = logging.getLogger(__name__)
settings = get_settings()

def create_application() -> FastAPI:
    """
    Создаёт и настраивает Fastapi-приложение
    """
    app = FastAPI(
        title=settings.APP_NAME,
        description=settings.APP_DESCRIPTION,
        version=settings.API_VERSION,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"]
    )

    app.include_router(web_router)
    app.include_router(home_router)
    app.include_router(auth_router)
    app.include_router(balance_router)
    app.include_router(predict_router)
    app.include_router(history_router)

    return app

app = create_application()

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.on_event("startup")
def on_startup():
    """
    Выполняется при запуске приложения
    """
    try:
        logger.info("Initializing database...")
        init_db() # создаст таблицы, если их нет
        with Session(engine) as session:
            stmt = select(MLModel).where(MLModel.model_id == "MSA")
            if not session.exec(stmt).first():
                msa_model = MLModel(
                    model_id="MSA",
                    name="Multilingual Sentiment Analysis",
                    cost=1
                )
                session.add(msa_model)
                session.commit()
                logger.info("Demo model 'MSA' registered in database")
        logger.info("Application startup completed successfully")
    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """
    Выполняется при остановке приложения
    """
    logger.info("Application shutting down...")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8080,
        reload=False,
        log_level="info"
    )