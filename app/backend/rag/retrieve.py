from __future__ import annotations

import re
from dataclasses import dataclass
from config import settings

FRONT_MATTER = re.compile(r"^---\n(.*?)\n---\n", re.S)


@dataclass
class KnowledgeChunk:
    doc: str
    section: str
    applies_to: list[str]
    failure_modes: list[str]
    path: str
    text: str

    def score(self, query: str) -> int:
        q = query.lower()
        blob = f"{self.doc} {self.section} {' '.join(self.applies_to)} {' '.join(self.failure_modes)} {self.text}".lower()
        score = 0
        doc_l = self.doc.lower().replace("-", " ")
        applies = " ".join(self.applies_to).lower()
        for token in set(re.findall(r"[a-z0-9+\-]+", q)):
            if len(token) < 3:
                continue
            if token in blob:
                score += 1
            if token in doc_l or token in applies:
                score += 4
            if token in self.failure_modes or token in self.section.lower():
                score += 2
        return score


def _parse_list(raw: str) -> list[str]:
    inner = raw.strip()
    if inner.startswith("[") and inner.endswith("]"):
        inner = inner[1:-1]
    return [item.strip(" '\"") for item in inner.split(",") if item.strip(" '\"")]


def load_corpus() -> list[KnowledgeChunk]:
    root = settings.data_dir / "knowledge"
    chunks: list[KnowledgeChunk] = []
    skip_names = {"readme.md", "knowledge_sources.md"}
    for path in root.rglob("*.md"):
        if path.name.lower() in skip_names:
            continue
        if any(part.startswith("_") or part in {"legacy", "retired"} for part in path.parts):
            continue
        if "fx200" in path.name.lower() or "frostline" in path.name.lower():
            continue
        text = path.read_text(encoding="utf-8")
        match = FRONT_MATTER.match(text)
        meta: dict[str, str] = {}
        body = text
        if match:
            for line in match.group(1).splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip()
            body = text[match.end() :]
        chunks.append(
            KnowledgeChunk(
                doc=meta.get("doc", path.stem),
                section=meta.get("section", path.stem),
                applies_to=_parse_list(meta.get("applies_to", "")),
                failure_modes=_parse_list(meta.get("failure_modes", "")),
                path=str(path.relative_to(settings.repo_root)),
                text=body.strip(),
            )
        )
    return chunks


def retrieve(query: str, k: int = 3) -> list[dict]:
    ranked = sorted(load_corpus(), key=lambda chunk: chunk.score(query), reverse=True)
    top = [chunk for chunk in ranked if chunk.score(query) > 0][:k]
    return [
        {
            "document": chunk.doc,
            "section": chunk.section,
            "path": chunk.path,
            "applies_to": chunk.applies_to,
            "excerpt": chunk.text[:900],
        }
        for chunk in top
    ]
