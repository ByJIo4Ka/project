from fastapi import FastAPI
from interfaces.api.init import router
from interfaces.api.resume_router import router as resume_router
app = FastAPI(title="Ivanov API")
app.include_router(router)
app.include_router(resume_router)