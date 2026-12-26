from fastapi import FastAPI

api = FastAPI(title="AI Builder Studio")


@api.get("/")
def home() -> dict:
    return {"message": "Welcome to AI Builder Studio"}
