from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import register_error_handlers
from app.routers import auth, categories, sessions, stats, users

app = FastAPI(title="Jishu API")
register_error_handlers(app)
# 別のアドレスの画面から、ブラウザで API を呼べるようにする。
# 認証は Authorization ヘッダーで行うので、Cookie の送信は許可しない
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(sessions.router)
app.include_router(stats.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
