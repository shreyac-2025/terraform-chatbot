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

# ── GitHub API settings ────────────────────────────────────────────────────────
REPO_OWNER = "hashicorp"
REPO_NAME = "terraform"
BRANCH = "main"
DOCS_PATH = "website/docs"  # folder inside the repo we care about

HEADERS = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

def debug_repo_structure():
    """Peek at what's actually in the repo tree"""
    url = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/git/trees/{BRANCH}?recursive=1"
    
    response = requests.get(url, headers=HEADERS, timeout=15)
    response.json()
    
    tree = response.json().get("tree", [])
    
    # Print first 50 paths so we can see the structure
    print("=== FIRST 50 PATHS IN REPO ===")
    for item in tree[:50]:
        print(item["path"])
    
    # Also check if 'website' folder even exists
    website_paths = [item for item in tree if item["path"].startswith("website")]
    print(f"\n=== PATHS STARTING WITH 'website': {len(website_paths)} ===")
    for item in website_paths[:20]:
        print(item["path"])

if __name__ == "__main__":
    debug_repo_structure()
