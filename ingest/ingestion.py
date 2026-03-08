import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from config import config

TERRAFORM_PAGES = [
    "https://developer.hashicorp.com/terraform/docs",
    "https://developer.hashicorp.com/terraform/language",
    "https://developer.hashicorp.com/terraform/language/resources",
    "https://developer.hashicorp.com/terraform/language/variables",
    "https://developer.hashicorp.com/terraform/language/outputs",
    "https://developer.hashicorp.com/terraform/language/modules",
    "https://developer.hashicorp.com/terraform/language/state",
    "https://developer.hashicorp.com/terraform/language/providers",
    "https://developer.hashicorp.com/terraform/cli",
    "https://developer.hashicorp.com/terraform/language/functions",
]

Headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def fetch_page(url: str) -> str | None:
    """Fetch raw html from url, return none if not found"""
    """    Note: HashiCorp's site is a Next.js SPA so JS-rendered content
    won't appear here. We extract whatever is in the static HTML.
    This is still useful for learning BS4 parsing."""
    try:
        response = requests.get(url, headers=Headers, timeout=10)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Error failed to fetch for Exception {e}")
        return None


def parse_page(html: str) -> str:
    """Extract Readable text from HTML using Beautiful Soup"""

    soup = BeautifulSoup(html, "html.parser")

    # Remove noise tags - scripts, styles, nav, footer
    for tag in soup(["script", "stlyle", "footer", "head", "nav"]):
        tag.decompose()

    # Try to find main area content first
    main_content = soup.find("main") or soup.find("article") or soup.body

    if main_content:
        text = main_content.get_text(separator="\n")
    else:
        text = soup.get_text(separator="\n")

    # Clean excessive whitespaces
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)

    return cleaned


def save_text(text: str, url: str, output_dir: Path) -> str:
    slug = url.replace("https://", "").replace("/", "_").replace(".", "_")
    filename = output_dir / f"{slug}.txt"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"SOURCE: {url} \n")
        f.write("=" * 60 + "\n\n")
        f.write(text)

    print(f"Saved {filename.name} {len(text)} chars")


def scrape_all():
    """Main function — scrapes all pages and saves to data/raw."""
    # Load paths from config
    output_dir = Path(config["data"]["raw_data_dir"])
    delay = config["scapper"]["delay_between_requests"]

    # create output directory if not present
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Starting scrape → saving to {output_dir}/\n")

    for i, url in enumerate(TERRAFORM_PAGES):
        print(f"[{i+1}/{len(TERRAFORM_PAGES)}] Fetching: {url}")

        html = fetch_page(url)
        if html:
            text = parse_page(html)
            if len(text) < 200:
                # Very short = JS-rendered page, content didn't load
                print(
                    f"  [WARN] Very little text extracted ({len(text)} chars) — likely JS-rendered"
                )
        save_text(text, url, output_dir)

        if i < len(TERRAFORM_PAGES) - 1:
            time.sleep(delay)

    print(f"\nDone! {len(TERRAFORM_PAGES)} pages processed.")


if __name__ == "__main__":
    scrape_all()
