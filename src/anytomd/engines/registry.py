"""Optional backends, loaded by name only when their extra is installed."""

import functools
import importlib
from types import MappingProxyType, ModuleType
from typing import Final, NoReturn

from anytomd.infra.errors import DescriptionError, MissingExtraError
from anytomd.infra.logger import logger
from anytomd.models.shared.specs import OcrSpec, VisionSpec
from anytomd.ports.providers.document import ParsePort, ReaderPort, RecognizerPort
from anytomd.ports.providers.model import DescriberPort

### Each third-party library the extras install, and the extra that installs it.
EXTRAS: Final = MappingProxyType({"liteparse": "ocr", "openai": "vlm", "pydantic_settings": "vlm"})

### The providers and settings this engine loads by name: the engines layer never imports a concretion statically.
OAR: Final = "anytomd.providers.adapters.document.ocr.oar"
LITEPARSE: Final = "anytomd.providers.adapters.document.parse.liteparse"
OPENAI: Final = "anytomd.providers.drivers.model.vision.openai"
OCR_SETTINGS: Final = "anytomd.infra.config.ocr"
VISION_SETTINGS: Final = "anytomd.infra.config.vision"


class RegistryEngine:
    """Resolves the optional backends: None when their extra is absent, never an import error at `import anytomd`."""

    __slots__ = ()

    ##### PRIVATE #####

    @staticmethod
    @functools.lru_cache(maxsize=8)
    def _common_liteparse(ocr: OcrSpec, *, pdf_ocr: bool) -> ParsePort | None:
        ### One engine per spec, cached across instances and conversions: engines are heavy and hashable specs key them.
        module = RegistryEngine.module(LITEPARSE)
        return module.LiteparseParseAdapter(ocr, pdf_ocr=pdf_ocr) if module else None

    def _common_vision(self, vision: VisionSpec | None) -> VisionSpec | None:
        settings = self.module(VISION_SETTINGS)
        return vision or (settings.VisionSettings().spec() if settings else None)

    def _recognizer_liteparse(self, ocr: OcrSpec) -> RecognizerPort | None:
        return self._common_liteparse(ocr, pdf_ocr=True)

    def _recognizer_oar(self, ocr: OcrSpec) -> RecognizerPort | None:
        return self._common_oar(ocr, self._recognizer_model_dir())

    @staticmethod
    @functools.lru_cache(maxsize=4)
    def _common_oar(ocr: OcrSpec, model_dir: str | None) -> RecognizerPort | None:
        module = RegistryEngine.module(OAR)
        return module.OarOcrAdapter(ocr, model_dir=model_dir) if module and module.OarOcrAdapter.available else None

    @staticmethod
    def _recognizer_model_dir() -> str | None:
        settings = RegistryEngine.module(OCR_SETTINGS)
        return settings.OcrSettings.model_dir() if settings else None

    ############################################################

    ##### PUBLIC #####

    @staticmethod
    def module(path: str) -> ModuleType | None:
        """The module at `path`, or None when the extra it needs is not installed; any other failure raises."""
        ### The one deferred import, by design: optional backends import their third-party library at module level, so
        ### they are loaded here, by name, only once their extra is installed — `import anytomd` must never need them.
        try:
            return importlib.import_module(path)
        except ModuleNotFoundError as error:
            match error.name:
                case str() as name if name in EXTRAS:
                    logger.debug("optional backend %s unavailable: install anytomd[%s]", path, EXTRAS[name])
                    return None
            raise

    def oar_available(self) -> bool:
        """Whether this wheel carries the Rust OCR engine (every platform but Intel macOS)."""
        module = self.module(OAR)
        return bool(module and module.OarOcrAdapter.available)

    def recognizer(self, ocr: OcrSpec | None) -> RecognizerPort | None:
        """Local OCR for the spec's backend: `auto` prefers the Rust oar engine when installed and able to read the language."""
        if ocr is None:
            return None
        match ocr.backend:
            case "oar":
                return self._recognizer_oar(ocr) or self.unbuilt()
            case "auto":
                ### oar first when it reads the language; a script no embedded model reads goes to liteparse.
                return (self._recognizer_oar(ocr) if ocr.oar_reads else None) or self._recognizer_liteparse(ocr)
            case _:
                return self._recognizer_liteparse(ocr)

    def reader(self, ocr: OcrSpec | None) -> ReaderPort:
        """The PDF reader; raises when the `pdf` extra is missing."""
        backend = self._common_liteparse(ocr or OcrSpec(), pdf_ocr=ocr is not None)
        return backend or self.missing("PDF", "pdf")

    def describer(self, vision: VisionSpec | None) -> DescriberPort | None:
        """The vision model from `vision` or `ANYTOMD_VISION_*`, when the `vlm` extra is installed and a model is set."""
        module = self.module(OPENAI)
        spec = self._common_vision(vision) if module else None
        logger.debug("vision fallback %s", f"on with {spec.model!r}" if spec else "off: no vision model configured")
        return module.OpenaiVisionDriver(spec) if module and spec else None

    def require(self, vision: VisionSpec | None) -> DescriberPort:
        """The vision model, or the exact reason there is none."""
        module = self.module(OPENAI)
        spec = self._common_vision(vision) if module else self.missing("describe", "vlm")
        return module.OpenaiVisionDriver(spec) if module and spec else self.unconfigured()

    @staticmethod
    def missing(what: str, extra: str) -> NoReturn:
        """Raise the error that names the extra to install."""
        msg = f"{what} needs the '{extra}' extra: pip install 'anytomd[{extra}]'"
        raise MissingExtraError(msg)

    @staticmethod
    def unbuilt() -> NoReturn:
        """Raise the error that says this wheel carries no Rust OCR engine (Intel macOS) and what to use instead."""
        msg = "the Rust OCR engine is not built for this platform (Intel macOS): use backend 'auto' or 'tesseract'"
        raise ValueError(msg)

    @staticmethod
    def unconfigured() -> NoReturn:
        """Raise the error that says how to configure a vision model."""
        msg = "no vision model: set ANYTOMD_VISION_MODEL or pass vision=VisionSpec(model=...)"
        raise DescriptionError(msg)
