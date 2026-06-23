from crewai import LLM
from config import get_settings

settings = get_settings()

llm = LLM(
    model=settings.model,
    api_key=settings.groq_api_key
)