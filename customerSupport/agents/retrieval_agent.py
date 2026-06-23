"""
Retrieval Agent — fetches full issue details from MySQL and supplementary
semantic context from ChromaDB.
"""

from crewai import Agent

from tools.mysql_tool import MySQLLookupTool
from tools.vectordb_tool import VectorDBSearchTool
from tools.counter_tool import IssueCounterTool


def create_retrieval_agent() -> Agent:
    return Agent(
        role="Knowledge Retriever",
        goal=(
            "Given a module and keyword identified by the Intent Classifier, "
            "fetch the full issue description, resolution steps, and frequency "
            "counter from MySQL. Augment with semantic context from ChromaDB."
        ),
        backstory=(
            "You are a meticulous database specialist who knows exactly how to "
            "retrieve structured support records. You always fetch both the "
            "precise SQL record and relevant semantic documents to build a "
            "complete picture of the issue."
        ),
        tools=[MySQLLookupTool(), VectorDBSearchTool(), IssueCounterTool()],
        verbose=True,
        allow_delegation=False,
    )