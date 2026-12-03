from fastapi import FastAPI

app = FastAPI(title="Jishu API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
