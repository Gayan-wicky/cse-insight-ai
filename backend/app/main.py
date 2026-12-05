
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="CSE Insight AI",
    description="AI-powered financial analysis and company research for the Colombo Stock Exchange.",
    version="1.0.0"
)

# Allow our Next.js frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to CSE Insight AI!",
        "status": "Backend is running successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "CSE Insight AI",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/companies")
def get_companies():
    return {
        "message": "Company API is working",
        "companies": [
            {
                "name": "Sample Company A",
                "ticker": "SAMPLE.N0000",
                "exchange": "Colombo Stock Exchange"
            },
            {
                "name": "Sample Company B",
                "ticker": "SAMPLE.N0001",
                "exchange": "Colombo Stock Exchange"
            }
        ],
        "note": "Demonstration data only, not real CSE listings."
    }
