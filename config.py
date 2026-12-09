"""
IBM Research Agent — Configuration & LLM client setup.

Provider routing (set LLM_PROVIDER in .env):
  replicate  → ibm-granite/granite-4.2-8b on Replicate (default)
  watsonx    → IBM Granite on watsonx.ai (fallback)
"""

import os
from dotenv import load_dotenv

load_dotenv()


class IBMConfig:
    """Centralised configuration for the Research Agent."""

    # LLM provider: 'replicate' | 'watsonx'
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "replicate")

    # Replicate
    REPLICATE_API_TOKEN: str = os.getenv("REPLICATE_API_TOKEN", "")
    GRANITE_MODEL_ID: str = os.getenv("GRANITE_MODEL_ID", "ibm-granite/granite-4.2-8b")

    # watsonx.ai (fallback)
    API_KEY: str = os.getenv("IBM_WATSONX_API_KEY", "")
    PROJECT_ID: str = os.getenv("IBM_WATSONX_PROJECT_ID", "")
    URL: str = os.getenv("IBM_WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
    # watsonx model alias kept for display / fallback
    MODEL_ID: str = GRANITE_MODEL_ID

    # Inference hyperparameters
    MAX_NEW_TOKENS: int = int(os.getenv("GRANITE_MAX_NEW_TOKENS", 1024))
    MIN_NEW_TOKENS: int = int(os.getenv("GRANITE_MIN_NEW_TOKENS", 10))
    TEMPERATURE: float = float(os.getenv("GRANITE_TEMPERATURE", 0.7))
    TOP_P: float = float(os.getenv("GRANITE_TOP_P", 0.9))
    TOP_K: int = int(os.getenv("GRANITE_TOP_K", 50))
    REPETITION_PENALTY: float = float(os.getenv("GRANITE_REPETITION_PENALTY", 1.1))

    # Agent settings
    AGENT_NAME: str = os.getenv("AGENT_NAME", "IBM Research Agent")
    AGENT_VERSION: str = os.getenv("AGENT_VERSION", "1.0.0")
    MAX_PAPERS: int = int(os.getenv("MAX_PAPERS_PER_QUERY", 10))
    MAX_SUMMARY_LENGTH: int = int(os.getenv("MAX_SUMMARY_LENGTH", 500))
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "outputs")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def validate(cls) -> None:
        """Raise if mandatory credentials are missing for the active provider."""
        if cls.LLM_PROVIDER == "replicate":
            if not cls.REPLICATE_API_TOKEN or cls.REPLICATE_API_TOKEN.startswith("your_"):
                raise EnvironmentError(
                    "Missing REPLICATE_API_TOKEN in .env\n"
                    "→ Get your token at https://replicate.com/account/api-tokens"
                )
        else:
            missing = [k for k, v in {
                "IBM_WATSONX_API_KEY": cls.API_KEY,
                "IBM_WATSONX_PROJECT_ID": cls.PROJECT_ID,
            }.items() if not v or v.startswith("your_")]
            if missing:
                raise EnvironmentError(
                    f"Missing IBM watsonx.ai credentials: {', '.join(missing)}\n"
                    "→ https://cloud.ibm.com"
                )


# ---------------------------------------------------------------------------
# Replicate client wrapper
# ---------------------------------------------------------------------------

class _ReplicateModel:
    """
    Thin wrapper around the Replicate Python client that exposes the same
    generate_text(prompt) interface used throughout the agent.
    """

    def __init__(self):
        import replicate  # imported lazily so the app works without it installed
        os.environ["REPLICATE_API_TOKEN"] = IBMConfig.REPLICATE_API_TOKEN
        self._replicate = replicate
        self._model = IBMConfig.GRANITE_MODEL_ID

    def generate_text(self, prompt: str) -> str:
        output = self._replicate.run(
            self._model,
            input={
                "prompt": prompt,
                "max_new_tokens": IBMConfig.MAX_NEW_TOKENS,
                "temperature": IBMConfig.TEMPERATURE,
                "top_p": IBMConfig.TOP_P,
                "top_k": IBMConfig.TOP_K,
                "repetition_penalty": IBMConfig.REPETITION_PENALTY,
                "min_new_tokens": IBMConfig.MIN_NEW_TOKENS,
            },
        )
        # Replicate streams tokens as an iterator — join into one string
        if hasattr(output, "__iter__") and not isinstance(output, str):
            return "".join(str(chunk) for chunk in output).strip()
        return str(output).strip()


# ---------------------------------------------------------------------------
# Public factory — used by summarizer.py and data_extractor.py
# ---------------------------------------------------------------------------

def get_granite_model():
    """
    Return a model object with a generate_text(prompt) method.
    Routes to Replicate (granite-4.2-8b) or watsonx.ai based on LLM_PROVIDER.
    """
    IBMConfig.validate()

    if IBMConfig.LLM_PROVIDER == "replicate":
        return _ReplicateModel()

    # --- watsonx.ai fallback ---
    from ibm_watsonx_ai import Credentials
    from ibm_watsonx_ai.foundation_models import ModelInference
    from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

    credentials = Credentials(url=IBMConfig.URL, api_key=IBMConfig.API_KEY)
    gen_params = {
        GenParams.MAX_NEW_TOKENS: IBMConfig.MAX_NEW_TOKENS,
        GenParams.MIN_NEW_TOKENS: IBMConfig.MIN_NEW_TOKENS,
        GenParams.TEMPERATURE: IBMConfig.TEMPERATURE,
        GenParams.TOP_P: IBMConfig.TOP_P,
        GenParams.TOP_K: IBMConfig.TOP_K,
        GenParams.REPETITION_PENALTY: IBMConfig.REPETITION_PENALTY,
    }
    return ModelInference(
        model_id=IBMConfig.MODEL_ID,
        credentials=credentials,
        project_id=IBMConfig.PROJECT_ID,
        params=gen_params,
    )
