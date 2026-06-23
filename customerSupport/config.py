from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    
    groq_api_key: str = ""
    model: str = "groq/llama-3.3-70b-versatile"

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "customer_support"

    # ChromaDB
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_collection: str = "support_docs"

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = True

    @property
    def mysql_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()