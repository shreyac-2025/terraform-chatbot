from pathlib import Path
import os 
from config import config 
import json

chunk_size = config["chunking"]["chunk_size"]
chunk_overlap = config["chunking"]["chunk_overlap"]
separators = config["chunking"]["separators"]

def extract_text_and_source(file_path: str):
    # extract source and url for the json object
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        source = None
        content_lines = []
        for line in lines:
            if line.startswith("SOURCE:"):
                source = line.split(":",1)[1].strip()
            else:
                content_lines.append(line.strip())

        text = "\n".join(content_lines).strip()
        return text, source


def chunk_text(text, chunk_size, chunk_overlap):
    chunks = []
    start = 0
    chunk_id = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        chunks.append({
            "text" : chunk
        })
        start += chunk_size - chunk_overlap
    return chunks


def process_documents():

    # import raw directory
    raw_dir = Path("data/raw/github_mdx")
    all_files_path = list(raw_dir.rglob("*.txt"))
    chunk_id = 0
    final_chunks = []
    for file_path in all_files_path:
        text, source = extract_text_and_source(file_path)
        text_chunks = chunk_text(text, chunk_size, chunk_overlap)
        
        for text_chunk in text_chunks:
            final_chunks.append(
                {
                    "chunk_id" : chunk_id,
                    "source" : source,
                    "text" : text_chunk["text"]
                }
            )
            chunk_id += 1
        
    #Save to processed 
    output_path = Path(config["data"]["processed_docs_dir"]) / "chunks.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding = "utf-8") as f:
        json.dump(final_chunks, f, indent=2)

    print(f"Saved {len(final_chunks)} chunks to {output_path}")
    return final_chunks



            
if __name__ == "__main__":
    process_documents()
