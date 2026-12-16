"""Task 2 CLI entry point — foundation stub.

The RAG pipeline (ingestion, embeddings, ChromaDB/FAISS, retrieval,
citations) is implemented in DATHEON-GENAI-02. See ROADMAP.md.
"""

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Task 2: RAG document Q&A (stub, Phase 02)")
    parser.add_argument("--query", default=None)
    parser.add_argument("--docs", default=None)
    parser.add_argument("--mock", action="store_true")
    parser.parse_args(argv)
    print("Task 2 foundation stub — RAG pipeline arrives in DATHEON-GENAI-02.")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main())
