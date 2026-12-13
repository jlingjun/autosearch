#!/usr/bin/env python3
"""Resolve a paper's PDF and extract its text into a notes/source file.

Ported from InternAgent's `download_pdf_by_doi` and `extract_text_from_pdf`
(`internagent/mas/tools/utils.py:489-695`), minus the paywall-bypass tier:
PDFs are resolved through Unpaywall and publisher pages only.

Usage:
    python fetch_paper.py --id src-arxiv-2301.12345 \
        --url https://arxiv.org/abs/2301.12345 --title "..." --year 2023 \
        --out-dir research-notes/sources --abstract "..."

Resolution order:
    1. the given URL, when it is already a PDF
    2. the arXiv /pdf/ twin of an arXiv /abs/ URL
    3. Unpaywall's best_oa_location, then each oa_location
    4. the publisher page's citation_pdf_url meta tag, then its .pdf links

PDF text extraction needs pypdf or pdfplumber. Without one, the file is still
written and marked `read: abstract only`.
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

# Windows consoles default to GBK/cp936; keep stdout/stderr UTF-8 so printing
# JSON with non-GBK characters cannot crash with UnicodeEncodeError.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

USER_AGENT = "research-question-finder/1.0 (mailto:{email})"
PDF_MAGIC = b"%PDF"


def _headers(email):
    return {"User-Agent": USER_AGENT.format(email=email or "user@example.com")}


def _download(url, email, timeout=30, retries=2):
    """Download a URL to bytes. Returns bytes or None.

    A timeout is retried once over https, because several hosts still serve
    plain http but refuse to answer on it.
    """
    attempts = [url]
    if url.startswith("http://"):
        attempts.append("https://" + url[len("http://"):])
    for attempt, target in enumerate(attempts):
        for retry in range(retries + 1):
            try:
                req = urllib.request.Request(target, headers=_headers(email))
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return resp.read()
            except urllib.error.HTTPError as exc:
                if exc.code in (403, 404, 410):
                    break
                time.sleep(2)
            except Exception:  # noqa: BLE001 - try again
                time.sleep(2)
    return None


def _fetch_text(url, email, timeout=30):
    """Fetch a page as text. Returns str or None."""
    try:
        req = urllib.request.Request(url, headers=_headers(email))
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return None


def _https(url):
    """arXiv serves PDFs over https; plain http times out there."""
    if url.startswith("http://") and ("arxiv.org" in url):
        return "https://" + url[len("http://"):]
    return url


def _candidate_urls(url, doi, email):
    """Ordered list of URLs to try first, before Unpaywall and the publisher."""
    candidates = []
    if url:
        if "/abs/" in url and "arxiv.org" in url:
            candidates.append(_https(url.replace("/abs/", "/pdf/")))
        else:
            candidates.append(url)
            if url.startswith("http://"):
                candidates.append("https://" + url[len("http://"):])
    return [c for c in candidates if c]


def _unpaywall_urls(doi, email):
    """PDF URLs from Unpaywall, best first."""
    if not doi:
        return []
    url = "https://api.unpaywall.org/v2/{}?email={}".format(
        urllib.parse.quote(doi, safe=""), urllib.parse.quote(email or "user@example.com")
    )
    body = _fetch_text(url, email)
    if not body:
        return []
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return []
    urls = []
    best = data.get("best_oa_location") or {}
    if best.get("url_for_pdf"):
        urls.append(best["url_for_pdf"])
    for loc in data.get("oa_locations") or []:
        if loc.get("url_for_pdf"):
            urls.append(loc["url_for_pdf"])
    return urls


def _publisher_urls(doi, email):
    """PDF URLs scraped from the publisher page behind a DOI."""
    if not doi:
        return []
    body = _fetch_text(f"https://doi.org/{doi}", email)
    if not body:
        return []
    urls = []
    meta = re.search(
        r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)["\']', body
    )
    if meta:
        urls.append(meta.group(1))
    for href in re.findall(r'href=["\']([^"\']+)["\']', body):
        if href.endswith(".pdf") or "/pdf/" in href.lower():
            if href.startswith("/"):
                urls.append(urllib.parse.urljoin("https://doi.org/", href))
            elif href.startswith("http"):
                urls.append(href)

    def priority(u):
        ul = u.lower()
        if "arxiv.org/pdf" in ul:
            return 0
        if ul.endswith(".pdf") and "/ielx" in ul:
            return 1
        if ul.endswith(".pdf"):
            return 2
        if "/pdf/" in ul:
            return 3
        return 4

    return sorted(dict.fromkeys(urls), key=priority)


def extract_text(pdf_path):
    """Extract text from a PDF. Returns (text, backend) or (None, None)."""
    try:
        import pypdf  # type: ignore

        with open(pdf_path, "rb") as fh:
            reader = pypdf.PdfReader(fh)
            return "\n".join((page.extract_text() or "") for page in reader.pages), "pypdf"
    except Exception:  # noqa: BLE001
        pass
    try:
        import pdfplumber  # type: ignore

        chunks = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                chunks.append(page.extract_text() or "")
        return "\n".join(chunks), "pdfplumber"
    except Exception:  # noqa: BLE001
        pass
    try:
        from PyPDF2 import PdfReader  # type: ignore

        reader = PdfReader(pdf_path)
        return "\n".join((page.extract_text() or "") for page in reader.pages), "PyPDF2"
    except Exception:  # noqa: BLE001
        pass
    return None, None


def main():
    ap = argparse.ArgumentParser(description="Resolve a paper PDF and write a notes/source markdown file.")
    ap.add_argument("--id", required=True, help="source id, e.g. src-arxiv-2301.12345")
    ap.add_argument("--out-dir", required=True, help="directory for the source files")
    ap.add_argument("--url", default="", help="landing page or direct PDF URL")
    ap.add_argument("--doi", default="", help="DOI, used for Unpaywall and the publisher page")
    ap.add_argument("--title", default="")
    ap.add_argument("--authors", default="")
    ap.add_argument("--year", default="")
    ap.add_argument("--abstract", default="")
    ap.add_argument("--citations", default="")
    ap.add_argument("--score", default="")
    ap.add_argument("--email", default=os.getenv("UNPAYWALL_EMAIL", ""), help="contact email for polite API use")
    ap.add_argument("--max-chars", type=int, default=300000, help="truncate the extracted text")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    out_path = os.path.join(args.out_dir, f"{args.id}.md")

    candidates = _candidate_urls(args.url, args.doi, args.email)
    candidates += _unpaywall_urls(args.doi, args.email)
    candidates += _publisher_urls(args.doi, args.email)
    candidates = list(dict.fromkeys(candidates))

    pdf_bytes = None
    used_url = ""
    for cand in candidates:
        data = _download(cand, args.email)
        if data and data.startswith(PDF_MAGIC):
            pdf_bytes = data
            used_url = cand
            break
        if data and b"<html" in data[:2000].lower() and not used_url:
            # A landing page: try its citation_pdf_url meta tag.
            page = data.decode("utf-8", errors="replace")
            meta = re.search(
                r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)["\']', page
            )
            if meta:
                inner = _download(meta.group(1), args.email)
                if inner and inner.startswith(PDF_MAGIC):
                    pdf_bytes = inner
                    used_url = meta.group(1)
                    break

    text = ""
    backend = None
    pdf_path = ""
    if pdf_bytes:
        pdf_path = os.path.join(args.out_dir, f"{args.id}.pdf")
        with open(pdf_path, "wb") as fh:
            fh.write(pdf_bytes)
        text, backend = extract_text(pdf_path)

    read_state = "full-text" if text else ("abstract only" if args.abstract else "unavailable")
    truncated = text[: args.max_chars] if text else ""

    lines = [
        "---",
        f'id: {args.id}',
        f'title: "{args.title.replace(chr(34), chr(39))}"',
        f'authors: "{args.authors.replace(chr(34), chr(39))}"',
        f"year: {args.year}" if args.year else "year:",
        f'doi: "{args.doi}"' if args.doi else 'doi: ""',
        f'url: "{args.url}"' if args.url else 'url: ""',
        f"citations: {args.citations}" if args.citations else "citations:",
        f"score: {args.score}" if args.score else "score:",
        f"read: {read_state}",
        "---",
        "",
        "## Background",
        "",
        "## Contributions",
        "",
        "## Methods",
        "",
        "## Challenges",
        "",
    ]
    if args.abstract:
        lines += ["## Abstract", "", args.abstract, ""]
    if truncated:
        lines += ["## Extracted text", "", truncated, ""]
    if not text:
        lines += [
            "## Extracted text",
            "",
            "_No PDF text available. Install pypdf or pdfplumber, or provide the abstract._",
            "",
        ]

    with open(out_path, "w", encoding="utf-8", errors="replace") as fh:
        fh.write("\n".join(lines))

    print(
        json.dumps(
            {
                "status": "ok" if text else ("abstract_only" if args.abstract else "failed"),
                "path": out_path,
                "pdf": pdf_path,
                "pdf_url": used_url,
                "text_chars": len(text or ""),
                "backend": backend,
                "read": read_state,
            },
            ensure_ascii=False,
        )
    )
    return 0 if (text or args.abstract) else 1


if __name__ == "__main__":
    sys.exit(main())
