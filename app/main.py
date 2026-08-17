from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import AppException, app_exception_handler, unhandled_exception_handler
from app.db.session import Base, engine
from app import models  # noqa: F401  (ensures all models are registered with Base.metadata)

app = FastAPI(
    title=settings.APP_NAME,
    description="Backend REST API for a Service Booking & Appointment Management System — "
                 "discovery, booking, availability, payments, reviews, notifications and dashboards.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — open by default for local development / assignment evaluation.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# Routers
app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
def on_startup():
    # For the assignment/demo we auto-create tables on startup so the app is
    # runnable with zero setup. In a real deployment, use Alembic migrations
    # (see alembic/ directory) instead of create_all.
    Base.metadata.create_all(bind=engine)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": settings.APP_NAME, "version": "1.0.0"}


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
