from fastapi import FastAPI, Request, HTTPException
from collections import OrderedDict, deque
from time import monotonic
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from app.config import settings
from app.database import engine
from app.models.models import User
from app.routes import auth, profile, resume, jobs, skills, roadmap, interview, projects, assistant, admin, dashboard
from app.services.resume_service import MAX_RESUME_SIZE_BYTES


class RequestBodyLimitMiddleware:
    def __init__(self, app, path: str, max_body_size: int):
        self.app = app
        self.path = path
        self.max_body_size = max_body_size

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"] != self.path
        ):
            await self.app(scope, receive, send)
            return

        content_length = next(
            (value for name, value in scope["headers"] if name.lower() == b"content-length"),
            None,
        )
        if content_length is not None:
            try:
                declared_size = int(content_length)
            except ValueError:
                response = JSONResponse(status_code=400, content={"detail": "Invalid Content-Length"})
                await response(scope, receive, send)
                return
            if declared_size > self.max_body_size:
                response = JSONResponse(
                    status_code=413,
                    content={"detail": "Resume upload exceeds the request size limit"},
                )
                await response(scope, receive, send)
                return

        received_size = 0

        async def receive_with_limit():
            nonlocal received_size
            message = await receive()
            if message["type"] == "http.request":
                received_size += len(message.get("body", b""))
                if received_size > self.max_body_size:
                    raise RequestBodyTooLarge
            return message

        try:
            await self.app(scope, receive_with_limit, send)
        except RequestBodyTooLarge:
            response = JSONResponse(
                status_code=413,
                content={"detail": "Resume upload exceeds the request size limit"},
            )
            await response(scope, receive, send)


class RequestBodyTooLarge(Exception):
    pass


app = FastAPI(title="CareerIQ API", version="1.0.0")
allowed_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]
if settings.app_env.strip().lower() not in {"prod", "production"}:
    allowed_origins.extend(
        origin
        for origin in (
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "http://localhost:5501",
            "http://127.0.0.1:5501",
        )
        if origin not in allowed_origins
    )
app.add_middleware(
    RequestBodyLimitMiddleware,
    path="/resume/upload",
    max_body_size=MAX_RESUME_SIZE_BYTES + 64 * 1024,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

request_windows: OrderedDict[str, deque[float]] = OrderedDict()
MAX_RATE_LIMIT_CLIENTS = 4096
last_rate_limit_cleanup = 0.0


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    global last_rate_limit_cleanup
    key = request.client.host if request.client else "unknown"
    now = monotonic()
    if now - last_rate_limit_cleanup >= 60:
        expired = [
            client
            for client, timestamps in request_windows.items()
            if not timestamps or now - timestamps[-1] >= 60
        ]
        for client in expired:
            request_windows.pop(client, None)
        last_rate_limit_cleanup = now

    window = request_windows.get(key)
    if window is None:
        if len(request_windows) >= MAX_RATE_LIMIT_CLIENTS:
            request_windows.popitem(last=False)
        window = deque()
        request_windows[key] = window
    else:
        request_windows.move_to_end(key)

    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= 120:
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please try again later."},
        )
    window.append(now)
    return await call_next(request)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    if getattr(exc, "status_code", None):
        return JSONResponse(status_code=exc.status_code, content={"detail": str(exc.detail)})
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred"})


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(resume.router)
app.include_router(jobs.router)
app.include_router(skills.router)
app.include_router(roadmap.router)
app.include_router(interview.router)
app.include_router(projects.router)
app.include_router(assistant.router)
app.include_router(admin.router)
app.include_router(dashboard.router)


@app.get("/", tags=["System"])
def root():
    return {
        "name": settings.app_name,
        "status": "running",
        "documentation": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {"status": "ok", "application": settings.app_name}


@app.get("/ready")
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(select(User.id).limit(1))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database is not ready") from exc
    return {"status": "ready"}
