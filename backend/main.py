from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="DOCU’IA API", description="API de l’assistant documentaire.", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "docu-ia-api", "version": "0.1.0"}

@app.get("/")
async def root():
    return {"message": "Bienvenue sur l’API DOCU’IA", "docs": "/docs"}
