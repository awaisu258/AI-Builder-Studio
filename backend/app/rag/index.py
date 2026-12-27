from qdrant_client import QdrantClient, models
from dotenv import load_dotenv
from pathlib import Path
import os
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter
import json
import uuid
load_dotenv()

client = QdrantClient(
    api_key= os.environ.get("QDRANT_API_KEY"),
    url=os.environ.get("QDRANT_ENDPOINT")
)

def create_collection(collection_name : str):
    if collection_name.strip() is None:
        raise ValueError("Incorrect collectio name")
    if client.collection_exists(collection_name=collection_name):
        raise ValueError(collection_name + " Already Exists")
    return client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(size=640, distance=models.Distance.COSINE)
    )

def readFile(pathname : str):
    if not pathname:
        raise ValueError("Incorrect path")
    with open(pathname, "r") as file:
        return file.read().strip()

def retrieveFiles():
    directory = Path("backend/app/rag/docs")
    return [readFile(file) for file in directory.iterdir()]


def get_file_chunks(file):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        length_function=len,
        is_separator_regex=False,
    )
    return splitter.split_text(file)


def create_embeddings(chunks):
    model = SentenceTransformer("microsoft/harrier-oss-v1-270m", model_kwargs={"dtype": "auto"})
    embeddings = model.encode(
        chunks,
        truncate_dim=640
    )
    return embeddings


def create_chunks_and_embeddings():
    chunks = [chunk for res in retrieveFiles() for chunk in get_file_chunks(res)]
    embeddings = create_embeddings(chunks)
    return {"chunks" : chunks, "embeddings" : embeddings}

def create_points(chunks, embeddings):
    points = []
    for chunk, embed in zip(chunks, embeddings):
        points.append(
            models.PointStruct(
                id=str(uuid.uuid4()),
                vector=embed.tolist(),
                payload={"text": chunk}
            )
        )
    return points

def upload_points(points):
    client.upload_points(
        collection_name="awais-rag",
        points=points
    )
