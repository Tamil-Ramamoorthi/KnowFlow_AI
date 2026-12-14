from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.router import router as auth_router
from app.config.settings import get_settings
from app.middleware.request_id import RequestIdMiddleware
from app.repositories.profiles import ProfileRepositoryError
from app.profiles.router import router as profiles_router

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(RequestIdMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=settings.api_cors_origins, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "OPTIONS"], allow_headers=["Authorization", "Content-Type", "X-Request-ID"])
app.include_router(auth_router, prefix="/api/v1")
app.include_router(profiles_router, prefix="/api/v1")


def error_payload(request: Request, code: str, message: str, details: dict[str, object] | None = None, retryable: bool = False) -> dict[str, object]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "request_id": request.state.request_id,
            "retryable": retryable,
        }
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else "Request could not be completed"
    return JSONResponse(status_code=exc.status_code, content=error_payload(request, f"HTTP_{exc.status_code}", detail))


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = [{"loc": [str(part) for part in item.get("loc", ())], "message": item.get("msg", "Invalid value"), "type": item.get("type", "value_error")} for item in exc.errors()]
    return JSONResponse(status_code=422, content=error_payload(request, "VALIDATION_ERROR", "Request validation failed", {"fields": fields}))


@app.exception_handler(ProfileRepositoryError)
async def profile_repository_error_handler(request: Request, exc: ProfileRepositoryError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": str(exc),
                "details": {},
                "request_id": request.state.request_id,
                "retryable": exc.status_code >= 500,
            }
        },
    )


@app.get("/api/v1/health/live", tags=["Health"])
async def live_health(request: Request) -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name, "request_id": request.state.request_id}


@app.get("/api/v1/health/ready", tags=["Health"])
async def ready_health(request: Request) -> dict[str, object]:
    configured = settings.supabase_configuration_ready
    body = {"status": "ready" if configured else "not_ready", "dependencies": {"supabase_configuration": "ready" if configured else "missing"}, "request_id": request.state.request_id}
    return JSONResponse(status_code=200 if configured else 503, content=body)
