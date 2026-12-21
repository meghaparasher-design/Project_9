"""Model options with explicit provider selection; no hidden fallback."""
from langchain_config import ResearchError, load_config

MODEL_OPTIONS = {
    "Fast": ("groq", "GROQ_FAST_MODEL", "openai/gpt-oss-20b"),
    "Balanced": ("groq", "GROQ_BALANCED_MODEL", "openai/gpt-oss-120b"),
    "Alternative": ("groq", "GROQ_ALTERNATIVE_MODEL", "qwen/qwen3.8-27b"),
    "Project default": ("groq", "GROQ_MODEL", "openai/gpt-oss-20b"),
    "Backup · Gemini": ("gemini", "GEMINI_MODEL", ""),
}
def model_details(option):
    if option not in MODEL_OPTIONS:
        raise ResearchError("Choose a supported model option.")
    provider, key, default = MODEL_OPTIONS[option]
    config = load_config(())
    return provider, (config.get(key) or default).strip()

def build_model(option, max_tokens=4096):
    provider, model_id = model_details(option)
    if provider == "groq":
        from langchain_groq import ChatGroq
        config = load_config(("GROQ_API_KEY",))
        model = ChatGroq(api_key=config["GROQ_API_KEY"], model=model_id,
                         temperature=0, max_tokens=max_tokens, timeout=60, max_retries=1)
        return model, model_id
    config = load_config(("GEMINI_API_KEY","GEMINI_MODEL"))
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError:
        raise ResearchError("Install langchain-google-genai to use the optional Gemini backup.") from None
    return ChatGoogleGenerativeAI(model=model_id, google_api_key=config["GEMINI_API_KEY"],
                                   temperature=0, max_output_tokens=max_tokens,
                                   timeout=60, max_retries=1), model_id

# Reference rates and throughput, not measurements from this project.
# Source: https://console.groq.com/docs/models (checked 2026-12-20).
MODEL_GUIDE = {
    "openai/gpt-oss-20b": ("Quick scans / lower cost", "$0.17 / $0.36", "~1,000", "Production"),
    "openai/gpt-oss-120b": ("More capable reasoning / deeper reviews", "$0.33 / $0.71", "~500", "Production"),
    "qwen/qwen3.8-27b": ("Alternative reasoning model / evaluate separately", "$0.80 / $4.00", "~450", "Preview"),
}


def model_comparison(active_ids=None):
    """Use actual configured IDs, never attach default pricing to overrides."""
    rows = []
    for option in MODEL_OPTIONS:
        provider, model_id = model_details(option)
        quality, price, speed, stage = MODEL_GUIDE.get(model_id, (
            "Configured model — assess on your research", "Check provider", "Not listed", "Custom"))
        if provider != "groq":
            quality, price, speed, stage = "Optional separate provider", "Check Google", "Not listed", "Backup"
        available = "Not checked"
        if provider == "groq" and active_ids is not None:
            available = "Listed" if model_id in active_ids else "Not listed"
        elif not model_id:
            available = "Not configured"
        rows.append({"Profile": option, "Model ID": model_id or "Not configured",
                     "Best for": quality, "USD / 1M input / output tokens": price,
                     "Advertised tokens/s": speed, "Stage": stage, "Groq catalogue": available})
    return rows


def get_active_groq_models():
    """Read the authenticated Groq catalogue, without generating a completion."""
    from groq import Groq
    config = load_config(("GROQ_API_KEY",))
    try:
        with Groq(api_key=config["GROQ_API_KEY"], timeout=15, max_retries=1) as client:
            result = client.models.list()
            return {m.id for m in result.data if getattr(m, "active", True) is not False}
    except Exception:
        raise ResearchError("Groq model catalogue could not be loaded. Check your key and connectivity.") from None
