from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root holds the dev SQLite file so backend and ingest agree on location
# regardless of which directory commands are run from.
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_SQLITE = _PROJECT_ROOT / "open_parliament.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="OP_", extra="ignore")

    # SQLite is the default for local dev — zero install, file lives at project root.
    # For prod set OP_DATABASE_URL=postgresql+psycopg://user:pw@host:5432/open_parliament
    database_url: str = f"sqlite:///{_DEFAULT_SQLITE.as_posix()}"

    # LLM mode:
    #   "stub"          - deterministic fixtures, no network. Default for local dev.
    #   "azure"         - Azure OpenAI in Aarhus's tenant (EU region).
    #   "openai_compat" - any OpenAI-compatible /v1 endpoint: vLLM, llama.cpp,
    #                     Ollama, LocalAI, Mistral La Plateforme EU, etc.
    llm_mode: str = "stub"

    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_deployment: str = "gpt-4o"

    # OpenAI-compatible self-hosted endpoint
    openai_base_url: str = ""
    openai_api_key: str = "not-needed"
    openai_model: str = "llama-3.1-70b-instruct"

    principles_version: str = "1.0.0"


settings = Settings()
