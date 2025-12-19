# apps/api/src/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import logging

# =======================================
# Logging settings
# =======================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# =======================================
# Local imports
# =======================================
from src.db import engine, Base
from src.auth import router as auth_router
from src.chats import router as chats_router

# =======================================
# FastAPI Initialization
# =======================================
app = FastAPI(
    title="Financial Advisor API",
    version="0.0.3",
    description="Main API of the financial agent with hybrid RAG and Gemini."
)

# =======================================
# Middleware CORS
# =======================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://web:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =======================================
# Database and models
# =======================================
logger.info("Creating tables in the database (if they don't exist)...")
Base.metadata.create_all(bind=engine)
logger.info("Ready tables ✅")

# =======================================
# Routers
# =======================================
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(chats_router, prefix="/chats", tags=["Chats"])

# =======================================
# Healthcheck (for Docker and monitoring)
# =======================================
@app.get("/health", tags=["Infra"])
def health():
    """Simple endpoint to verify that the API is live."""
    return {"status": "ok", "service": "financial_advisor_api"}


# =======================================
# Demo endpoint (placeholder for the agent)
# =======================================

class AskRequest(BaseModel):
    query: str
    ticker: str | None = None


@app.post("/ask", tags=["Agent"])
def ask(req: AskRequest):
    """
    Example endpoint for local testing.
    Replace it later with the actual call to Agent LangChain.
    """
    logger.info(f"🧠 Question received: '{req.query}' (ticker={req.ticker or 'N/A'})")
    return {
        "answer": f"(demo) I received: '{req.query}' (ticker={req.ticker or 'N/A'})",
        "citations": []
    }


# =======================================
# ENTRYPOINT
# =======================================
if __name__ == "__main__":
    import uvicorn

    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))

    logger.info(f"🚀 Starting server on {host}:{port} ...")
    uvicorn.run(
        "src.main:app",  
        host=host,
        port=port,
        reload=bool(int(os.getenv("API_RELOAD", "0"))),
        log_level="info"
    )
