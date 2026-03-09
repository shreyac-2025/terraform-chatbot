# 🏗️ Terraform RAG Chatbot

A local Retrieval-Augmented Generation (RAG) chatbot that answers questions about Terraform using official HashiCorp documentation. Built entirely with open-source tools — no OpenAI, no API costs, runs fully on your machine.

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red?style=flat-square&logo=streamlit)
![Ollama](https://img.shields.io/badge/Ollama-qwen3:4b-green?style=flat-square)
![FAISS](https://img.shields.io/badge/Vector_Store-FAISS-orange?style=flat-square)
![uv](https://img.shields.io/badge/package_manager-uv-DE5FE9?style=flat-square)

---

## What it does

Ask any question about Terraform and get answers grounded in the official docs — not hallucinated from training data.

```
"How does Terraform state work?"
"What is the difference between locals and variables?"
"How do I use modules in Terraform?"
```

Every answer includes source attribution so you can verify where the information came from. If no relevant context is found above a similarity threshold, the chatbot says so rather than guessing.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    DATA PIPELINE                        │
│                                                         │
│  HashiCorp GitHub ──► Chunker ──► Embedder ──► FAISS   │
│  (MDX docs)        (separator    (MiniLM-L6)  (index)  │
│                     aware)                              │
└─────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────┐
│                    QUERY PIPELINE                       │
│                                                         │
│  User Question                                          │
│       │                                                 │
│       ▼                                                 │
│  Embed Question ──► FAISS Search ──► Score Filter       │
│  (MiniLM-L6)        (cosine sim)     (threshold 0.3)    │
│                                          │              │
│                                          ▼              │
│                                   Build Prompt          │
│                                          │              │
│                                          ▼              │
│                                   Qwen3:4b              │
│                                   (via Ollama)          │
│                                          │              │
│                                          ▼              │
│                                   Answer + Sources      │
└─────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Component | Tool | Why |
|---|---|---|
| LLM | Qwen3:4b via Ollama | Strong instruction following, free, fully local |
| Embeddings | all-MiniLM-L6-v2 | Lightweight, fast on CPU/MPS, 384-dim vectors |
| Vector Store | FAISS | No pydantic conflicts, production-grade, Meta-backed |
| UI | Streamlit | Clean interface with theme switcher and persistent history |
| Data Source | HashiCorp GitHub MDX | Official docs, clean markdown, no JS rendering issues |
| Packaging | uv | Fast modern Python package manager |
| Code Quality | ruff + pre-commit | Auto-formatting and lint checks on every commit |

---

## Project Structure

```
terraform-rag-chatbot/
├── config/
│   ├── __init__.py
│   ├── config.py             # loads CONFIG.yaml
│   └── CONFIG.yaml           # single source of truth for all settings
│
├── ingest/
│   ├── scrape_docs.py        # BeautifulSoup scraper (learning exercise)
│   ├── github_downloader.py  # GitHub MDX downloader (primary data source)
│   ├── chunker.py            # separator-aware chunking with overlap
│   └── embedder.py           # embeds chunks, stores in FAISS
│
├── retriever/
│   └── retriever.py          # encodes query, filters by score threshold
│
├── chatbot/
│   └── chatbot.py            # builds prompt, calls Qwen via Ollama
│
├── app/
│   └── app.py                # Streamlit UI with themes + history
│
├── .streamlit/
│   └── config.toml           # forces light theme base
│
├── data/                     # gitignored
│   ├── raw/                  # downloaded docs
│   ├── processed/            # chunks.json
│   └── vectorstore/          # FAISS index + metadata.json
│
├── .env.example
├── .pre-commit-config.yaml
├── ruff.toml
├── pyproject.toml
└── README.md
```

---

## Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed
- [uv](https://docs.astral.sh/uv/) installed

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/terraform-rag-chatbot.git
cd terraform-rag-chatbot
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your GitHub token:
```
GITHUB_TOKEN=your_github_token_here
```

Get a free token at: GitHub → Settings → Developer Settings → Personal Access Tokens → Tokens (classic) → only needs `public_repo` read scope.

### 4. Pull the LLM

```bash
ollama pull qwen3:4b
```

### 5. Run the data pipeline

```bash
# Download Terraform docs from GitHub
uv run python ingest/github_downloader.py

# Chunk the docs
uv run python ingest/chunker.py

# Generate embeddings and build FAISS index
uv run python ingest/embedder.py
```

### 6. Start the chatbot

```bash
# terminal 1
ollama serve

# terminal 2
uv run streamlit run app/app.py
```

---

## Configuration

All settings live in `config/CONFIG.yaml` — no hardcoded values anywhere in the codebase:

```yaml
embeddings:
  model_name: all-MiniLM-L6-v2
  device: "mps"        # mps for Apple Silicon, cpu for Intel

llm:
  model: "qwen3:4b"
  temperature: 0.2
  max_tokens: 1024

chunking:
  chunk_size: 500
  chunk_overlap: 50
  separators: ["\n\n", "\n", " "]

vector_store:
  provider: "faiss"
  top_k: 5
  min_score: 0.3       # chunks below this similarity score are discarded
```

---

## Design Decisions

**Why FAISS over ChromaDB?**
ChromaDB has a known incompatibility with Python 3.14 due to a `pydantic.v1` conflict. FAISS has no such dependency, is battle-tested at scale (used at Meta in production), and forces explicit understanding — metadata is managed separately rather than hidden behind an abstraction.

**Why GitHub MDX over web scraping?**
HashiCorp's docs site is a Next.js SPA — BeautifulSoup only captures static HTML, missing most JS-rendered content. The GitHub repo publishes the same docs as raw MDX files giving clean, complete markdown. Both approaches are included in the repo as a learning exercise showing the tradeoff.

**Why Qwen3:4b over LLaMA 3.2:3b?**
RAG models don't need domain knowledge — they need strong reading comprehension and instruction following to stay grounded in retrieved context. Qwen3:4b scores better on instruction-following benchmarks while running comfortably on Apple Silicon without a GPU. The model swap required changing one line in `CONFIG.yaml` — a direct benefit of the config-driven architecture.

**Why separator-aware chunking?**
Character-count splitting cuts mid-sentence and mid-word, fragmenting meaning and hurting retrieval quality. Separator-aware chunking tries `\n\n` (paragraphs) first, then `\n` (lines), then `" "` (words) — preserving natural language boundaries. Chunks are then greedily merged back up to `chunk_size` with `chunk_overlap` carried between chunks to avoid losing context at boundaries.

**Why a similarity score threshold?**
FAISS always returns `top_k` results regardless of relevance. Without a threshold, irrelevant chunks get passed to the LLM for off-topic questions, causing hallucination or misleading source attribution. Filtering below `0.3` cosine similarity discards chunks where the angle between query and chunk vectors is too large to be meaningful.

**Why CONFIG.yaml over hardcoded values?**
Swapping models, adjusting chunk sizes, or changing thresholds requires touching one file rather than hunting through scripts. It also makes the project's architecture immediately readable to anyone who clones the repo.

---

## What I Learned

- How RAG pipelines work end to end — from raw documents to grounded LLM answers
- Why chunking strategy matters — character splitting fragments meaning, separator-aware splitting preserves it
- How FAISS cosine similarity scores work — angle between vectors, not just distance
- Why retrieval quality has higher leverage than model quality in RAG systems
- The difference between generic benchmarks (MMLU, HumanEval) and what actually matters for domain-specific RAG (TruthfulQA, MT-Bench)
- Why benchmark contamination means task-specific evaluation beats leaderboard scores
- Practical tradeoffs between vector stores — metadata management, dependency conflicts, abstraction levels
- How pre-commit hooks with ruff enforce code quality automatically before every commit

---

## Roadmap

- [ ] Automated weekly pipeline to keep docs up to date
- [ ] Support multiple Terraform provider docs (AWS, Azure, GCP)
- [ ] Task-specific evaluation comparing model performance on Terraform Q&A
- [ ] Add re-ranking of retrieved chunks
- [ ] Add streaming responses

---

## License

MIT
