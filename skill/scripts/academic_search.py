#!/usr/bin/env python3
"""Multi-source academic search: arXiv + Semantic Scholar + Crossref.

Ported from InternAgent's `internagent/mas/tools/literature_search.py` and
`internagent/mas/tools/search_tools/academic.py`. Standard library only.

Usage:
    python academic_search.py --query "long context retrieval" --max-results 20
    python academic_search.py --query "retrieval augmented generation" \
        --sources arxiv,semantic_scholar,crossref --year-from 2022 --out hits.json

Output is JSON:
    {"success": bool,
     "query": str,
     "total_results": int,
     "papers": [{"title", "authors", "abstract", "year", "source", "url",
                 "doi", "journal", "citations", "pdf_url"}],
     "sources_searched": [...],
     "errors": {"<source>": "<reason>"}}
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

# Windows consoles default to GBK/cp936; abstracts contain non-GBK characters.
# Without this, json.dumps(..., ensure_ascii=False) crashes print() with
# UnicodeEncodeError even though the network fetch succeeded.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

USER_AGENT = "research-question-finder/1.0 (mailto:{email})"
ARXIV_URLS = ("https://export.arxiv.org/api/query", "http://export.arxiv.org/api/query")
S2_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
CROSSREF_URL = "https://api.crossref.org/works"
S2_FIELDS = "title,abstract,authors,year,venue,url,citationCount,externalIds,openAccessPdf"


def _headers(email, extra=None):
    h = {"User-Agent": USER_AGENT.format(email=email or "user@example.com")}
    if extra:
        h.update(extra)
    return h


def _get(url, params, headers, timeout=30, retries=3):
    """GET a URL and return the decoded body, or None.

    A 429 is retried with exponential backoff: the shared egress address of a
    machine or a CI runner is frequently already throttled by these services.
    """
    full = url + "?" + urllib.parse.urlencode(params)
    delay = 3.0
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(full, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise
    return None


def _arxiv_query(query, field):
    """Build one arXiv search_query string.

    arXiv treats a bare multi-word `all:` string unpredictably, so a phrase
    query is tried first and the caller falls back to AND-of-terms.
    """
    tokens = [t for t in re.split(r"\s+", query.strip()) if t]
    if not tokens:
        return field + ":" + query
    if len(tokens) == 1:
        return f"{field}:{tokens[0]}"
    return f'{field}:"{" ".join(tokens)}"'


def _arxiv_phrase(query, field):
    tokens = [t for t in re.split(r"\s+", query.strip()) if t]
    if len(tokens) <= 1:
        return _arxiv_query(query, field)
    return " AND ".join(f"{field}:{t}" for t in tokens)


def search_arxiv(query, max_results, email, field="all"):
    """Search arXiv. Returns (papers, error)."""
    ns = "{http://www.w3.org/2005/Atom}"
    arxiv_ns = "{http://arxiv.org/schemas/atom}"

    def run(search_query, base):
        body = _get(
            base,
            {
                "search_query": search_query,
                "start": 0,
                "max_results": max_results,
                "sortBy": "relevance",
                "sortOrder": "descending",
            },
            _headers(email),
        )
        root = ET.fromstring(body)
        out = []
        for entry in root.findall(f"{ns}entry"):
            title = (entry.findtext(f"{ns}title") or "").strip()
            summary = (entry.findtext(f"{ns}summary") or "").strip()
            entry_id = (entry.findtext(f"{ns}id") or "").strip()
            published = (entry.findtext(f"{ns}published") or "").strip()
            year = int(published[:4]) if published[:4].isdigit() else None
            authors = [
                (a.findtext(f"{ns}name") or "").strip()
                for a in entry.findall(f"{ns}author")
            ]
            authors = [a for a in authors if a]
            doi_el = entry.find(f"{arxiv_ns}doi")
            doi = (doi_el.text or "").strip() if doi_el is not None else ""
            pdf_url = entry_id.replace("/abs/", "/pdf/") if "/abs/" in entry_id else ""
            out.append(
                {
                    "title": re.sub(r"\s+", " ", title),
                    "authors": authors,
                    "abstract": re.sub(r"\s+", " ", summary),
                    "year": year,
                    "doi": doi,
                    "journal": "arXiv",
                    "url": entry_id,
                    "citations": None,
                    "pdf_url": pdf_url,
                    "source": "arxiv",
                }
            )
        return out

    last_error = ""
    try:
        papers = []
        for base in ARXIV_URLS:
            try:
                papers = run(_arxiv_query(query, field), base)
            except urllib.error.HTTPError as exc:
                last_error = f"HTTP {exc.code}"
                papers = []
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                papers = []
            if papers:
                break
        if not papers:
            for base in ARXIV_URLS:
                try:
                    papers = run(_arxiv_phrase(query, field), base)
                except urllib.error.HTTPError as exc:
                    last_error = f"HTTP {exc.code}"
                    papers = []
                except Exception as exc:  # noqa: BLE001
                    last_error = str(exc)
                    papers = []
                if papers:
                    break
        return papers, (last_error or None)
    except Exception as exc:  # noqa: BLE001
        return [], str(exc)


def search_semantic_scholar(query, max_results, email):
    """Search Semantic Scholar. Returns (papers, error)."""
    api_key = os.getenv("S2_API_KEY")
    headers = _headers(email, {"x-api-key": api_key} if api_key else None)
    try:
        # The free tier rate-limits hard; one second between calls is the
        # difference between a clean run and a wall of 429s.
        time.sleep(1)
        body = _get(
            S2_URL,
            {
                "query": query,
                "limit": min(max_results, 100),
                "fields": S2_FIELDS,
            },
            headers,
        )
        data = json.loads(body)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            time.sleep(5)
            return [], "rate limited (429)"
        return [], f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return [], str(exc)

    papers = []
    for item in data.get("data", []):
        ids = item.get("externalIds") or {}
        oa = item.get("openAccessPdf") or {}
        papers.append(
            {
                "title": (item.get("title") or "").strip(),
                "authors": [(a.get("name") or "").strip() for a in item.get("authors", [])],
                "abstract": (item.get("abstract") or "").strip(),
                "year": item.get("year"),
                "doi": ids.get("DOI", ""),
                "journal": item.get("venue") or "",
                "url": item.get("url") or "",
                "citations": item.get("citationCount"),
                "pdf_url": oa.get("url", "") if oa else "",
                "source": "semantic_scholar",
            }
        )
    return papers, None


def search_crossref(query, max_results, email):
    """Search Crossref. Returns (papers, error)."""
    headers = _headers(email, {"mailto": email} if email else None)
    params = {
        "query": query,
        "rows": max_results,
        "select": "DOI,title,author,abstract,published,container-title,URL",
    }
    if email:
        # Crossref's polite pool asks for a contact address in the query too.
        params["mailto"] = email
    try:
        body = _get(CROSSREF_URL, params, headers)
        data = json.loads(body)
    except urllib.error.HTTPError as exc:
        return [], f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return [], str(exc)

    papers = []
    for item in data.get("message", {}).get("items", []):
        titles = item.get("title") or []
        authors = []
        for a in item.get("author", []):
            given, family = a.get("given", ""), a.get("family", "")
            authors.append(f"{given} {family}".strip() if given else family)
        containers = item.get("container-title") or []
        parts = (item.get("published") or {}).get("date-parts") or [[]]
        year = parts[0][0] if parts and parts[0] and isinstance(parts[0][0], int) else None
        doi = item.get("DOI", "")
        papers.append(
            {
                "title": (titles[0] if titles else "").strip(),
                "authors": [a for a in authors if a],
                "abstract": (item.get("abstract") or "").strip(),
                "year": year,
                "doi": doi,
                "journal": (containers[0] if containers else ""),
                "url": item.get("URL") or (f"https://doi.org/{doi}" if doi else ""),
                "citations": None,
                "pdf_url": "",
                "source": "crossref",
            }
        )
    return papers, None


def dedupe(papers):
    """Merge by DOI, then by lowercased title."""
    seen_doi = set()
    seen_title = set()
    merged = []
    for p in papers:
        doi = (p.get("doi") or "").strip().lower()
        title = (p.get("title") or "").strip().lower()
        if doi and doi in seen_doi:
            continue
        if title and title in seen_title:
            continue
        if doi:
            seen_doi.add(doi)
        if title:
            seen_title.add(title)
        merged.append(p)
    return merged


def main():
    ap = argparse.ArgumentParser(description="Search arXiv, Semantic Scholar, and Crossref at once.")
    ap.add_argument("--query", required=True, help="search terms")
    ap.add_argument("--max-results", type=int, default=20, help="per-source cap (default 20)")
    ap.add_argument(
        "--sources",
        default="arxiv,semantic_scholar,crossref",
        help="comma-separated subset of arxiv,semantic_scholar,crossref",
    )
    ap.add_argument("--arxiv-field", default="all", help="arXiv field: all, ti, au, abs, cat")
    ap.add_argument("--year-from", type=int, default=None, help="drop papers published before this year")
    ap.add_argument("--email", default=os.getenv("UNPAYWALL_EMAIL", ""), help="contact email for polite API use")
    ap.add_argument("--out", default=None, help="also write the JSON to this file")
    args = ap.parse_args()

    sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    runners = {
        "arxiv": lambda: search_arxiv(args.query, args.max_results, args.email, args.arxiv_field),
        "semantic_scholar": lambda: search_semantic_scholar(args.query, args.max_results, args.email),
        "crossref": lambda: search_crossref(args.query, args.max_results, args.email),
    }
    unknown = [s for s in sources if s not in runners]
    if unknown:
        print(json.dumps({"success": False, "error": f"unknown sources: {unknown}"}))
        return 2

    results = {}
    errors = {}

    def staggered(index, name):
        # Stagger the starts: three simultaneous requests from one address
        # look like a burst to the rate limiters.
        time.sleep(index * 1.5)
        return runners[name]()

    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        futures = {pool.submit(staggered, i, s): s for i, s in enumerate(sources)}
        for future, name in futures.items():
            papers, err = future.result()
            results[name] = papers
            if err:
                errors[name] = err

    papers = []
    for name in sources:
        papers.extend(results.get(name, []))
    papers = dedupe(papers)

    if args.year_from:
        papers = [p for p in papers if not p.get("year") or p["year"] >= args.year_from]

    payload = {
        "success": bool(papers),
        "query": args.query,
        "total_results": len(papers),
        "papers": papers,
        "sources_searched": sources,
        "errors": errors,
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 0 if papers else 1


if __name__ == "__main__":
    sys.exit(main())
