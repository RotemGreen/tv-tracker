from fastapi import FastAPI

app = FastAPI(title="TV Tracker")


@app.get("/health")
def health(): # will be used to check if the service is up and running
    return {"status": "ok"}