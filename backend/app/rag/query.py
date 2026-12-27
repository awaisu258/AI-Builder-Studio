from qdrant_client import QdrantClient
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import os

load_dotenv()
client = QdrantClient(
    api_key= os.environ.get("QDRANT_API_KEY"),
    url= os.environ.get("QDRANT_ENDPOINT")
)
model = SentenceTransformer("microsoft/harrier-oss-v1-270m", model_kwargs={"dtype": "auto"})

def retrieve_relevant_chunks(query : str):
    embeddings = model.encode([query])
    print(embeddings)
    return client.query_points(
        collection_name= "awais-rag",
        limit=4,
        query=embeddings.tolist()[0]
    ).model_dump().get("points")

