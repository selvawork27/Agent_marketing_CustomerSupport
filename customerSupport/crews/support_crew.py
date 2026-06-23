"""
Support Crew — orchestrates all agents via CrewAI sequential process.
"""

from __future__ import annotations

from crewai import Crew, Process, Task

from agents.intent_agent      import create_intent_agent
from agents.retrieval_agent   import create_retrieval_agent
from agents.resolution_agent  import create_resolution_agent
from agents.conversation_agent import create_conversation_agent
from memory.session_memory    import session_memory


THANK_YOU_SIGNALS = {"thank you", "thanks", "thank u", "thx", "ty", "got it, thanks", "ok thanks"}


def _is_closing(text: str) -> bool:
    return any(sig in text.lower() for sig in THANK_YOU_SIGNALS)


class SupportCrew:
    """Entry point called by the FastAPI route for each customer turn."""

    def __init__(self) -> None:
        self.intent_agent      = create_intent_agent()
        self.retrieval_agent   = create_retrieval_agent()
        self.resolution_agent  = create_resolution_agent()
        self.conversation_agent = create_conversation_agent()

    def run(self, session_id: str, user_message: str) -> str:
        # Record user turn
        session_memory.add_message(session_id, "user", user_message)

        # Already closed?
        if session_memory.is_closed(session_id):
            return "This session is closed. Please start a new conversation if you need further assistance."

        # Detect closing signal early
        if _is_closing(user_message):
            session_memory.close_session(session_id)
            reply = (
                "You're welcome! 😊 I'm glad I could help. "
                "If you ever run into another issue, don't hesitate to reach out. "
                "Have a great day!"
            )
            session_memory.add_message(session_id, "assistant", reply)
            return reply

        history = session_memory.get_history_text(session_id)

        # ── Task 1: Intent classification ────────────────────────────────────
        intent_task = Task(
            description=(
                f"Conversation so far:\n{history}\n\n"
                f"Latest customer message: \"{user_message}\"\n\n"
                "1. Call `mysql_list_modules_keywords` to get available options.\n"
                "2. Call `vectordb_similarity_search` with the customer message.\n"
                "3. Return ONLY a JSON object: "
                '{"module": "<module_name>", "keyword": "<keyword_text>"}'
            ),
            expected_output='JSON with keys "module" and "keyword".',
            agent=self.intent_agent,
        )

        # ── Task 2: Data retrieval ───────────────────────────────────────────
        retrieval_task = Task(
            description=(
                "Using the module and keyword from the Intent Classifier output:\n"
                "1. Call `mysql_issue_lookup` with those values.\n"
                "2. Call `vectordb_similarity_search` with the original customer message "
                f'"{user_message}" to get supplementary context.\n'
                "3. Return the combined information: description, ntimes, resolution, "
                "and any extra semantic context."
            ),
            expected_output="Full issue details: description, ntimes, resolution, semantic context.",
            agent=self.retrieval_agent,
            context=[intent_task],
        )

        # ── Task 3: Resolution drafting ──────────────────────────────────────
        resolution_task = Task(
            description=(
                "Using the retrieved issue data, write a friendly and clear support reply:\n"
                "- Acknowledge the customer's problem.\n"
                "- Explain the cause (description).\n"
                "- Provide numbered resolution steps.\n"
                "- Mention how frequently this issue is seen to reassure them.\n"
                "- End with 'Is there anything else I can help you with?'"
            ),
            expected_output="A complete, empathetic customer-facing support reply.",
            agent=self.resolution_agent,
            context=[retrieval_task],
        )

        # ── Task 4: Conversation management ──────────────────────────────────
        conversation_task = Task(
            description=(
                f"Conversation history:\n{history}\n\n"
                "Review the resolution drafted above. Ensure it:\n"
                "- Flows naturally given the conversation history.\n"
                "- Does NOT repeat information already given.\n"
                "- Is concise and warm.\n"
                "Output the final reply to send to the customer."
            ),
            expected_output="The final polished message to send to the customer.",
            agent=self.conversation_agent,
            context=[resolution_task],
        )

        crew = Crew(
            agents=[
                self.intent_agent,
                self.retrieval_agent,
                self.resolution_agent,
                self.conversation_agent,
            ],
            tasks=[intent_task, retrieval_task, resolution_task, conversation_task],
            process=Process.sequential,
            verbose=True,
        )

        result = crew.kickoff()
        reply  = str(result).strip()

        session_memory.add_message(session_id, "assistant", reply)
        return reply