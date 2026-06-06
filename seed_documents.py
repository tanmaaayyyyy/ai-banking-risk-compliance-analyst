"""
Seed the knowledge base with sample banking documents.
Run: python seed_documents.py
"""
import asyncio
import os
import sys

sys.path.insert(0, ".")

from backend.rag.ingestion import ingest_document

SAMPLE_DOCS = [
    ("sample_documents/rbi_kyc_guidelines.txt", "regulation", "RBI KYC Master Direction 2016"),
    ("sample_documents/loan_policy.txt", "policy", "Internal Loan Policy v3.2"),
    ("sample_documents/aml_policy.txt", "aml", "AML CFT Policy v2.1"),
]


async def main():
    print("Seeding knowledge base with sample banking documents...")
    total_chunks = 0
    for path, doc_type, name in SAMPLE_DOCS:
        if not os.path.exists(path):
            print(f"  SKIP (file not found): {path}")
            continue
        try:
            n = await ingest_document(path, doc_type, name)
            print(f"  OK  [{doc_type:12}] {name} → {n} chunks")
            total_chunks += n
        except Exception as e:
            print(f"  FAIL {name}: {e}")

    print(f"\nDone. {total_chunks} total chunks added to ChromaDB.")
    print("You can now ask questions about KYC, loan policies, and AML regulations.")


if __name__ == "__main__":
    asyncio.run(main())
