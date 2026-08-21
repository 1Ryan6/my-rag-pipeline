from contextlib import asynccontextmanager

from api.chat_routes import router as chat_router
from api.routes import router
from fastapi import FastAPI
from services.mcp_client import lifespan_mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with lifespan_mcp():
        yield


app = FastAPI(title="Personal RAG Assistant API", lifespan=lifespan)

app.include_router(router)
app.include_router(chat_router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
