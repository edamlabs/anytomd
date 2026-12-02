"""The public surface: three verbs, each with its `a`-prefixed async twin."""

from anytomd.engines.registry import RegistryEngine
from anytomd.infra.config.ocr import OcrSettings
from anytomd.logic.conversion.conversion import Conversion
from anytomd.logic.description.description import Description
from anytomd.logic.detection.detection import Detection
from anytomd.logic.readiness.readiness import OcrReadiness
from anytomd.logic.sources.sources import InputSource, Source
from anytomd.models.shared.documents import Document
from anytomd.models.shared.specs import (
    DEFAULT_MAX_IMAGE_BYTES,
    DEFAULT_MAX_INPUT_BYTES,
    DEFAULT_MAX_ZIP_BYTES,
    ConversionSpec,
    OcrSpec,
    VisionSpec,
)
from anytomd.providers.adapters.document.convert.native import NativeConvertAdapter


def convert(
    source: Source,
    *,
    format: str | None = None,
    images: bool = False,
    comments: bool = False,
    strict: bool = False,
    ocr: bool | OcrSpec = True,
    vision: VisionSpec | None = None,
    max_input_bytes: int = DEFAULT_MAX_INPUT_BYTES,
    max_image_bytes: int = DEFAULT_MAX_IMAGE_BYTES,
    max_zip_bytes: int = DEFAULT_MAX_ZIP_BYTES,
) -> Document:
    """Convert a document — a path, or bytes with their `format` — to Markdown."""
    spec = ConversionSpec(
        images=images,
        comments=comments,
        strict=strict,
        ocr=OcrSettings.spec_of(ocr=ocr),
        vision=vision,
        max_input_bytes=max_input_bytes,
        max_image_bytes=max_image_bytes,
        max_zip_bytes=max_zip_bytes,
    )
    return Conversion(spec, NativeConvertAdapter(), RegistryEngine()).run(
        InputSource.build(source, format, NativeConvertAdapter())
    )


async def aconvert(
    source: Source,
    *,
    format: str | None = None,
    images: bool = False,
    comments: bool = False,
    strict: bool = False,
    ocr: bool | OcrSpec = True,
    vision: VisionSpec | None = None,
    max_input_bytes: int = DEFAULT_MAX_INPUT_BYTES,
    max_image_bytes: int = DEFAULT_MAX_IMAGE_BYTES,
    max_zip_bytes: int = DEFAULT_MAX_ZIP_BYTES,
) -> Document:
    """`convert`, off the event loop; a document's images are resolved concurrently."""
    spec = ConversionSpec(
        images=images,
        comments=comments,
        strict=strict,
        ocr=OcrSettings.spec_of(ocr=ocr),
        vision=vision,
        max_input_bytes=max_input_bytes,
        max_image_bytes=max_image_bytes,
        max_zip_bytes=max_zip_bytes,
    )
    return await Conversion(spec, NativeConvertAdapter(), RegistryEngine()).arun(
        await InputSource.abuild(source, format, NativeConvertAdapter())
    )


def ocr_ready(spec: OcrSpec | None = None) -> list[str]:
    """What local OCR still needs — languages without traineddata, models not pulled — without touching the network."""
    return OcrReadiness(RegistryEngine()).run(OcrSettings.from_env() if spec is None else spec)


def detect(source: Source, *, name: str | None = None) -> str | None:
    """The format of a path or of bytes (`name` helps for bytes), or None."""
    return Detection(NativeConvertAdapter()).run(source, name)


async def adetect(source: Source, *, name: str | None = None) -> str | None:
    """`detect`, off the event loop."""
    return await Detection(NativeConvertAdapter()).arun(source, name)


def describe(source: Source, *, format: str | None = None, vision: VisionSpec | None = None) -> Document:
    """Describe an image with the vision model; needs the `vlm` extra and a model."""
    return Description(vision, RegistryEngine()).run(InputSource.build(source, format, NativeConvertAdapter()))


async def adescribe(source: Source, *, format: str | None = None, vision: VisionSpec | None = None) -> Document:
    """`describe`, off the event loop."""
    return await Description(vision, RegistryEngine()).arun(
        await InputSource.abuild(source, format, NativeConvertAdapter())
    )
