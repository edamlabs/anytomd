"""anytomd: any document to clean Markdown, on the anytomd-rs engine.

Declared `__init__` exception (tax-py-naming): the distribution's public surface is the package itself,
`import anytomd as ad; ad.convert(...)`, so this module re-exports `logic.api` and the infra contracts. Nothing else.
"""

from importlib.metadata import version

from anytomd._native import ENGINE_VERSION
from anytomd.api.verbs import aconvert, adescribe, adetect, convert, describe, detect, ocr_ready
from anytomd.infra.errors import (
    ConversionError,
    DescriptionError,
    InputTooLargeError,
    MalformedDocumentError,
    MissingExtraError,
    UnknownFormatError,
)
from anytomd.models.shared.documents import Document
from anytomd.models.shared.specs import OcrSpec, VisionSpec
from anytomd.models.shared.warnings import DocumentWarning

__version__ = version("anytomd")

__all__ = [
    "ENGINE_VERSION",
    "ConversionError",
    "DescriptionError",
    "Document",
    "DocumentWarning",
    "InputTooLargeError",
    "MalformedDocumentError",
    "MissingExtraError",
    "OcrSpec",
    "UnknownFormatError",
    "VisionSpec",
    "__version__",
    "aconvert",
    "adescribe",
    "adetect",
    "convert",
    "describe",
    "detect",
    "ocr_ready",
]
