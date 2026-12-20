"""Policy Markdown RAG indexer and FAISS retriever (Gemini Embedding 2, 768d)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import EMBEDDING_MODEL, FAISS_INDEX_DIR, POLICIES_DIR, load_secrets

CLAUSE_ID_RE = re.compile(r"\b((?:BFS|FX|RBI)-\d+\.\d+)\b")
_STORE_CACHE: dict[tuple[str, str], FAISS] = {}
LAST_LOAD_MODE = "uninitialized"


def _compute_manifest(policies_dir: Path) -> tuple[str, list[Path]]:
    files = sorted(policies_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No policy Markdown files found in {policies_dir}")
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.name.encode("utf-8"))
        digest.update(f.read_bytes())
    return digest.hexdigest(), files


def _load_and_chunk_policies(files: list[Path]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    docs: list[Document] = []
    for fpath in files:
        text = fpath.read_text(encoding="utf-8")
        parts = re.split(r"(?m)^(?=##\s+)", text)
        for part in parts:
            part = part.strip()
            if not part.startswith("## "):
                continue
            header, _, body = part.partition("\n")
            section = header.lstrip("#").strip()
            match = CLAUSE_ID_RE.search(section)
            clause_id = match.group(1) if match else "GENERAL"
            chunks = splitter.split_text(body.strip()) if body.strip() else [section]
            for chunk in chunks:
                content = chunk if chunk.startswith(section) else f"{section}\n{chunk}"
                docs.append(
                    Document(
                        page_content=content,
                        metadata={
                            "source": fpath.name,
                            "section": section,
                            "clause_id": clause_id,
                        },
                    )
                )
    return docs


def _get_embeddings() -> GoogleGenerativeAIEmbeddings:
    load_secrets()
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL, output_dimensionality=768)


def build_or_load_vectorstore(
    policies_dir: Path = POLICIES_DIR,
    index_dir: Path = FAISS_INDEX_DIR,
    force_rebuild: bool = False,
) -> FAISS:
    """Build or load the local cached FAISS index matching current policy files."""
    global LAST_LOAD_MODE
    policy_hash, files = _compute_manifest(Path(policies_dir))
    idx_path = Path(index_dir)
    cache_key = (str(idx_path.resolve()), policy_hash)
    manifest_file = idx_path / "manifest.json"
    faiss_file = idx_path / "index.faiss"

    if not force_rebuild and cache_key in _STORE_CACHE:
        LAST_LOAD_MODE = "memory_cache"
        return _STORE_CACHE[cache_key]

    embeddings = _get_embeddings()
    if not force_rebuild and manifest_file.exists() and faiss_file.exists():
        saved = json.loads(manifest_file.read_text(encoding="utf-8"))
        if saved.get("policy_hash") == policy_hash and saved.get("embedding_model") == EMBEDDING_MODEL:
            store = FAISS.load_local(str(idx_path), embeddings, allow_dangerous_deserialization=True)
            _STORE_CACHE[cache_key] = store
            LAST_LOAD_MODE = "disk_cache"
            return store

    docs = _load_and_chunk_policies(files)
    store = FAISS.from_documents(docs, embeddings)
    idx_path.mkdir(parents=True, exist_ok=True)
    store.save_local(str(idx_path))
    manifest_file.write_text(
        json.dumps(
            {
                "policy_hash": policy_hash,
                "embedding_model": EMBEDDING_MODEL,
                "chunk_count": len(docs),
                "dimension": int(store.index.d),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    _STORE_CACHE[cache_key] = store
    LAST_LOAD_MODE = "rebuilt"
    return store


def retrieve_policy_hits(query: str, k: int = 3, force_rebuild: bool = False) -> list[dict[str, Any]]:
    """Return top-k structured policy matches with exact source and clause metadata."""
    store = build_or_load_vectorstore(force_rebuild=force_rebuild)
    results = store.similarity_search_with_score(query, k=k)
    return [
        {
            "source": doc.metadata.get("source", "unknown"),
            "section": doc.metadata.get("section", "unknown"),
            "clause_id": doc.metadata.get("clause_id", "GENERAL"),
            "content": doc.page_content,
            "score": round(float(score), 4),
        }
        for doc, score in results
    ]


def retrieve_policy_clauses(query: str, k: int = 3, force_rebuild: bool = False) -> str:
    """Format top-k policy matches for direct inclusion in LLM audit prompts."""
    hits = retrieve_policy_hits(query, k=k, force_rebuild=force_rebuild)
    return "\n\n---\n\n".join(
        f"[SOURCE: {h['source']} | CLAUSE: {h['clause_id']} | SECTION: {h['section']}]\n{h['content']}"
        for h in hits
    )
