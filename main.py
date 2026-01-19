from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.extensions import EntityNotFound, PermissionDenied, BusinessRuleViolation
from app.api.v1.endpoints import auth, documents, users, messages, websockets
from app.db import base


app = FastAPI(title=settings.PROJECT_NAME)

@app.exception_handler(EntityNotFound)
async def entity_not_found_handler(request: Request, exc: EntityNotFound):
    return JSONResponse(
        status_code=404,
        content={"error": "Not Found", "message": exc.message},
    )

@app.exception_handler(PermissionDenied)
async def permission_denied_handler(request: Request, exc: PermissionDenied):
    return JSONResponse(
        status_code=403,
        content={"error": "Forbidden", "message": exc.message},
    )

@app.exception_handler(BusinessRuleViolation)
async def business_rule_handler(request: Request, exc: BusinessRuleViolation):
    return JSONResponse(
        status_code=400,
        content={"error": "Bad Request", "message": exc.message},
    )

origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication"])
app.include_router(documents.router, prefix=f"{settings.API_V1_STR}/documents", tags=["Documents"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["Users"])
app.include_router(messages.router, prefix=f"{settings.API_V1_STR}/messages", tags=["Chat"])
app.include_router(websockets.router, prefix=f"{settings.API_V1_STR}/ws", tags=["WebSockets"])

@app.get("/")
async def root():
    return {"message": "SecureDoc API is running.", "version": "0.1.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)