# 🏗️ Terraform RAG Chatbot

A local Retrieval-Augmented Generation (RAG) chatbot that answers questions about Terraform using official HashiCorp documentation. Built entirely with open-source tools — no OpenAI, no API costs, runs fully on your machine.

<!-- Screenshot -->
![Terraform RAG Chatbot](assets/screenshot.png)

![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red?style=flat-square&logo=streamlit)
![Ollama](https://img.shields.io/badge/Ollama-llama3.2:3b-green?style=flat-square)
![FAISS](https://img.shields.io/badge/Vector_Store-FAISS-orange?style=flat-square)

---

## What it does

Ask any question about Terraform and get answers grounded in the official docs — not hallucinated from training data.

```
"How does Terraform state work?"
"What is the difference between locals and variables?"
"How do I use modules in Terraform?"
```

Every answer includes source attribution so you can verify where the information came from.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    DATA PIPELINE                        │
│                                                         │
│  HashiCorp GitHub ──► Chunker ──► Embedder ──► FAISS   │
│  (MDX docs)           (500 tok)   (MiniLM-L6)  (index) │
└─────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────┐
│                    QUERY PIPELINE                       │
│                                                         │
│  User Question                                          │
│       │                                                 │
│       ▼                                                 │
│  Embed Question ──► FAISS Search ──► Top 5 Chunks      │
│  (MiniLM-L6)        (cosine sim)                        │
│                                          │              │
│                                          ▼              │
│                                   Build Prompt          │
│                                          │              │
│                                          ▼              │
│                                   LLaMA 3.2:3b          │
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
| LLM | LLaMA 3.2:3b via Ollama | Free, local, no API key needed |
| Embeddings | all-MiniLM-L6-v2 | Lightweight, fast on CPU/MPS |
| Vector Store | FAISS | No pydantic conflicts, production-grade |
| UI | Streamlit | Fast to build, clean interface |
| Data Source | HashiCorp GitHub MDX | Official docs, clean markdown |

---

## Project Structure

```
terraform-rag-chatbot/
├── config/
│   ├── __init__.py
│   ├── config.py          # loads CONFIG.yaml
│   └── CONFIG.yaml        # all settings in one place
│
├── ingest/
│   ├── scrape_docs.py     # BeautifulSoup scraper (learning exercise)
│   ├── github_downloader.py  # GitHub MDX downloader (primary data source)
│   ├── chunker.py         # splits docs into 500 token chunks
│   └── embedder.py        # embeds chunks and stores in FAISS
│
├── retriever/
│   └── retriever.py       # encodes query, searches FAISS
│
├── chatbot/
│   └── chatbot.py         # builds prompt, calls LLaMA via Ollama
│
├── app/
│   └── app.py             # Streamlit UI
│
├── data/                  # gitignored
│   ├── raw/               # downloaded docs
│   ├── processed/         # chunks.json
│   └── vectorstore/       # FAISS index + metadata
│
├── .env.example
├── pyproject.toml
└── README.md
```

---

## Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/terraform-rag-chatbot.git
cd terraform-rag-chatbot
```

### 2. Install dependencies

```bash
pip install -e .
```

### 3. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your GitHub token (needed for doc downloading):
```
GITHUB_TOKEN=your_github_token_here
```

Get a free token at: GitHub → Settings → Developer Settings → Personal Access Tokens

### 4. Pull the LLM

```bash
ollama pull llama3.2:3b
```

### 5. Run the data pipeline

```bash
# Download Terraform docs from GitHub
python ingest/github_downloader.py

# Chunk the docs
python ingest/chunker.py

# Generate embeddings and build FAISS index
python ingest/embedder.py
```

### 6. Start the chatbot

```bash
# Start Ollama in one terminal
ollama serve

# Start the UI in another terminal
streamlit run app/app.py
```

---

## Configuration

All settings live in `config/CONFIG.yaml` — no hardcoded values anywhere:

```yaml
embeddings:
  model_name: all-MiniLM-L6-v2
  device: "mps"        # mps for Apple Silicon, cpu for Intel

llm:
  model: "llama3.2:3b"
  temperature: 0.2
  max_tokens: 1024

chunking:
  chunk_size: 500
  chunk_overlap: 50

vector_store:
  provider: "faiss"
  top_k: 5
```

---

## Design Decisions

**Why FAISS over ChromaDB?**
ChromaDB has a known incompatibility with Python 3.14 due to a `pydantic.v1` conflict. FAISS has no such dependency, is battle-tested at scale (used at Meta), and forces you to understand what's happening — metadata is managed explicitly rather than hidden behind an abstraction.

**Why GitHub MDX over web scraping?**
HashiCorp's docs site is a Next.js SPA — BeautifulSoup only captures static HTML, missing most JS-rendered content. The GitHub repo contains the same docs as raw MDX files, giving clean and complete markdown without any scraping limitations. Both approaches are included in the repo as a learning exercise.

**Why LLaMA 3.2:3b?**
Runs comfortably on 8GB unified memory (Apple Silicon) with no GPU required. Small enough to be fast, capable enough for focused Q&A on a specific domain like Terraform.

---

## What I Learned

- How RAG pipelines work end to end — from raw documents to grounded LLM answers
- The difference between semantic search (FAISS) and exact search (SQL)
- Why chunking strategy matters — too large loses precision, too small loses context
- How embedding models turn text into vectors that capture semantic meaning
- Prompt engineering for RAG — instructing the model to stay grounded in context
- Practical tradeoffs between different vector stores and LLM providers

---

## Roadmap

- [ ] Add streaming responses
- [ ] Improve chunking with semantic splitting on separators
- [ ] Add re-ranking of retrieved chunks
- [ ] Support multiple Terraform provider docs
- [ ] Add conversation memory

---

## License

MIT