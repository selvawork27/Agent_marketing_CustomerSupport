from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from db.mysql_client import lookup_issue, get_all_modules_keywords


class MySQLLookupInput(BaseModel):
    module: str = Field(..., description="Support module")
    keyword: str = Field(..., description="Issue keyword")


# IMPORTANT:
# Groq requires properties to exist in JSON schema
class EmptyInput(BaseModel):
    dummy: str = Field(
        default="list",
        description="Dummy field required for Groq tool schema compatibility"
    )


class MySQLLookupTool(BaseTool):
    name: str = "mysql_issue_lookup"

    description: str = (
        "Look up support issues by module and keyword."
    )

    args_schema: Type[BaseModel] = MySQLLookupInput

    def _run(self, module: str, keyword: str) -> str:
        result = lookup_issue(module, keyword)

        if result is None:
            return "No matching issue found."

        return (
            f"Module: {result['module']}\n"
            f"Keyword: {result['keyword']}\n"
            f"Description: {result['description']}\n"
            f"Times reported: {result['ntimes']}\n"
            f"Resolution: {result['resolution']}"
        )


class ModuleKeywordListTool(BaseTool):
    name: str = "mysql_list_modules_keywords"

    description: str = (
        "Retrieve all available module and keyword pairs."
    )

    # IMPORTANT FIX
    args_schema: Type[BaseModel] = EmptyInput

    def _run(self, dummy: str = "list") -> str:
        rows = get_all_modules_keywords()

        if not rows:
            return "No modules/keywords configured."

        lines = [
            f"- [{r['module']}] {r['keyword']}"
            for r in rows
        ]

        return "Available modules and keywords:\n" + "\n".join(lines)