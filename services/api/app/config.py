from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "wonderful-api"
    log_level: str = "INFO"
    aws_region: str | None = None

    database_url: str = Field(
        default="postgresql://wonderful:wonderful@localhost:5432/wonderful",
        validation_alias=AliasChoices("DATABASE_URL", "database_url"),
    )

    embedding_provider: str = Field(default="local", validation_alias=AliasChoices("EMBEDDING_PROVIDER"))
    embedding_model: str = Field(
        default="all-MiniLM-L6-v2",
        validation_alias=AliasChoices("EMBEDDING_MODEL"),
    )

    llm_provider: str = Field(default="stub", validation_alias=AliasChoices("LLM_PROVIDER"))
    llm_base_url: str = Field(
        default="http://localhost:11434/v1",
        validation_alias=AliasChoices("LLM_BASE_URL"),
    )
    llm_model: str = Field(default="llama3.2", validation_alias=AliasChoices("LLM_MODEL"))
    openai_api_key: str | None = Field(default=None, validation_alias=AliasChoices("OPENAI_API_KEY"))


def get_settings() -> Settings:
    return Settings()
