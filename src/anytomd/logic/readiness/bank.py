"""The sentences the readiness probe says: each gap a person reads is a member, with what it means."""

from enum import Enum
from typing import NamedTuple


class Gap(NamedTuple):
    """One thing local OCR may still need: the English sentence template and when it is said."""

    template: str
    description: str

    def render(self, **fields: object) -> str:
        """The sentence with its fields filled in."""
        return self.template.format(**fields)


class ReadinessBank(Gap, Enum):
    """Every gap `ocr_ready` reports, English, bank version 1."""

    EXTRA_MISSING = Gap(
        "the '{extra}' extra is not installed: pip install 'anytomd[{extra}]'",
        "A liteparse-backed engine was asked for and its extra is absent.",
    )
    TESSERACT_LANGUAGES = Gap(
        "tesseract languages {missing}: convert once with network, or pass tessdata_path / set TESSDATA_PREFIX",
        "Languages with no traineddata file in any directory Tesseract looks in.",
    )
    OCRIA_UNPULLED = Gap(
        "ocria-nano model not pulled: python -c \"from liteparse import models; models.pull('ocria-nano')\"",
        "The ocria-nano engine was asked for and its model is not on disk.",
    )
    OAR_UNBUILT = Gap(
        "the Rust OCR engine is not built for this platform (Intel macOS)",
        "The wheel carries no oar engine.",
    )
    OAR_UNREAD = Gap(
        "no embedded oar recognizer reads {language!r}: use size 'small' or 'medium'",
        "Tiny embeds one recognizer per script and the language is in none.",
    )
    OAR_MODELS_MISSING = Gap(
        "oar {size} models missing from {where}: place the PP-OCRv6 files there, or use size 'tiny'",
        "Small and medium read their models from ANYTOMD_OCR_MODEL_DIR and it lacks them.",
    )
