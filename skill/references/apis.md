# API endpoints

For agents without a shell, fetch these URLs directly with `web_fetch`. All four return machine-readable output.

## arXiv

```
http://export.arxiv.org/api/query?search_query={QUERY}&start=0&max_results={N}&sortBy=relevance&sortOrder=descending
```

`{QUERY}` is prefixed with the field to search: `all:`, `ti:` (title), `au:` (author), `abs:` (abstract), `cat:` (category). Multi-word queries work best as `all:"exact phrase"`; fall back to `all:term1 AND all:term2` when the phrase returns nothing.

The response is Atom XML. Each `<entry>` carries `<title>`, `<summary>`, `<published>`, `<author><name>`, `<id>`, and `<arxiv:doi>`. The PDF is the `<id>` URL with `/abs/` replaced by `/pdf/`.

## Semantic Scholar

```
https://api.semanticscholar.org/graph/v1/paper/search?query={QUERY}&limit={N}&fields=title,abstract,authors,year,venue,url,citationCount,externalIds,openAccessPdf
```

The response is JSON: `{"data": [{"title", "abstract", "authors": [{"name"}], "year", "venue", "url", "citationCount", "externalIds": {"DOI", "ArXiv"}, "openAccessPdf": {"url"}}]}`.

Add the header `x-api-key: {S2_API_KEY}` when an API key is configured. The free tier rate-limits aggressively — wait one second between calls, and after a 429 wait five seconds and move on with fewer papers rather than retrying immediately.

## Crossref

```
https://api.crossref.org/works?query={QUERY}&rows={N}&select=DOI,title,author,abstract,published,container-title,URL
```

The response is JSON: `{"message": {"items": [{"DOI", "title": ["..."], "author": [{"given", "family"}], "abstract", "published": {"date-parts": [[Y, M, D]]}, "container-title": ["..."], "URL"}]}}`.

Add the header `mailto: {EMAIL}`. Crossref's `query` parameter is a loose keyword match, so it returns the widest net of the three.

## Unpaywall

```
https://api.unpaywall.org/v2/{DOI}?email={EMAIL}
```

The response is JSON: `{"is_oa": true, "best_oa_location": {"url_for_pdf": "..."}, "oa_locations": [{"url_for_pdf": "..."}]}`.

Use `best_oa_location.url_for_pdf` first, then each `oa_locations[].url_for_pdf` in turn. When `is_oa` is false, the paper is behind a paywall.

## Publisher pages

When Unpaywall finds nothing, resolve the DOI first (`https://doi.org/{DOI}` follows to the publisher), then read the page HTML and look for:

```html
<meta name="citation_pdf_url" content="https://...pdf">
```

and for `<a>` links whose href ends in `.pdf` or contains `/pdf/`. Prefer `arxiv.org/pdf` links over publisher links.

## Source preference

arXiv for computer science and physics, Crossref for the DOI record and anything with a journal, Semantic Scholar for citation counts and open-access PDF links. Query all three with the same terms and merge by DOI, then by lowercased title.
