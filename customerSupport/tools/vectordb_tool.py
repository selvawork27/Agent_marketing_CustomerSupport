"""
CrewAI tool: semantic similarity search via ChromaDB.
"""

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from db.chroma_client import similarity_search


class VectorSearchInput(BaseModel):
    query: str     = Field(..., description="Natural-language customer query to search for")
    n_results: int = Field(3,  description="Number of similar documents to return")


class VectorDBSearchTool(BaseTool):
    name: str        = "vectordb_similarity_search"
    description: str = (
        "Perform a semantic similarity search in ChromaDB to find support documents "
        "relevant to the customer's query. Returns top matching documents with scores."
    )
    args_schema: type[BaseModel] = VectorSearchInput

    def _run(self, query: str, n_results: int = 3) -> str:
        results = similarity_search(query, n_results=n_results)
        if not results:
            return "No similar documents found in the knowledge base."

        lines = []
        for i, r in enumerate(results, 1):
            meta  = r.get("metadata", {})
            score = r.get("score", 0)
            lines.append(
                f"{i}. [Score: {score:.2f}] "
                f"Module={meta.get('module','?')} | Keyword={meta.get('keyword','?')}\n"
                f"   {r['content']}"
            )
        return "\n\n".join(lines)