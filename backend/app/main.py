from fastapi import FastAPI

app = FastAPI(title="Document Assistant")

@app.get("/health")
def health():
    return {"status": "ok"}