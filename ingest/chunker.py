import json
from pathlib import Path

from config.config import config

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
                source = line.split(":", 1)[1].strip()
            else:
                content_lines.append(line.strip())

        text = "\n".join(content_lines).strip()
        return text, source


def split_recursive(text: str, separators: list, chunk_size: int) -> list[str]:
    """
    Recursively split text using separators in order.
    Tries \n\n first, then \n, then " ".
    Returns list of pieces all smaller than chunk_size.
    """
    # Base case — no separators left, split by words
    if not separators:
        words = text.split(" ")
        pieces = []
        current = ""
        for word in words:
            if len(current) + len(word) + 1 <= chunk_size:
                current += ("" if current == "" else " ") + word
            else:
                if current:
                    pieces.append(current)
                current = word
        if current:
            pieces.append(current)
        return pieces

    # Split on current separator
    separator = separators[0]  # takes the first index of the chopped list passed
    parts = [p for p in text.split(separator) if p.strip()]  # filter empty strings

    pieces = []
    for part in parts:
        if len(part) <= chunk_size:
            # fits — keep as is
            pieces.append(part.strip())
        else:
            # too big — recurse with next separator
            smaller = split_recursive(part, separators[1:], chunk_size)
            pieces.extend(smaller)

    return pieces


def merge_chunks(pieces: list[str], chunk_size: int, chunk_overlap: int) -> list[dict]:
    """
    Greedily merge small pieces into chunks up to chunk_size.
    Carries over chunk_overlap chars from end of each chunk into the next.
    """
    chunks = []
    current = ""

    for piece in pieces:
        # +1 for the newline we add between pieces
        if len(current) + len(piece) + 1 <= chunk_size:
            current += ("" if current == "" else "\n") + piece
        else:
            # current chunk is full — save it
            if current:
                chunks.append({"text": current})

            # carry overlap from end of previous chunk into next
            overlap_text = current[-chunk_overlap:] if chunk_overlap > 0 else ""
            current = overlap_text + piece

    # don't forget the last chunk
    if current:
        chunks.append({"text": current})

    return chunks


def chunk_text(text: str, chunk_size: int, chunk_overlap: int, separators: list) -> list[dict]:
    """
    Main chunking function — splits then merges.
    """
    # Step 1 — split into small pieces respecting natural boundaries
    pieces = split_recursive(text, separators, chunk_size)

    # Step 2 — merge pieces back into chunks of the right size with overlap
    chunks = merge_chunks(pieces, chunk_size, chunk_overlap)

    return chunks


def process_documents():
    # import raw directory
    raw_dir = Path("data/raw/github_mdx")
    all_files_path = list(raw_dir.rglob("*.txt"))
    chunk_id = 0
    final_chunks = []
    for file_path in all_files_path:
        text, source = extract_text_and_source(file_path)
        text_chunks = chunk_text(text, chunk_size, chunk_overlap, separators)

        for text_chunk in text_chunks:
            final_chunks.append(
                {"chunk_id": chunk_id, "source": source, "text": text_chunk["text"]}
            )
            chunk_id += 1

    # Save to processed
    output_path = Path(config["data"]["processed_docs_dir"]) / "chunks.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(final_chunks, f, indent=2)

    print(f"Saved {len(final_chunks)} chunks to {output_path}")
    return final_chunks


if __name__ == "__main__":
    process_documents()
