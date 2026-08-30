import os


ASR_MODELS = {
    "en": "small",
    "hi": "medium",
}
AUTO_MODEL = ASR_MODELS["en"]
HIGH_ACCURACY_HINDI_MODEL = "large-v3"

ENGLISH_MODEL = ASR_MODELS["en"]
HINDI_MODEL = ASR_MODELS["hi"]
HINDI_HIGH_ACCURACY_MODEL = HIGH_ACCURACY_HINDI_MODEL



def get_language_model_config(hindi_accuracy_mode="balanced"):
    """Return the configured ASR model for each detected speech language."""
    mode = (hindi_accuracy_mode or "balanced").strip().lower()
    if mode not in {"balanced", "high"}:
        raise ValueError("hindi_accuracy_mode must be balanced or high")

    hindi_model = os.getenv(
        "HINDI_ASR_MODEL",
        HINDI_MODEL if mode == "balanced" else HIGH_ACCURACY_HINDI_MODEL,
    )
    if not hindi_model:
        raise ValueError("HINDI_ASR_MODEL cannot be empty")

    return {
        **ASR_MODELS,
        "hi": hindi_model,
    }


def model_for_language(language, hindi_accuracy_mode="balanced"):
    config = get_language_model_config(hindi_accuracy_mode)
    try:
        return config[language]
    except KeyError as error:
        raise ValueError(
            f"Unsupported detected speech language: {language!r}"
        ) from error


def model_for_requested_language(language, hindi_accuracy_mode="balanced"):
    """Select one model before loading Whisper for this video."""
    if language is None:
        return os.getenv("AUTO_ASR_MODEL", AUTO_MODEL)
    return model_for_language(language, hindi_accuracy_mode)
