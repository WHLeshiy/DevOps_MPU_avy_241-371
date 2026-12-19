import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.config import settings
from src.routers import auth_router, bids_router, health_router, lots_router
from src.telemetry import SafeServerLog, metrics, observe

# Создание основного приложения FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    description="Платформа управления аукционами и торговлей лотами (DevOps ЛР №1)",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Настройка CORS для взаимодействия с фронтендом
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    """
    Middleware для сброса кэша браузера при запросе статических файлов фронтенда.
    """
    response = await call_next(request)
    if request.url.path.startswith("/static"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# Регистрация маршрутизаторов API
app.include_router(health_router.router)
app.include_router(auth_router.router)
app.include_router(lots_router.router)
app.include_router(bids_router.router)




@app.get("/api/info")
def application_info():
    return {
        "name": "Auction Platform",
        "status": "ok",
        "features": ["lots", "bids", "auth"],
    }

# Подключение статических файлов веб-интерфейса (SPA)
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
def serve_ui():
    """
    Возвращает главную страницу одностраничного веб-приложения (SPA).
    """
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "API Платформы Аукционов работает. Документация доступна по адресу /docs"}


@app.exception_handler(404)
async def custom_404_handler(request: Request, exc):
    """
    Пользовательский обработчик ошибок 404 (Не найдено).
    Возвращает JSON для API запросов и индексную страницу SPA для веб-маршрутов.
    """
    if request.url.path.startswith(("/api", "/static/")):
        return JSONResponse(
            status_code=404, content={"detail": "Запрашиваемый ресурс API не найден"}
        )
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return JSONResponse(status_code=404, content={"detail": "Не найдено"})


logging.getLogger("uvicorn.access").disabled = True
logging.getLogger("uvicorn.error").addFilter(SafeServerLog())
app.middleware("http")(observe)
app.get("/metrics", include_in_schema=False)(metrics)
