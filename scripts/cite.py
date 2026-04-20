#!/usr/bin/env python3.11
"""
cite.py — Works Cited Citation Engine

Directly queries the ChromaDB clinical vault index and returns formatted
citations suitable for a works cited page. Each citation includes the
source file path, section header, relevance score, and a text excerpt.

Usage:
  python3.11 ~/.dizzy_rag/scripts/cite.py "query" [--top N]
  python3.11 ~/.dizzy_rag/scripts/cite.py "query" --works-cited
  python3.11 ~/.dizzy_rag/scripts/cite.py "query" --verbose

Examples:
  python3.11 ~/.dizzy_rag/scripts/cite.py "achondroplasia motor development"
  python3.11 ~/.dizzy_rag/scripts/cite.py "dorsiflexion free AFO" --top 3
  python3.11 ~/.dizzy_rag/scripts/cite.py "pediatric gait" --works-cited
"""

import argparse
import sys
from pathlib import Path

# Setup paths
SCRIPTS_DIR = Path.home() / ".dizzy_rag" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

# Constants
VAULT_ROOT = Path.home() / "Documents" / "Professional Storage"
CHROMA_PATH = Path.home() / ".dizzy_rag" / "chroma_db"
COLLECTION_NAME = "clinical_vault"
DEFAULT_TOP = 5
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def get_embedding_model():
    """Load and return the embedding model (cached after first call)."""
    return SentenceTransformer(EMBEDDING_MODEL)


def search_vault(query: str, top_k: int = DEFAULT_TOP) -> list:
    """Query the ChromaDB vault and return formatted results."""
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    collection = client.get_collection(name=COLLECTION_NAME)
    model = get_embedding_model()
    
    query_embedding = model.encode([query]).tolist()
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )
    
    output = []
    for i in range(len(results["documents"][0])):
        distance = results["distances"][0][i]
        relevance = round(1 - distance, 3)
        doc = results["documents"][0][i]
        meta = results["metadatas"][0][i]
        
        output.append({
            "rank": i + 1,
            "relevance": relevance,
            "source": meta.get("source", ""),
            "header": meta.get("header", ""),
            "preview": doc[:500] + ("..." if len(doc) > 500 else ""),
            "text": doc,
        })
    
    return output


def format_citation_entry(result: dict, index: int, verbose: bool = False) -> str:
    """Format a single result as a citation block."""
    source = result.get("source", "")
    header = result.get("header", "")
    relevance = result.get("relevance", "")
    text = result.get("text" if verbose else "preview", "")
    
    lines = [
        f"[{index}] {source}",
        f"    Relevance: {relevance}",
    ]
    if header:
        lines.append(f"    Section: {header}")
    if text:
        lines.append(f"    \"{text}\"")
    
    return "\n".join(lines)


def format_works_cited(results: list) -> str:
    """Format results as a formal works cited section."""
    lines = [
        "=" * 60,
        "WORKS CITED",
        "=" * 60,
        "",
    ]
    
    for i, result in enumerate(results, 1):
        source = result.get("source", "")
        header = result.get("header", "")
        relevance = result.get("relevance", "")
        text = result.get("preview", "")
        
        # Format source as filename (work title)
        filename = Path(source).stem
        
        lines.append(f"[{i}] {source}")
        lines.append(f"    Relevance: {relevance}")
        if header:
            lines.append(f"    Section: {header}")
        if text:
            lines.append(f"    \"{text}\"")
        lines.append("")
    
    lines.append(f"Total citations: {len(results)}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Citation engine for clinical vault",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3.11 ~/.dizzy_rag/scripts/cite.py "achondroplasia motor development"
  python3.11 ~/.dizzy_rag/scripts/cite.py "dorsiflexion free AFO" --top 3
  python3.11 ~/.dizzy_rag/scripts/cite.py "pediatric gait" --works-cited
  python3.11 ~/.dizzy_rag/scripts/cite.py "core strengthening" --verbose
        """
    )
    parser.add_argument("query", nargs="?", help="Search query (required)")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP, help=f"Number of results (default: {DEFAULT_TOP})")
    parser.add_argument("--works-cited", action="store_true", help="Format as a formal works cited section")
    parser.add_argument("--verbose", action="store_true", help="Include full text excerpts")
    parser.add_argument("--raw", action="store_true", help="Output raw JSON")
    args = parser.parse_args()
    
    if not args.query:
        parser.print_help()
        return
    
    results = search_vault(args.query, top_k=args.top)
    
    if not results:
        print("No results found.")
        return
    
    if args.raw:
        import json
        print(json.dumps(results, indent=2, default=str))
        return
    
    if args.works_cited:
        print(format_works_cited(results))
        return
    
    # Default: formatted citations
    for i, result in enumerate(results, 1):
        print(format_citation_entry(result, i, verbose=args.verbose))
        print()


if __name__ == "__main__":
    main()
