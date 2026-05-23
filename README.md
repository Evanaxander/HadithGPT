<<<<<<< HEAD
<<<<<<< HEAD
# HadithGPT
=======
=======
>>>>>>> fec02ed98b58b841facb5fba3ba014316d2315e6
# Islamic Knowledge Assistant

A RAG-powered chatbot that answers Islamic questions **strictly from authentic primary sources** (Quran, Sahih Bukhari, Sahih Muslim, Abu Dawud, al-Nasa'i, Ibn Majah, Muwatta Malik).

---

## Project Structure

```
islamic-chatbot/
├── backend/
│   ├── server.py          # FastAPI server + RAG pipeline
│   ├── requirements.txt
│   └── data/
│       ├── pdfs/          ← PUT YOUR PDFs HERE
│       ├── index.pkl      (auto-generated)
│       └── chunks.pkl     (auto-generated)
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── scripts/
│   └── build_index.py     # Run once to index your PDFs
├── render.yaml            # Render deployment config
└── README.md
```

---

## Local Setup (VS Code)

### 1. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

> First run downloads the sentence-transformer model (~90 MB). One-time only.

### 2. Add your PDFs

Copy all your PDF files into:
```
backend/data/pdfs/
```

Suggested naming (matches source display):
- `en_Sahih_Al-Bukhari.pdf`
- `en_Sahih_Muslim.pdf`
- `dawud.pdf`
- `Sunan-an-Nasa-i-Vol-1-English.pdf` ... (all 5 volumes)
- `Sunan-Ibn-Majah-Vol-1.pdf` ... (all 5 volumes)
- `al-muwatta-of-imam-malik-ibn-anas-m.pdf`
- `Holy-Quran-English.pdf`
- `The-Quran-Saheeh-International.pdf`

### 3. Set your OpenRouter API key

Get a free key at https://openrouter.ai

**Windows (PowerShell):**
```powershell
$env:OPENROUTER_API_KEY = "sk-or-..."
```

**Mac/Linux:**
```bash
export OPENROUTER_API_KEY="sk-or-..."
```

Or create a `.env` file in `backend/` (install `python-dotenv` and add `load_dotenv()` to server.py):
```
OPENROUTER_API_KEY=sk-or-...
```

### 4. Build the index (first time only)

```bash
cd backend
python ../scripts/build_index.py
```

This reads all PDFs, chunks and embeds them, and saves `data/index.pkl` + `data/chunks.pkl`.
**Only needs to run once** (or when you add new PDFs).

### 5. Start the server

```bash
cd backend
uvicorn server:app --reload --port 8000
```

Open http://localhost:8000 in your browser.

---

## Rebuild index after adding new PDFs

```bash
cd backend
python ../scripts/build_index.py
```

Or hit the API endpoint:
```bash
curl -X POST http://localhost:8000/api/rebuild-index
```

---

## Deploy to Render (free tier)

1. Push the project to a GitHub repo.
2. Go to https://render.com and create a **Web Service**.
3. Connect your repo, set **Root Directory** to `backend`.
4. Add the environment variable `OPENROUTER_API_KEY` in the Render dashboard.
5. Render will run `pip install -r requirements.txt` then `uvicorn server:app ...`

**Important:** The free Render tier has no persistent disk. Upload a pre-built `index.pkl` + `chunks.pkl` to your repo (or use Render's paid disk option via `render.yaml`).

**Easiest approach for free tier:**
- Build the index locally.
- Commit `backend/data/index.pkl` and `backend/data/chunks.pkl` to git.
- Push to GitHub. Render will use them directly.

> Note: pkl files can be large (depends on PDF count). Use `.gitignore` only if using Render's paid disk.

---

## Free Model on OpenRouter

The default model is `mistralai/mistral-7b-instruct:free` which is **free** on OpenRouter.
Other free options you can swap in `server.py`:
- `google/gemma-3-12b-it:free`
- `meta-llama/llama-3.1-8b-instruct:free`
- `qwen/qwen3-8b:free`

---

## How it works

1. **Indexing:** All PDFs are chunked (600 chars, 100 overlap) and embedded with `all-MiniLM-L6-v2` (local, free, no API).
2. **Retrieval:** User question is embedded, cosine similarity against all chunks, top-8 retrieved.
3. **Generation:** Retrieved chunks + question sent to OpenRouter LLM with strict system prompt.
4. **Answer:** Always starts with "Praise be to Allah..." and ends with "And Allah knows best."
5. **No hallucination:** System prompt explicitly forbids answering outside the provided context.

---

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/ask` | Ask a question |
| GET  | `/api/status` | Check index status |
| POST | `/api/rebuild-index` | Rebuild from PDFs |

### Ask example:
```bash
curl -X POST http://localhost:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the ruling on fasting in Ramadan?"}'
```
<<<<<<< HEAD
>>>>>>> fec02ed9 (In Sha Allah)
=======
>>>>>>> fec02ed98b58b841facb5fba3ba014316d2315e6
