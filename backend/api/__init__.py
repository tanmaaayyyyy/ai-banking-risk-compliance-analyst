from .documents import router as documents_router
from .query import router as query_router
from .history import router as history_router, router2 as customers_router
from .simulator import router as simulator_router

__all__ = [
    "documents_router",
    "query_router",
    "history_router",
    "customers_router",
    "simulator_router",
]
