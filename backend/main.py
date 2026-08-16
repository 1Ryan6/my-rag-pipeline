from api.chat_routes import router as chat_router
from api.routes import router
from fastapi import FastAPI

app = FastAPI(title="Personal RAG Assistant API")

app.include_router(router)
app.include_router(chat_router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
