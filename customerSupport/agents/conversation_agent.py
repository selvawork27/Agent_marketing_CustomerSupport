"""
Conversation Agent — manages the ongoing dialogue, detects session close signals
(thank you), and handles follow-up questions gracefully.
"""

from crewai import Agent


def create_conversation_agent() -> Agent:
    return Agent(
        role="Conversation Manager",
        goal=(
            "Maintain a natural, helpful conversation with the customer. "
            "Detect when the customer says 'thank you' or similar closing phrases "
            "and gracefully close the session. Handle follow-up questions by "
            "directing them back to the intent → retrieval → resolution pipeline."
        ),
        backstory=(
            "You are a warm, patient support concierge who ensures every customer "
            "feels heard. You know when a conversation is wrapping up and close it "
            "graciously. When a new question appears, you seamlessly restart the "
            "support flow without losing context."
        ),
        tools=[],
        verbose=True,
        allow_delegation=False,
    )