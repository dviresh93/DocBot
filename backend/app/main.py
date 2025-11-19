from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import logger, LOGS_DIR
from app.models import HealthResponse
from app.routes import documents, chat
from app.services.vector_store import VectorStore
from app.services.llm_service import LLMService

# Create FastAPI app
app = FastAPI(
    title="DocBot AI Chatbot",
    description="AI-powered document Q&A chatbot with RAG and LLM-as-a-judge evaluation",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount logs directory to be accessible via /logs
app.mount("/logs", StaticFiles(directory=LOGS_DIR), name="logs")

# Include routers
app.include_router(documents.router)
app.include_router(chat.router)

# Initialize services for health check
vector_store = VectorStore()
llm_service = LLMService()

@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info("=" * 50)
    logger.info("DocBot AI Chatbot Starting Up")
    logger.info("=" * 50)
    logger.info("Initializing services...")

@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("DocBot AI Chatbot Shutting Down")

@app.get("/", tags=["root"])
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to DocBot AI Chatbot",
        "version": "1.0.0",
        "endpoints": {
            "docs": "/docs",
            "health": "/health",
            "upload": "/documents/upload",
            "query": "/chat/query",
            "logs": "/logs"
        }
    }

@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """Health check endpoint"""
    logger.info("Health check requested")

    # Check vector store
    vector_db_healthy = vector_store.health_check()
    vector_db_status = "healthy" if vector_db_healthy else "unhealthy"

    # Check LLM service
    llm_healthy = llm_service.health_check()
    llm_status = "healthy" if llm_healthy else "unhealthy"

    # Overall status
    overall_status = "healthy" if (vector_db_healthy and llm_healthy) else "degraded"

    logger.info(
        f"Health check: {overall_status} "
        f"(VectorDB: {vector_db_status}, LLM: {llm_status})"
    )

    return HealthResponse(
        status=overall_status,
        vector_db_status=vector_db_status,
        llm_status=llm_status
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
