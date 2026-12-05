
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="CSE Insight AI API",
    description="Financial analysis and company research for the Colombo Stock Exchange",
    version="1.0.0"
)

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
        "message": "Welcome to CSE Insight AI",
        "status": "running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "project": "CSE Insight AI"
    }


@app.get("/api/companies")
def get_companies():
    return [
        {
            "name": "John Keells Holdings PLC",
            "ticker": "JKH",
            "sector": "Diversified"
        },
        {
            "name": "Commercial Bank of Ceylon PLC",
            "ticker": "COMB",
            "sector": "Banking"
        },
        {
            "name": "Dialog Axiata PLC",
            "ticker": "DIAL",
            "sector": "Telecommunications"
        }
    ]
