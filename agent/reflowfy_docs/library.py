"""Reading the agent bundle the docs build wrote: pages by name, and search.

Pure Python with no web framework, so the server and its tests share it. Everything comes
from ``<site>/agent/``: ``versions.json`` and, per version, ``manifest.json``,
``pages/<id>.md`` and ``search.json`` (see ``bundle.py``).
"""

import difflib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any, Dict, List, Optional

TOKEN = re.compile(r"[a-z0-9_]+")
#: How much a query word found in these fields counts, against the section's text.
WEIGHTS = {"id": 3.0, "title": 3.0, "heading": 2.5, "text": 1.0}
STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how i if in is it its me my of on or "
    "should so that the this to use what when where which why with you your".split()
)
EXCERPT_CHARS = 400


class UnknownPage(LookupError):
    """No page answers to that name (the message lists the closest ones)."""


class UnknownVersion(LookupError):
    """No bundle of that version is served."""


def stem(word: str) -> str:
    """A light English stem, enough for "retries"/"retrying"/"retry" to meet."""
    if len(word) <= 4 or "_" in word:
        return word
    for suffix, replacement in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if word.endswith(suffix) and not word.endswith("ss"):
            base = word[: -len(suffix)] + replacement
            return base if len(base) >= 3 else word
    return word


def tokens(text: str) -> List[str]:
    return [stem(w) for w in TOKEN.findall(text.lower()) if w not in STOPWORDS]


@dataclass(frozen=True)
class Page:
    id: str
    title: str
    section: str
    url: str
    description: str

    def summary(self) -> Dict[str, str]:
        return {
            "id": self.id,
            "title": self.title,
            "section": self.section,
            "url": self.url,
            "description": self.description,
        }


class Bundle:
    """One version's pages."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        manifest: Dict[str, Any] = json.loads((folder / "manifest.json").read_text("utf-8"))
        self.version: str = manifest["version"]
        self.commit: str = manifest.get("commit", "unknown")
        self.aliases: Dict[str, str] = manifest.get("aliases", {})
        self.pages: List[Page] = [
            Page(p["id"], p["title"], p["section"], p["url"], p.get("description", ""))
            for p in manifest["pages"]
        ]
        self._by_id = {p.id: p for p in self.pages}

    def resolve(self, name: str) -> Page:
        """A page by id (``operations/retries``), unique last part (``retries``) or alias."""
        name = name.strip().strip("/").removesuffix(".md")
        doc_id = self.aliases.get(name, name)
        if doc_id in self._by_id:
            return self._by_id[doc_id]
        tail = [p for p in self.pages if p.id.rsplit("/", 1)[-1] == name]
        if len(tail) == 1:
            return tail[0]
        if len(tail) > 1:
            raise UnknownPage(
                f"'{name}' is ambiguous: {', '.join(p.id for p in tail)}. Use the full id."
            )
        names = [p.id for p in self.pages] + list(self.aliases)
        names += [p.id.rsplit("/", 1)[-1] for p in self.pages]
        close = list(dict.fromkeys(difflib.get_close_matches(name, names, n=5, cutoff=0.6)))
        hint = f" Did you mean: {', '.join(close)}?" if close else ""
        raise UnknownPage(f"no page '{name}'.{hint} list_pages lists them all.")

    def text(self, page: Page) -> str:
        return (self.folder / "pages" / f"{page.id}.md").read_text("utf-8")

    @cached_property
    def _index(self) -> "SearchIndex":
        return SearchIndex(json.loads((self.folder / "search.json").read_text("utf-8")))

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        return self._index.search(query, limit)


class SearchIndex:
    """BM25 over the pages' sections, with the page title and the heading weighed higher.

    About 400 sections: a plain in-memory scan answers in well under a millisecond, so no
    search service is needed.
    """

    K1 = 1.2
    B = 0.75

    def __init__(self, sections: List[Dict[str, str]]) -> None:
        self.sections = sections
        self.fields = [
            {field: Counter(tokens(s[field].replace("/", " ").replace("-", " "))) for field in WEIGHTS}
            for s in sections
        ]
        self.lengths = [sum(f["text"].values()) for f in self.fields]
        self.average = (sum(self.lengths) / len(self.lengths)) if self.lengths else 1.0
        document_frequency: Counter[str] = Counter()
        for f in self.fields:
            document_frequency.update(set().union(*f.values()))
        n = len(sections)
        self.idf = {
            term: math.log(1 + (n - df + 0.5) / (df + 0.5))
            for term, df in document_frequency.items()
        }

    def _score(self, i: int, terms: List[str]) -> float:
        score = 0.0
        norm = 1 - self.B + self.B * self.lengths[i] / (self.average or 1.0)
        for term in terms:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for field, weight in WEIGHTS.items():
                tf = self.fields[i][field][term]
                if tf:
                    # Length normalisation is for the body only: a title is short by nature.
                    k = self.K1 * (norm if field == "text" else 1.0)
                    score += weight * idf * tf * (self.K1 + 1) / (tf + k)
        return score

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        terms = list(dict.fromkeys(tokens(query)))
        if not terms:
            return []
        typed = [w for w in TOKEN.findall(query.lower()) if w not in STOPWORDS]
        phrase = query.strip().lower()
        scored = []
        for i, section in enumerate(self.sections):
            score = self._score(i, terms)
            if score <= 0:
                continue
            if len(terms) > 1 and phrase in section["text"].lower():
                score *= 1.5
            scored.append((score, i))
        scored.sort(key=lambda pair: (-pair[0], pair[1]))
        results = []
        for score, i in scored[: max(1, min(limit, 20))]:
            s = self.sections[i]
            results.append(
                {
                    "id": s["id"],
                    "title": s["title"],
                    "heading": s["heading"],
                    "url": s["url"],
                    "excerpt": excerpt(s["text"], typed + terms),
                    "score": round(score, 3),
                }
            )
        return results


def excerpt(text: str, terms: List[str]) -> str:
    """About ``EXCERPT_CHARS`` of ``text`` around the first query word found."""
    lowered = text.lower()
    hits = [lowered.find(t) for t in terms if lowered.find(t) >= 0]
    start = max(0, min(hits) - EXCERPT_CHARS // 4) if hits else 0
    if start:
        space = text.find(" ", start)
        start = space + 1 if 0 <= space < start + 40 else start
    piece = text[start : start + EXCERPT_CHARS].strip()
    return ("…" if start else "") + piece + ("…" if start + EXCERPT_CHARS < len(text) else "")


class Library:
    """Every version the site serves."""

    def __init__(self, site_root: Path) -> None:
        agent = site_root / "agent"
        listing: Dict[str, Any] = json.loads((agent / "versions.json").read_text("utf-8"))
        self.latest: str = listing["latest"]
        self.versions: List[str] = listing["versions"]
        self.bundles = {v: Bundle(agent / v) for v in self.versions}

    def bundle(self, version: Optional[str] = None) -> Bundle:
        wanted = (version or "latest").strip() or "latest"
        if wanted in self.bundles:
            return self.bundles[wanted]
        raise UnknownVersion(
            f"version '{wanted}' is not served here; available: {', '.join(self.versions)}"
        )
