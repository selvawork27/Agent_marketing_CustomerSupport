"""
Intent Agent — identifies the module and keyword from a customer's message.
"""

from crewai import Agent
from llm import llm
from tools.mysql_tool import ModuleKeywordListTool
from tools.vectordb_tool import VectorDBSearchTool


def create_intent_agent() -> Agent:
    return Agent(
        role="Intent Classifier",
        goal=(
            "Identify the exact support module and keyword that best matches "
            "the customer's query by consulting available modules/keywords and "
            "performing a semantic search."
        ),
        backstory=(
            "You are an expert triage specialist at a hospital management software company. "
            "You quickly understand what problem a customer is facing and map it to "
            "the correct module (billing, ipconsultation, opconsultation, discharge) "
            "and keyword, so the right resolution can be fetched."
        ),
        tools=[ModuleKeywordListTool(), VectorDBSearchTool()],
        verbose=True,
        llm=llm,
        allow_delegation=False,
    )