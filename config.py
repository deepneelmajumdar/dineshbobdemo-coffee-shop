"""
IBM Research Agent — Configuration & IBM watsonx.ai / Granite client setup.
Loads credentials from .env and exposes a ready-to-use ModelInference instance.
"""

import os
from dotenv import load_dotenv
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()


class IBMConfig:
    """Centralised IBM Cloud / Granite configuration."""

    API_KEY: str = os.getenv("IBM_WATSONX_API_KEY", "")
    PROJECT_ID: str = os.getenv("IBM_WATSONX_PROJECT_ID", "")
    URL: str = os.getenv("IBM_WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
    MODEL_ID: str = os.getenv("GRANITE_MODEL_ID", "ibm/granite-3-8b-instruct")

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
        """Raise if mandatory credentials are missing."""
        missing = [k for k, v in {
            "IBM_WATSONX_API_KEY": cls.API_KEY,
            "IBM_WATSONX_PROJECT_ID": cls.PROJECT_ID,
        }.items() if not v or v.startswith("your_")]
        if missing:
            raise EnvironmentError(
                f"Missing or placeholder IBM credentials in .env: {', '.join(missing)}\n"
                "→ Update your .env file with real values from https://cloud.ibm.com"
            )


def get_granite_model() -> ModelInference:
    """Return a configured IBM Granite ModelInference instance."""
    IBMConfig.validate()

    credentials = Credentials(
        url=IBMConfig.URL,
        api_key=IBMConfig.API_KEY,
    )

    gen_params = {
        GenParams.MAX_NEW_TOKENS: IBMConfig.MAX_NEW_TOKENS,
        GenParams.MIN_NEW_TOKENS: IBMConfig.MIN_NEW_TOKENS,
        GenParams.TEMPERATURE: IBMConfig.TEMPERATURE,
        GenParams.TOP_P: IBMConfig.TOP_P,
        GenParams.TOP_K: IBMConfig.TOP_K,
        GenParams.REPETITION_PENALTY: IBMConfig.REPETITION_PENALTY,
    }

    model = ModelInference(
        model_id=IBMConfig.MODEL_ID,
        credentials=credentials,
        project_id=IBMConfig.PROJECT_ID,
        params=gen_params,
    )
    return model
