from fastapi import FastAPI
from src.scrapper.routers import router

app = FastAPI(title="Scrapper API", version="1.0.0")

app.include_router(router)
