#!/usr/bin/env python3
"""
arxiv_fetch.py — Search arXiv and fetch paper metadata

Usage:
    python arxiv_fetch.py --query "all:machine learning" --max 20 --output results.json
    python arxiv_fetch.py --query "au:Yann LeCun" --sort lastUpdatedDate --max 10

API Docs: https://info.arxiv.org/help/api/basics.html
Rate limit: 1 request per 3 seconds
"""

import argparse
import json
import sys
import time
import xml.etree.ElementTree as ET
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

# arXiv API base URL
ARXIV_API_BASE = "http://export.arxiv.org/api/query"
RATE_LIMIT_SECONDS = 3.1  # Slightly more than 3s to be safe
TIMEOUT_SECONDS = 10

# Atom namespace used by arXiv API
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def parse_arxiv_id(link_str: str) -> str:
    """Extract arxiv ID from link URL.

    Examples:
        http://arxiv.org/abs/2301.12345v1 -> 2301.12345
        http://arxiv.org/abs/1234.56789v2 -> 1234.56789
    """
    if "/abs/" in link_str:
        # Extract ID and strip version suffix if present
        parts = link_str.split("/abs/")[-1]
        return parts.split("v")[0] if "v" in parts else parts
    return link_str.strip()


def build_query_url(query: str, start: int, max_results: int, sort_by: str) -> str:
    """Build arXiv API query URL."""
    # URL-encode the search query
    from urllib.parse import quote

    params = [
        f"search_query={quote(query)}",
        f"start={start}",
        f"max_results={max_results}",
        f"sortBy={sort_by}",
        "sortOrder=descending"
    ]

    return ARXIV_API_BASE + "?" + "&".join(params)


def fetch_papers(query: str, max_results: int = 10, sort_by: str = "relevance") -> list:
    """
    Fetch papers from arXiv API.

    Args:
        query: Search query string (supports all:, ti:, au:, abs:, cat: prefixes)
        max_results: Maximum number of results (default 10)
        sort_by: Sort order (relevance, lastUpdatedDate, submittedDate)

    Returns:
        List of paper dictionaries with metadata
    """
    # Validate sort_by
    valid_sorts = ["relevance", "lastUpdatedDate", "submittedDate"]
    if sort_by not in valid_sorts:
        print(f"Error: sort_by must be one of {valid_sorts}, got '{sort_by}'", file=sys.stderr)
        sys.exit(1)

    # Clamp max_results to arXiv limits
    max_results = min(max(1, max_results), 2000)

    url = build_query_url(query, start=0, max_results=max_results, sort_by=sort_by)

    print(f"Searching arXiv: {query[:60]}...", file=sys.stderr)
    print(f"Fetching up to {max_results} results, sorted by {sort_by}...", file=sys.stderr)

    try:
        # Respect rate limiting
        time.sleep(RATE_LIMIT_SECONDS)

        # Fetch the Atom feed
        request = Request(url, headers={"User-Agent": "arxiv-fetcher/1.0"})
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            xml_data = response.read().decode("utf-8")

    except HTTPError as e:
        if e.code == 429:
            print(f"Rate limited. Waiting 5s and retrying...", file=sys.stderr)
            time.sleep(5)
            return fetch_papers(query, max_results, sort_by)  # Retry once
        else:
            print(f"HTTP Error {e.code}: {e.reason}", file=sys.stderr)
            sys.exit(1)
    except URLError as e:
        print(f"Network error: {e.reason}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error fetching from arXiv: {e}", file=sys.stderr)
        sys.exit(1)

    # Parse Atom XML
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as e:
        print(f"Error parsing XML response: {e}", file=sys.stderr)
        sys.exit(1)

    papers = []

    # Extract entries from Atom feed
    entries = root.findall("atom:entry", ATOM_NS)
    print(f"Found {len(entries)} papers.", file=sys.stderr)

    for entry in entries:
        try:
            # Extract basic fields
            title_elem = entry.find("atom:title", ATOM_NS)
            title = title_elem.text.strip() if title_elem is not None else "Untitled"

            # Authors
            author_elems = entry.findall("atom:author", ATOM_NS)
            authors = [
                author.find("atom:name", ATOM_NS).text
                for author in author_elems
                if author.find("atom:name", ATOM_NS) is not None
            ]

            # Abstract
            abstract_elem = entry.find("atom:summary", ATOM_NS)
            abstract = abstract_elem.text.strip() if abstract_elem is not None else ""

            # Dates
            published_elem = entry.find("atom:published", ATOM_NS)
            published = published_elem.text if published_elem is not None else ""

            updated_elem = entry.find("atom:updated", ATOM_NS)
            updated = updated_elem.text if updated_elem is not None else ""

            # Categories
            category_elems = entry.findall("atom:category", ATOM_NS)
            categories = [cat.get("term") for cat in category_elems if cat.get("term")]

            # Links (find PDF and HTML)
            link_elems = entry.findall("atom:link", ATOM_NS)
            arxiv_id = None
            pdf_link = None
            html_link = None

            for link in link_elems:
                href = link.get("href", "")
                rel = link.get("rel", "")

                if rel == "alternate":
                    # This is the arXiv abstract page link
                    arxiv_id = parse_arxiv_id(href)
                elif href.endswith(".pdf"):
                    pdf_link = href

            # Construct HTML link from arxiv_id if found
            if arxiv_id:
                pdf_link = pdf_link or f"https://arxiv.org/pdf/{arxiv_id}"
                html_link = f"https://arxiv.org/html/{arxiv_id}"

            paper = {
                "arxiv_id": arxiv_id,
                "title": title,
                "authors": authors,
                "abstract": abstract,
                "published": published,
                "updated": updated,
                "categories": categories,
                "pdf_link": pdf_link,
                "html_link": html_link,
            }

            papers.append(paper)

        except Exception as e:
            print(f"Warning: Error parsing paper entry: {e}", file=sys.stderr)
            continue

    return papers


def main():
    parser = argparse.ArgumentParser(
        description="Search arXiv and fetch paper metadata",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search by keyword (all fields)
  python arxiv_fetch.py --query "all:machine learning" --max 20

  # Search by author and title
  python arxiv_fetch.py --query "au:Yann LeCun AND ti:neural" --max 10

  # Search category and sort by date
  python arxiv_fetch.py --query "cat:cs.AI" --sort lastUpdatedDate --max 50

  # Output to JSON file
  python arxiv_fetch.py --query "transformers" --max 30 --output results.json
        """
    )

    parser.add_argument(
        "--query",
        required=True,
        help="Search query (supports all:, ti:, au:, abs:, cat: prefixes)"
    )
    parser.add_argument(
        "--max",
        type=int,
        default=10,
        help="Maximum number of results (default 10, max 2000)"
    )
    parser.add_argument(
        "--sort",
        choices=["relevance", "lastUpdatedDate", "submittedDate"],
        default="relevance",
        help="Sort order (default: relevance)"
    )
    parser.add_argument(
        "--category",
        help="Optional category filter (e.g., cs.AI, cs.LG, math.OC)"
    )
    parser.add_argument(
        "--output",
        help="Output JSON file path (default: print to stdout)"
    )

    args = parser.parse_args()

    # Build final query with category filter if provided
    query = args.query
    if args.category:
        query = f"({query}) AND cat:{args.category}"

    # Fetch papers
    papers = fetch_papers(query, max_results=args.max, sort_by=args.sort)

    # Output as JSON
    output_data = {
        "query": args.query,
        "category_filter": args.category,
        "sort_by": args.sort,
        "count": len(papers),
        "papers": papers
    }

    output_json = json.dumps(output_data, indent=2)

    if args.output:
        try:
            with open(args.output, "w") as f:
                f.write(output_json)
            print(f"Results saved to {args.output}", file=sys.stderr)
        except IOError as e:
            print(f"Error writing to {args.output}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output_json)


if __name__ == "__main__":
    main()
