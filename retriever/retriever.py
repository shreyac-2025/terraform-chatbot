import json
from pathlib import Path

import faiss
from sentence_transformers import SentenceTransformer

from config.config import config


class TextRetriever:
    def __init__(self):
        # top k results
        self.top_k = config["vector_store"]["top_k"]

        # call embeddings model
        model_name = config["embeddings"]["model_name"]
        print(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)

        index_path = Path(config["vector_store"]["persist_directory"]) / "index.faiss"
        metadata_path = (
            Path(config["vector_store"]["persist_directory"]) / "metadata.json"
        )  # data/vectorstore/metadata.json

        # load faiss index from disk
        self.index = faiss.read_index(str(index_path))

        # load metadata from disk
        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

    def retrieve(self, question: str):
        # turn question into vector
        embedding = self.model.encode([question])
        # normalize
        faiss.normalize_L2(embedding)
        # search
        distances, indicies = self.index.search(embedding, k=self.top_k)

        results = []

        for score, idx in zip(distances[0], indicies[0]):
            if idx == -1:
                continue
            if score < 0.3:
                continue
            results.append({**self.metadata[idx], "score": float(score)})
        return results


if __name__ == "__main__":
    retrieveObj = TextRetriever()
    question = input("Ask a Terraform question: ")  # waits for user to type
    res = retrieveObj.retrieve(question)
    print(res)
