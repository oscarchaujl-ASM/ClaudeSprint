#!/usr/bin/env python3
"""
arxiv_read.py — Download and read paper content from arXiv

Usage:
    python arxiv_read.py --arxiv-id 2301.12345 --format auto
    python arxiv_read.py --arxiv-id 2301.12345 --format html --output-dir ./papers

Supported formats:
  - auto:  HTML (preferred) → LaTeX source → PDF (fallback)
  - html:  HTML only (newer papers)
  - latex: LaTeX source (tar.gz, all papers)
  - pdf:   PDF only (least preferred)
"""

import argparse
import gzip
import io
import os
import re
import shutil
import sys
import tarfile
import time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
from html.parser import HTMLParser

RATE_LIMIT_SECONDS = 3.1
TIMEOUT_SECONDS = 15

# Simple HTML parser to extract text from <article> or <main> elements
class ArticleHTMLParser(HTMLParser):
    """Extract main article text from arXiv HTML."""

    def __init__(self):
        super().__init__()
        self.in_article = False
        self.text_buffer = []
        self.skip_script = False

    def handle_starttag(self, tag, attrs):
        if tag in ("article", "main"):
            self.in_article = True
        elif tag == "script":
            self.skip_script = True

    def handle_endtag(self, tag):
        if tag in ("article", "main"):
            self.in_article = False
        elif tag == "script":
            self.skip_script = False

    def handle_data(self, data):
        if not self.skip_script and self.in_article:
            text = data.strip()
            if text:
                self.text_buffer.append(text)

    def get_text(self):
        """Return extracted text with reasonable spacing."""
        return "\n".join(self.text_buffer)


def fetch_url(url: str) -> bytes:
    """Fetch content from URL with timeout and error handling."""
    try:
        time.sleep(RATE_LIMIT_SECONDS)
        request = Request(url, headers={"User-Agent": "arxiv-fetcher/1.0"})
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return response.read()
    except HTTPError as e:
        if e.code == 404:
            return None  # Not found
        elif e.code == 429:
            print(f"Rate limited. Waiting 5s...", file=sys.stderr)
            time.sleep(5)
            return fetch_url(url)  # Retry once
        else:
            raise
    except URLError as e:
        print(f"Network error: {e.reason}", file=sys.stderr)
        raise
    except Exception as e:
        print(f"Error fetching {url}: {e}", file=sys.stderr)
        raise


def read_html(arxiv_id: str) -> tuple:
    """
    Fetch and parse HTML version of paper.

    Returns:
        (text, raw_html) or (None, None) if unavailable
    """
    url = f"https://arxiv.org/html/{arxiv_id}"
    print(f"Trying HTML: {url}", file=sys.stderr)

    try:
        html_bytes = fetch_url(url)
        if html_bytes is None:
            print(f"HTML not available for {arxiv_id}", file=sys.stderr)
            return None, None

        html_text = html_bytes.decode("utf-8")

        # Parse HTML to extract article content
        parser = ArticleHTMLParser()
        parser.feed(html_text)
        text = parser.get_text()

        if not text:
            print(f"Warning: HTML found but no article content extracted", file=sys.stderr)
            return None, None

        return text, html_text

    except Exception as e:
        print(f"Error reading HTML: {e}", file=sys.stderr)
        return None, None


def read_latex(arxiv_id: str) -> tuple:
    """
    Fetch and parse LaTeX source (tar.gz).

    Returns:
        (text, tar_bytes) or (None, None) if unavailable
    """
    url = f"https://arxiv.org/e-print/{arxiv_id}"
    print(f"Trying LaTeX source: {url}", file=sys.stderr)

    try:
        tar_bytes = fetch_url(url)
        if tar_bytes is None:
            print(f"LaTeX not available for {arxiv_id}", file=sys.stderr)
            return None, None

        # Decompress tar.gz
        try:
            tar_io = io.BytesIO(tar_bytes)
            with tarfile.open(fileobj=tar_io, mode="r:*") as tar:
                # Find main .tex file (usually main.tex or {arxiv_id}.tex)
                tex_files = [m.name for m in tar.getmembers() if m.name.endswith(".tex")]

                if not tex_files:
                    print(f"Warning: No .tex files found in archive", file=sys.stderr)
                    return None, None

                # Prioritize main.tex, otherwise pick first .tex
                main_tex = next((f for f in tex_files if "main.tex" in f), tex_files[0])
                print(f"Extracting: {main_tex}", file=sys.stderr)

                # Read and decode main .tex file
                f = tar.extractfile(main_tex)
                tex_content = f.read().decode("utf-8", errors="ignore")

                # Simple text extraction: remove LaTeX commands, keep text
                text = extract_text_from_latex(tex_content)

                return text, tar_bytes

        except tarfile.TarError as e:
            print(f"Error decompressing tar.gz: {e}", file=sys.stderr)
            return None, None

    except Exception as e:
        print(f"Error reading LaTeX: {e}", file=sys.stderr)
        return None, None


def extract_text_from_latex(tex_content: str) -> str:
    """
    Simple LaTeX to text conversion.
    Removes commands, math mode, and formatting.
    """
    # Remove comments (% to end of line)
    lines = [line.split("%")[0] for line in tex_content.split("\n")]
    text = "\n".join(lines)

    # Remove common LaTeX commands (keep their arguments where sensible)
    # \command{arg} -> arg
    text = re.sub(r"\\textbf\{([^}]+)\}", r"\1", text)
    text = re.sub(r"\\textit\{([^}]+)\}", r"\1", text)
    text = re.sub(r"\\emph\{([^}]+)\}", r"\1", text)
    text = re.sub(r"\\cite\{[^}]+\}", "[CITATION]", text)
    text = re.sub(r"\\ref\{[^}]+\}", "[REF]", text)
    text = re.sub(r"\\label\{[^}]+\}", "", text)

    # Remove math mode (simplistic: $...$ and \[...\] and $$...$$)
    text = re.sub(r"\$\$.*?\$\$", "[MATH]", text, flags=re.DOTALL)
    text = re.sub(r"\$[^$]+\$", "[MATH]", text)
    text = re.sub(r"\\\[.*?\\\]", "[MATH]", text, flags=re.DOTALL)

    # Remove environment blocks (\begin{} ... \end{})
    text = re.sub(r"\\begin\{[^}]+\}.*?\\end\{[^}]+\}", "", text, flags=re.DOTALL)

    # Remove remaining backslash commands
    text = re.sub(r"\\[a-zA-Z]+(\{[^}]*\})?", "", text)
    text = re.sub(r"\\.", "", text)

    # Remove multiple newlines, normalize whitespace
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)

    # Clean up
    text = text.strip()

    return text


def read_pdf(arxiv_id: str) -> tuple:
    """
    Download PDF (least preferred format).

    Returns:
        (warning_text, pdf_bytes) or (None, None) if unavailable
    """
    url = f"https://arxiv.org/pdf/{arxiv_id}"
    print(f"Trying PDF: {url}", file=sys.stderr)

    try:
        pdf_bytes = fetch_url(url)
        if pdf_bytes is None:
            print(f"PDF not available for {arxiv_id}", file=sys.stderr)
            return None, None

        warning = (
            "[WARNING: Paper downloaded as PDF. PDF text extraction is imperfect. "
            "LaTeX or HTML source would be preferred.]\n\n"
            f"[PDF: {len(pdf_bytes)} bytes downloaded from {url}]\n"
        )

        return warning, pdf_bytes

    except Exception as e:
        print(f"Error reading PDF: {e}", file=sys.stderr)
        return None, None


def main():
    parser = argparse.ArgumentParser(
        description="Download and read paper content from arXiv",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Read paper in auto format (HTML → LaTeX → PDF)
  python arxiv_read.py --arxiv-id 2301.12345

  # Save extracted text to file
  python arxiv_read.py --arxiv-id 2301.12345 --output-text paper.txt

  # Force LaTeX format and save tar.gz
  python arxiv_read.py --arxiv-id 2301.12345 --format latex --output-dir ./papers

  # Just download PDF
  python arxiv_read.py --arxiv-id 2301.12345 --format pdf --output-dir ./papers
        """
    )

    parser.add_argument("--arxiv-id", required=True, help="arXiv ID (e.g., 2301.12345)")
    parser.add_argument(
        "--format",
        choices=["auto", "html", "latex", "pdf"],
        default="auto",
        help="Preferred format (default: auto tries HTML → LaTeX → PDF)"
    )
    parser.add_argument("--output-dir", help="Directory to save raw paper file")
    parser.add_argument("--output-text", help="File to save extracted text")

    args = parser.parse_args()

    arxiv_id = args.arxiv_id.strip().split("v")[0]  # Remove version suffix
    text = None
    raw_data = None
    ext = None

    # Try to fetch paper in preferred format
    if args.format == "auto":
        # Try HTML first
        text, html = read_html(arxiv_id)
        if text:
            raw_data = html.encode("utf-8") if html else None
            ext = "html"
        else:
            # Try LaTeX
            text, tar_bytes = read_latex(arxiv_id)
            if text:
                raw_data = tar_bytes
                ext = "tar.gz"
            else:
                # Fall back to PDF
                warning, pdf_bytes = read_pdf(arxiv_id)
                if warning:
                    text = warning
                    raw_data = pdf_bytes
                    ext = "pdf"

    elif args.format == "html":
        text, html = read_html(arxiv_id)
        raw_data = html.encode("utf-8") if html else None
        ext = "html"

    elif args.format == "latex":
        text, tar_bytes = read_latex(arxiv_id)
        raw_data = tar_bytes
        ext = "tar.gz"

    elif args.format == "pdf":
        warning, pdf_bytes = read_pdf(arxiv_id)
        if warning:
            text = warning
            raw_data = pdf_bytes
            ext = "pdf"

    # If nothing was fetched, error
    if not text:
        print(f"Error: Could not fetch paper {arxiv_id} in format {args.format}", file=sys.stderr)
        sys.exit(1)

    # Print text to stdout
    print(text)

    # Save raw file if requested
    if args.output_dir and raw_data:
        os.makedirs(args.output_dir, exist_ok=True)
        output_file = os.path.join(args.output_dir, f"{arxiv_id}.{ext}")
        try:
            if isinstance(raw_data, bytes):
                with open(output_file, "wb") as f:
                    f.write(raw_data)
            else:
                with open(output_file, "w") as f:
                    f.write(raw_data)
            print(f"Saved to {output_file}", file=sys.stderr)
        except IOError as e:
            print(f"Error saving to {output_file}: {e}", file=sys.stderr)

    # Save extracted text if requested
    if args.output_text:
        try:
            with open(args.output_text, "w") as f:
                f.write(text)
            print(f"Text saved to {args.output_text}", file=sys.stderr)
        except IOError as e:
            print(f"Error saving to {args.output_text}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
