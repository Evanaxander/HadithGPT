import os
import json
import httpx
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import pickle
import numpy as np
from typing import List, Tuple
import re
from dotenv import load_dotenv

# ─── Config ───────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE    = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "nvidia/nemotron-3-super-120b-a12b:free"
EMBED_MODEL        = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K              = 8          # chunks to retrieve
CHUNK_SIZE         = 600        # characters per chunk
CHUNK_OVERLAP      = 100

INDEX_PATH  = Path("data/index.pkl")
CHUNKS_PATH = Path("data/chunks.pkl")
PDF_DIR     = Path("data/pdfs")

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

# ─── Data models ──────────────────────────────────────────────────────────────
class Question(BaseModel):
    question: str

class Answer(BaseModel):
    answer: str
    sources: List[str]
    evidence: List[str]

# ─── Embedding (local, free, no API needed) ────────────────────────────────
_embed_model = None

def get_embed_model():
    global _embed_model
    if _embed_model is None:
        from sentence_transformers import SentenceTransformer
        _embed_model = SentenceTransformer(EMBED_MODEL)
    return _embed_model

def embed(texts: List[str]) -> np.ndarray:
    model = get_embed_model()
    return model.encode(texts, show_progress_bar=False, normalize_embeddings=True)

# ─── Chunking ─────────────────────────────────────────────────────────────────
def chunk_text(text: str, source_name: str) -> List[dict]:
    chunks = []
    start  = 0
    while start < len(text):
        end   = start + CHUNK_SIZE
        chunk = text[start:end].strip()
        if len(chunk) > 80:
            chunks.append({"text": chunk, "source": source_name})
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks

# ─── Index management ─────────────────────────────────────────────────────────
_chunks = []   # list of dicts  {text, source}
_index  = None # np array of embeddings

def build_index():
    global _chunks, _index
    from pypdf import PdfReader

    all_chunks = []
    pdf_files  = list(PDF_DIR.glob("*.pdf"))

    if not pdf_files:
        print("[WARN] No PDFs found in data/pdfs/. Run with empty index.")
        _chunks = []
        _index  = np.zeros((0, 384), dtype=np.float32)
        return

    print(f"[INDEX] Building from {len(pdf_files)} PDFs ...")
    for pdf_path in pdf_files:
        try:
            reader = PdfReader(str(pdf_path))
            text   = "\n".join(p.extract_text() or "" for p in reader.pages)
            text   = re.sub(r'\s+', ' ', text)
            chunks = chunk_text(text, pdf_path.stem)
            all_chunks.extend(chunks)
            print(f"  [{pdf_path.stem}] {len(chunks)} chunks")
        except Exception as e:
            print(f"  [ERR] {pdf_path.name}: {e}")

    print(f"[INDEX] Embedding {len(all_chunks)} chunks ...")
    texts      = [c["text"] for c in all_chunks]
    embeddings = embed(texts)

    _chunks = all_chunks
    _index  = embeddings

    # Save to disk
    with open(INDEX_PATH, "wb") as f: pickle.dump(_index,  f)
    with open(CHUNKS_PATH, "wb") as f: pickle.dump(_chunks, f)
    print("[INDEX] Done.")

def load_or_build():
    global _chunks, _index
    if INDEX_PATH.exists() and CHUNKS_PATH.exists():
        print("[INDEX] Loading from cache ...")
        with open(INDEX_PATH,  "rb") as f: _index  = pickle.load(f)
        with open(CHUNKS_PATH, "rb") as f: _chunks = pickle.load(f)
        print(f"[INDEX] {len(_chunks)} chunks loaded.")
    else:
        build_index()

def retrieve(query: str, top_k: int = TOP_K) -> List[dict]:
    if len(_chunks) == 0:
        return []
    q_emb   = embed([query])[0]
    scores  = _index @ q_emb          # cosine sim (already normalized)
    indices = np.argsort(scores)[::-1][:top_k]
    return [{"chunk": _chunks[i], "score": float(scores[i])} for i in indices]

# ─── LLM call via OpenRouter ──────────────────────────────────────────────────
SYSTEM_PROMPT = """You are an Islamic knowledge assistant that ONLY answers from provided source excerpts.

STRICT RULES:
1. Begin EVERY answer with: "Praise be to Allah, and blessings and peace be upon the Messenger of Allah:"
2. End EVERY answer with: "And Allah knows best, for He alone knows what is right and the Truth."
3. Answer ONLY from the provided context chunks. Do NOT use outside knowledge.
4. If the context does not contain enough information, say: "The provided authentic sources do not contain a direct answer to this question. And Allah knows best."
5. Always cite the source book when referencing a hadith or ayah.
6. Be precise, respectful, and scholarly in tone.
7. Do not speculate or give opinions. Stick to what the sources say.
"""

async def call_llm(question: str, context_chunks: List[dict]) -> str:
    if not OPENROUTER_API_KEY:
        raise HTTPException(500, "OPENROUTER_API_KEY not set.")

    context_text = "\n\n---\n\n".join(
        f"[Source: {c['chunk']['source']}]\n{c['chunk']['text']}"
        for c in context_chunks
    )

    user_msg = f"""Context from authentic Islamic sources:
{context_text}

Question: {question}

Answer based strictly on the context above. Cite sources inline."""

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_msg}
        ],
        "temperature": 0.2,
        "max_tokens": 1024
    }

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type":  "application/json",
        "HTTP-Referer":  "https://islamic-assistant.app",
        "X-Title":       "Islamic Knowledge Assistant"
    }

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(OPENROUTER_BASE, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

# ─── Routes ───────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, load_or_build)

@app.post("/api/ask", response_model=Answer)
async def ask(q: Question):
    question = q.question.strip()
    if not question:
        raise HTTPException(400, "Empty question.")

    hits = retrieve(question)

    # Filter low-confidence chunks
    good_hits   = [h for h in hits if h["score"] > 0.30]
    final_hits  = good_hits if good_hits else hits[:3]

    sources  = list(dict.fromkeys(h["chunk"]["source"] for h in final_hits))
    evidence = [h["chunk"]["text"][:200] + "..." for h in final_hits[:3]]

    answer = await call_llm(question, final_hits)

    return Answer(answer=answer, sources=sources, evidence=evidence)

@app.get("/api/status")
async def status():
    return {"chunks": len(_chunks), "ready": len(_chunks) > 0}

@app.post("/api/rebuild-index")
async def rebuild():
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, build_index)
    return {"status": "done", "chunks": len(_chunks)}

# ─── Serve frontend ───────────────────────────────────────────────────────────
frontend_path = Path("../frontend")
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

    @app.get("/")
    async def root():
        return FileResponse(str(frontend_path / "index.html"))
