from functools import lru_cache
from pathlib import Path

import chromadb

DB_PATH = Path(__file__).resolve().parent.parent / "chroma_db"
COLLECTION = "beon_tech"

# Cosine distance: 0 is the same meaning, 1 is unrelated. Lines further than this
# from the question are not used.
MAX_DISTANCE = 0.8

# Each entry is stored as one vector.
DOCUMENTS = [
    "BEON.tech mission is to place the brightest tech talent in the most "
    "disruptive and innovative U.S. companies.",
    "BEON.tech offer IT staff augmentation services for every modern tech need, "
    "from backend and frontend to AI, machine learning, DevOps and QA.",
    "At BEON.tech, building software means far more than just filling roles — it's "
    "about creating strong relationships, empowering careers and helping people "
    "grow.",
]


@lru_cache
def get_collection():
    collection = chromadb.PersistentClient(path=str(DB_PATH)).get_or_create_collection(
        COLLECTION, configuration={"hnsw": {"space": "cosine"}}
    )
    collection.upsert(
        ids=[f"beon-{i}" for i in range(1, len(DOCUMENTS) + 1)],
        documents=DOCUMENTS,
    )
    return collection


def search(query: str, n_results: int = 2) -> list[str]:
    """Return the closest lines, or an empty list if none is close enough."""
    result = get_collection().query(query_texts=[query], n_results=n_results)
    return [
        document
        for document, distance in zip(result["documents"][0], result["distances"][0])
        if distance <= MAX_DISTANCE
    ]
