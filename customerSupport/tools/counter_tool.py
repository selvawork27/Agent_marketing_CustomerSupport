"""
CrewAI tool: expose ntimes counter (already handled inside mysql_tool on lookup,
but exposed here for explicit querying / analytics).
"""

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from sqlalchemy import func

from db.mysql_client import get_session, IssueStat, Issue, Keyword, Module


class CounterQueryInput(BaseModel):
    module: str  = Field(..., description="Module name")
    keyword: str = Field(..., description="Keyword text")


class IssueCounterTool(BaseTool):
    name: str        = "issue_counter_query"
    description: str = (
        "Query how many times a specific issue (module + keyword) has been reported. "
        "Useful for understanding issue frequency without triggering an increment."
    )
    args_schema: type[BaseModel] = CounterQueryInput

    def _run(self, module: str, keyword: str) -> str:
        with get_session() as sess:
            row = (
                sess.query(IssueStat.ntimes, Module.name, Keyword.keyword)
                .join(Issue,   IssueStat.issue_id   == Issue.id)
                .join(Keyword, Issue.keyword_id      == Keyword.id)
                .join(Module,  Keyword.module_id     == Module.id)
                .filter(
                    func.lower(Module.name)     == module.lower(),
                    func.lower(Keyword.keyword) == keyword.lower(),
                )
                .first()
            )
        if row is None:
            return f"No counter found for module='{module}', keyword='{keyword}'."
        return (
            f"Issue '{row.keyword}' in module '{row.name}' "
            f"has been reported {row.ntimes} time(s)."
        )