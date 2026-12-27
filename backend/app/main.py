"""FastAPI application for AI Builder Studio."""

import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from .rag.index import client, create_collection

from app.generate import generate_response, invoke_agent
DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000")

class HealthResponse(BaseModel):
    status: str


class GenerateResponse(BaseModel):
    prompt: str


class CollectionInput(BaseModel):
    name : str

class GreetingResponse(BaseModel):
    message: str


app = FastAPI(
    title="AI Builder Studio API",
    description="A small FastAPI backend for the AI Builder Studio React starter.",
    version="0.1.0",
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", ",".join(DEFAULT_CORS_ORIGINS)).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

@app.get("/api/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Return the API status so the frontend can verify connectivity."""
    return HealthResponse(status="ok")


@app.get("/api/hello", response_model=GreetingResponse, tags=["greeting"])
def hello(
    name: str = Query(
        default="builder",
        min_length=1,
        max_length=50,
        description="Name to greet.",
    ),
) -> GreetingResponse:
    """Return a greeting for the supplied name."""
    normalized_name = " ".join(name.split())
    if not normalized_name:
        raise HTTPException(status_code=422, detail="Name must contain at least one character.")
    return GreetingResponse(message=f"Hello, {normalized_name}!")


@app.post("/api/generate")
def generate(item: GenerateResponse):
    response = invoke_agent(prompt=item.prompt)
    return StreamingResponse(
        generate_response(response),
        media_type="text/event-stream",  # Or "text/event-stream" for SSE
    )
@app.get("/api/collections")
def get_collections():
    return client.get_collections()

@app.post("/api/collection")
def create_vector_collection(collection_name : CollectionInput):
    return create_collection(collection_name=collection_name.name)

@app.get("/api/collection")
def get_collection(name : str):
    try:
        return client.get_collection(name)
    except:
        raise HTTPException(status_code=422, detail="Collection does not Exist")

@app.post("/api/collection/delete",)
def delete_collection(collection_name : CollectionInput):
    try:
        return client.delete_collection(collection_name.name)
    except Exception as e:
        raise HTTPException(status_code=422, detail=e)