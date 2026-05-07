"""LLM client factory.

Three backends are supported (see Settings.llm_mode):
  - "stub"          : no client; AI services bypass this module entirely
  - "azure"         : AzureOpenAI in EU region (Aarhus tenant)
  - "openai_compat" : any OpenAI-compatible /v1 endpoint (vLLM, llama.cpp,
                      Ollama, LocalAI, Mistral La Plateforme EU, ...)

Honors Gennemsigtigheds-princippet: the resolved (client, model) pair is
recorded in the audit log so we always know which backend produced an output.
"""

from functools import lru_cache

from openai import AzureOpenAI, OpenAI

from app.config import settings


@lru_cache(maxsize=1)
def get_azure_client() -> AzureOpenAI:
    return AzureOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_api_version,
    )


@lru_cache(maxsize=1)
def get_openai_compat_client() -> OpenAI:
    if not settings.openai_base_url:
        raise RuntimeError(
            "OP_OPENAI_BASE_URL must be set when OP_LLM_MODE=openai_compat"
        )
    return OpenAI(base_url=settings.openai_base_url, api_key=settings.openai_api_key)


def resolve_client_and_model() -> tuple[object, str]:
    """Return (chat-completions-capable client, model name) for current llm_mode.

    Raises if called in stub mode — callers must check `settings.llm_mode == "stub"`
    before calling this.
    """
    if settings.llm_mode == "azure":
        return get_azure_client(), settings.azure_openai_deployment
    if settings.llm_mode == "openai_compat":
        return get_openai_compat_client(), settings.openai_model
    raise RuntimeError(f"resolve_client_and_model called in mode {settings.llm_mode!r}")


# Backwards-compat for translator.py which still imports get_client.
get_client = get_azure_client
