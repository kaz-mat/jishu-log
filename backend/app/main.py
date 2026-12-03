from fastapi import FastAPI

from app.routers import auth, users

app = FastAPI(title="Jishu API")
app.include_router(auth.router)
app.include_router(users.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
