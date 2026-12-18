import re
from dataclasses import dataclass

STOP_WORDS = {
    "i", "want", "to", "build", "create", "make", "an", "a", "the", "that", "which",
    "for", "with", "and", "or", "of", "in", "on", "is", "are", "me", "help", "find",
    "repositories", "repos", "repository", "project", "application", "app", "tool",
    "tools", "software", "based", "using", "provides", "provide", "extracts", "extract",
}

TECH_SYNONYMS: dict[str, list[str]] = {
    "android": ["android", "apk"],
    "apk": ["apk", "android", "decompiler"],
    "reverse-engineering": ["reverse engineering", "decompiler", "disassembler", "frida"],
    "reverse": ["reverse engineering", "decompiler"],
    "engineering": ["reverse engineering"],
    "python": ["python"],
    "typescript": ["typescript"],
    "javascript": ["javascript"],
    "react": ["react"],
    "fastapi": ["fastapi"],
    "rust": ["rust"],
    "go": ["golang", "go"],
    "security": ["security", "static analysis", "vulnerability"],
    "analysis": ["analysis", "analyzer", "inspector"],
    "analyses": ["analysis", "analyzer"],
    "instrumentation": ["frida", "instrumentation", "hooking"],
    "machine": ["machine learning", "ml"],
    "learning": ["machine learning", "deep learning"],
    "cli": ["cli", "command-line"],
    "web": ["web", "frontend", "backend"],
    "scraper": ["scraper", "crawler"],
    "database": ["database", "sql", "orm"],
}

KNOWN_LANGUAGES = {
    "python", "javascript", "typescript", "java", "kotlin", "go", "rust",
    "c", "c++", "cpp", "c#", "csharp", "ruby", "php", "swift", "dart",
}


@dataclass
class ExpandedQuery:
    query_text: str
    rationale: str
    is_adaptive: bool = False


class QueryExpander:
    """Deterministic, extensible query expansion service."""

    def extract_keywords(self, user_query: str) -> tuple[list[str], list[str]]:
        tokens = re.findall(r"[a-zA-Z0-9\+\#\-]+", user_query.lower())
        keywords: list[str] = []
        detected_langs: list[str] = []
        seen: set[str] = set()

        for tok in tokens:
            clean = tok.strip("-")
            if not clean or len(clean) < 2 or clean in STOP_WORDS:
                continue
            if clean in KNOWN_LANGUAGES and clean not in detected_langs:
                detected_langs.append(clean if clean != "cpp" else "c++")
            if clean not in seen:
                seen.add(clean)
                keywords.append(clean)

        return keywords, detected_langs

    def expand(
        self,
        user_query: str,
        language_filter: str | None = None,
        min_stars: int | None = None,
        include_archived: bool = False,
    ) -> list[ExpandedQuery]:
        keywords, detected_langs = self.extract_keywords(user_query)
        lang = language_filter or (detected_langs[0] if detected_langs else None)

        qualifiers: list[str] = []
        if lang:
            qualifiers.append(f"language:{lang}")
        if min_stars is not None and min_stars > 0:
            qualifiers.append(f"stars:>={min_stars}")
        if not include_archived:
            qualifiers.append("archived:false")
        qual_str = " ".join(qualifiers)

        candidates: list[ExpandedQuery] = []
        core_terms = [k for k in keywords if k not in KNOWN_LANGUAGES][:4]
        if not core_terms:
            core_terms = keywords[:4] or [user_query.strip()[:60]]

        # 1. Core combined query
        core_q = " ".join(core_terms[:3])
        candidates.append(
            ExpandedQuery(
                query_text=f"{core_q} {qual_str}".strip(),
                rationale="Core project keywords",
            )
        )

        # 2. Name & description focused query
        if len(core_terms) >= 2:
            candidates.append(
                ExpandedQuery(
                    query_text=f"{' '.join(core_terms[:2])} in:name,description {qual_str}".strip(),
                    rationale="Targeted name and description match",
                )
            )

        # 3. README-focused query
        candidates.append(
            ExpandedQuery(
                query_text=f"{' '.join(core_terms[:2])} in:readme {qual_str}".strip(),
                rationale="README documentation match",
            )
        )

        # 4. Synonym / domain expansion queries
        synonym_terms: list[str] = []
        for kw in core_terms:
            for syn in TECH_SYNONYMS.get(kw, []):
                if syn not in synonym_terms and syn not in core_terms:
                    synonym_terms.append(syn)

        if synonym_terms:
            anchor = core_terms[0]
            for syn in synonym_terms[:2]:
                candidates.append(
                    ExpandedQuery(
                        query_text=f"{anchor} {syn} {qual_str}".strip(),
                        rationale=f"Domain expansion: {syn}",
                    )
                )

        # Deduplicate normalized queries
        unique: list[ExpandedQuery] = []
        seen_q: set[str] = set()
        for c in candidates:
            norm = " ".join(c.query_text.split()).lower()
            if norm and norm not in seen_q:
                seen_q.add(norm)
                unique.append(c)

        return unique[:6]

    def generate_adaptive_queries(
        self,
        user_query: str,
        existing_queries: list[str],
        language_filter: str | None = None,
    ) -> list[ExpandedQuery]:
        keywords, detected_langs = self.extract_keywords(user_query)
        lang = language_filter or (detected_langs[0] if detected_langs else None)
        existing_norm = {" ".join(q.split()).lower() for q in existing_queries}

        adaptive: list[ExpandedQuery] = []
        if keywords:
            # Partition by stars to narrow ceiling-hitting queries
            q1 = f"{' '.join(keywords[:2])} stars:>=50 archived:false"
            if lang:
                q1 += f" language:{lang}"
            if " ".join(q1.split()).lower() not in existing_norm:
                adaptive.append(
                    ExpandedQuery(
                        query_text=q1,
                        rationale="Adaptive narrowing (stars >= 50)",
                        is_adaptive=True,
                    )
                )
        return adaptive[:2]

