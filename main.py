import os
from functools import lru_cache
from pathlib import Path

import cohere
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).parent
CHAT_MODEL = os.getenv("CHAT_MODEL", "command-a-03-2025")
EMBED_MODEL = os.getenv("EMBED_MODEL", "embed-v4.0")

app = FastAPI(title="RAG Chatbot")


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@lru_cache
def client():
    return cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"])


def embed(texts, input_type):
    """Turn text into vectors, so similar meanings get similar numbers."""
    vectors = []
    for i in range(0, len(texts), 90):
        result = client().embed(
            texts=texts[i : i + 90],
            model=EMBED_MODEL,
            input_type=input_type,
            embedding_types=["float"],
        )
        vectors.extend(result.embeddings.float_)
    matrix = np.array(vectors)
    return matrix / np.linalg.norm(matrix, axis=1, keepdims=True)


@lru_cache
def load_index():
    """Split every file into paragraphs and embed them once."""
    chunks = []
    for file in sorted((BASE / "knowledge").glob("*.md")):
        for text in file.read_text(encoding="utf-8").split("\n\n"):
            text = text.strip()
            if text and not text.startswith("#"):
                chunks.append({"title": file.stem, "snippet": text})
    if not chunks:
        raise RuntimeError("Add at least one .md file to knowledge/")
    return chunks, embed([c["snippet"] for c in chunks], "search_document")


def retrieve(question, count=3):
    """Return the paragraphs closest in meaning to the question."""
    chunks, matrix = load_index()
    scores = matrix @ embed([question], "search_query")[0]
    return [chunks[i] for i in np.argsort(scores)[::-1][:count]]


@app.post("/api/chat")
def chat(body: Question):
    try:
        sources = retrieve(body.question)
        reply = client().chat(
            model=CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "Answer only from the documents. "
                    "If they do not contain the answer, say you don't know.",
                },
                {"role": "user", "content": body.question},
            ],
            documents=[{"data": source} for source in sources],
        )
    except KeyError:
        raise HTTPException(500, "COHERE_API_KEY is not set")
    except cohere.TooManyRequestsError:
        raise HTTPException(429, "Cohere limit reached. Try again later.")
    except cohere.core.ApiError as error:
        raise HTTPException(502, f"Cohere returned error {error.status_code}")
    answer = "".join(p.text for p in reply.message.content if p.type == "text")
    return {"answer": answer, "sources": sources}


app.mount("/", StaticFiles(directory=BASE / "static", html=True), name="static")