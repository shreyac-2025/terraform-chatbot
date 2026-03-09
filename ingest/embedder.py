import json
from pathlib import Path

import faiss
from sentence_transformers import SentenceTransformer

from config.config import config


class TextEmbedder:
    def __init__(self):
        # Initialize model for embeddings
        model_name = config["embeddings"]["model_name"]
        print(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)

        # MiniLM-L6-v2 always produces 384 dimensional vectors
        self.embedding_dim = 384
        # ── Step 2: Initialize FAISS index ─────────────────────────
        # IndexFlatIP = Inner Product (cosine similarity when vectors are normalized)
        self.index = faiss.IndexFlatIP(self.embedding_dim)
        # This is where we manually store metadata since FAISS only stores vectors
        self.metadata = []
        print("FAISS index ready")

    def load_chunks(self) -> list[dict]:
        # ── Step 3: Load chunks.json ───────────────────────────────
        chunks_path = Path(config["data"]["processed_docs_dir"]) / "chunks.json"
        with open(chunks_path, "r", encoding="utf-8") as f:
            chunks = json.load(f)
        print(f"Loaded {len(chunks)} chunks")
        return chunks

    def embed_and_store(self):
        chunks = self.load_chunks()
        batch_size = 64
        total = len(chunks)

        for i in range(0, total, batch_size):
            batch = chunks[i : i + batch_size]
            texts = [chunk["text"] for chunk in batch]

            # ── Step 4: Generate embeddings ────────────────────────
            embeddings = self.model.encode(texts, show_progress_bar=False)

            # ── Step 5: Normalize vectors ──────────────────────────
            # Normalization is required for cosine similarity with IndexFlatIP
            # It scales each vector to length 1 so dot product = cosine similarity
            faiss.normalize_L2(embeddings)

            # ── Step 6: Add vectors to FAISS index ─────────────────
            self.index.add(embeddings)

            # ── Step 7: Store metadata separately ─────────────────
            # FAISS only stores vectors — we track sources/chunk_ids ourselves
            for chunk in batch:
                self.metadata.append(
                    {
                        "chunk_id": chunk["chunk_id"],
                        "source": chunk["source"],
                        "text": chunk["text"],
                    }
                )

            print(f"  Processed batch {i // batch_size + 1} ({min(i + batch_size, total)}/{total})")

        self.save(total)

    def save(self, total: int):
        # ── Step 8: Save FAISS index and metadata to disk ──────────
        output_dir = Path(config["vector_store"]["persist_directory"])
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save FAISS index — this is the binary file with all vectors
        index_path = output_dir / "index.faiss"
        faiss.write_index(self.index, str(index_path))

        # Save metadata — this is the JSON with sources and text
        metadata_path = output_dir / "metadata.json"
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, indent=2)

        print(f"\nDone! {total} chunks embedded and stored")
        print(f"  FAISS index → {index_path}")
        print(f"  Metadata    → {metadata_path}")


if __name__ == "__main__":
    embedder = TextEmbedder()
    embedder.embed_and_store()
