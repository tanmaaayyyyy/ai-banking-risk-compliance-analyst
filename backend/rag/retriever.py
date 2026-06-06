from typing import List, Dict, Any, Optional
import structlog

from .vector_store import get_vector_store, SQLiteVectorStore

log = structlog.get_logger()


class BankingRetriever:
    @property
    def store(self) -> SQLiteVectorStore:
        return get_vector_store()

    def retrieve(
        self,
        query: str,
        k: int = 5,
        doc_type_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        chunks = self.store.similarity_search(query, k=k, doc_type_filter=doc_type_filter)
        log.info("Retrieved chunks", query=query[:50], count=len(chunks))
        return chunks

    def retrieve_policies(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        return self.retrieve(query, k=k, doc_type_filter="policy")

    def retrieve_regulations(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        results = self.retrieve(query, k=k, doc_type_filter="regulation")
        if not results:
            # Fall back to searching AML docs too
            results = self.retrieve(query, k=k, doc_type_filter="aml")
        return results

    def retrieve_all(self, query: str, k: int = 6) -> List[Dict[str, Any]]:
        return self.retrieve(query, k=k)


retriever = BankingRetriever()
