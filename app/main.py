from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.logging import setup_logging
from app.presentation.routers import setup_routes
from app.presentation.system_routes import router as system_router
from app.infrastructure.db_init import init_database, shutdown_database

logger = setup_logging()

app = FastAPI(
    title="Task Service API",
    description="Микросервис для управления заявками АХО академии",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB events
@app.on_event("startup")
async def startup_event():
    await init_database()

@app.on_event("shutdown")
async def shutdown_event():
    await shutdown_database()

# Routers
setup_routes(app)
app.include_router(system_router)
