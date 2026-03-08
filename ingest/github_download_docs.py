import requests
import time
import re 
import os 
from pathlib import Path
from dotenv import load_dotenv
from config import config


# Load token from .env
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

REPO_OWNER = "hashicorp"
REPO_NAME = "web-unified-docs"     
BRANCH = "main"
DOCS_PATH = "content/terraform/v1.14.x/docs"  

HEADERS = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

def get_files_recursive(path: str) -> list[dict]:
    """
    Use GitHub Contents API to recursively walk folders.
    Unlike the tree API, this doesn't get truncated.
    """
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/contents/{path}?ref={BRANCH}"
    
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.raise_for_status()
    
    items = response.json()
    mdx_files = []

    for item in items:
        if item["type"] == "dir":
            # Recurse into subfolder
            print(f"  Scanning folder: {item['path']}")
            mdx_files.extend(get_files_recursive(item["path"]))
        
        elif item["type"] == "file" and item["name"].endswith(".mdx"):
            mdx_files.append({
                "path": item["path"],
                "download_url": item["download_url"]  # direct download link
            })
        
        time.sleep(0.1)  # small delay per API call

    return mdx_files


def download_raw_file(file_path: str) -> str | None:
    """
    Download raw file content directly from GitHub's raw content URL.
    This bypasses the API and just fetches the file like a regular HTTP request.
    """
    raw_url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{BRANCH}/{file_path}"
    
    try:
        response = requests.get(raw_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"  [ERROR] Failed to download {file_path}: {e}")
        return None


def clean_mdx(raw_text: str) -> str:
    """
    Clean MDX content into plain readable text.
    MDX is markdown + JSX components — we want just the text.

    Removes:
    - Frontmatter (--- ... --- at top of file)
    - JSX/HTML style component tags like <Tabs>, <Note>, <CodeBlock>
    - Import statements
    - Export statements
    """
    # Remove frontmatter (everything between --- at start of file)
    raw_text = re.sub(r"^---[\s\S]*?---\n", "", raw_text, flags=re.MULTILINE)

    # Remove import/export lines
    raw_text = re.sub(r"^(import|export).*$", "", raw_text, flags=re.MULTILINE)

    # Remove JSX component tags but keep their inner text content
    # e.g. <Note> some text </Note> → some text
    raw_text = re.sub(r"<[A-Z][^>]*>", "", raw_text)   # opening tags like <Note>
    raw_text = re.sub(r"</[A-Z][^>]*>", "", raw_text)  # closing tags like </Note>
    raw_text = re.sub(r"<[A-Z][^/]*/?>", "", raw_text) # self closing like <Tab />

    # Clean up excessive blank lines (more than 2 in a row → just 1)
    raw_text = re.sub(r"\n{3,}", "\n\n", raw_text)

    return raw_text.strip()


def save_file(text: str, file_path: str, output_dir: Path) -> None:
    """
    Save cleaned text to output directory.
    Preserves the subfolder structure from the repo.
    e.g. website/docs/language/resources.mdx → output_dir/language/resources.txt
    """
    # Strip the leading docs path to get relative path
    # website/docs/language/resources.mdx → language/resources.mdx
    relative_path = Path(file_path).relative_to(DOCS_PATH)
    
    # Change extension to .txt
    save_path = output_dir / relative_path.with_suffix(".txt")
    
    # Create subdirectories if needed
    save_path.parent.mkdir(parents=True, exist_ok=True)

    with open(save_path, "w", encoding="utf-8") as f:
        f.write(f"SOURCE: https://github.com/{REPO_OWNER}/{REPO_NAME}/blob/{BRANCH}/{file_path}\n")
        f.write("=" * 60 + "\n\n")
        f.write(text)

    print(f"  [SAVED] {relative_path} ({len(text)} chars)")


def download_all():
    """Main function — fetches file list, downloads and cleans each one."""

    if not GITHUB_TOKEN:
        raise ValueError("GITHUB_TOKEN not found in .env — please add it")

    output_dir = Path(config["data"]["raw_data_dir"]) / "github_mdx"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1 — get list of all mdx files
    mdx_files = get_files_recursive(DOCS_PATH)

    # Step 2 — download and save each one
    success, failed = 0, 0

    for i, file_info in enumerate(mdx_files):
        file_path = file_info["path"]
        print(f"[{i+1}/{len(mdx_files)}] {file_path}")

        # Download raw content
        raw_text = download_raw_file(file_path)

        if raw_text:
            # Clean MDX syntax
            clean_text = clean_mdx(raw_text)

            if len(clean_text) < 100:
                print(f"  [SKIP] Too short after cleaning ({len(clean_text)} chars)")
                failed += 1
            else:
                save_file(clean_text, file_path, output_dir)
                success += 1
        else:
            failed += 1

        # Small delay to be polite even with a token
        time.sleep(0.3)

    print(f"\nDone! {success} saved, {failed} skipped/failed")
    print(f"Files saved to: {output_dir}")


if __name__ == "__main__":
    download_all()