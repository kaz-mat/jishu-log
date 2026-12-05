from fastapi import FastAPI

from app.routers import auth, categories, sessions, stats, users

app = FastAPI(title="Jishu API")
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(sessions.router)
app.include_router(stats.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
