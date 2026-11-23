from fastapi import FastAPI

app = FastAPI(
    title="Astrologist Knowledge Base API",
    description="Backend API for the Astrologist Knowledge Base project",
    version="1.0.0",
)


@app.get("/")
def home():
    return {
        "message": "Astrologist Knowledge Base API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
