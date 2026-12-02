"""What a conversion asks of the world: the engine, the optional readers and the registry that resolves them."""

from types import TracebackType
from typing import Protocol, Self

from anytomd.models.shared.documents import Document
from anytomd.models.shared.recognition import Recognition
from anytomd.models.shared.specs import ConversionSpec, OcrSpec, VisionSpec
from anytomd.ports.providers.document import AsyncHook, Source, SyncHook


class ConvertPort(Protocol):
    """The engine: one document converted, image hooks plugged in."""

    def convert(self, source: Source, format: str | None, spec: ConversionSpec, hook: SyncHook | None) -> Document: ...

    async def aconvert(
        self, source: Source, format: str | None, spec: ConversionSpec, hook: AsyncHook | None
    ) -> Document: ...


class RecognizerPort(Protocol):
    """Reads the letters an image holds."""

    def recognize(self, image: bytes) -> Recognition: ...

    async def arecognize(self, image: bytes) -> Recognition: ...


class ReaderPort(Protocol):
    """Reads a whole PDF."""

    def read(self, source: str | bytes) -> Document: ...

    async def aread(self, source: str | bytes) -> Document: ...


class DescriberPort(Protocol):
    """Describes an image with a vision model, scoped by `with` / `async with`."""

    ##### PUBLIC #####

    @property
    def concurrency(self) -> int: ...

    def __enter__(self) -> Self: ...

    def __exit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None: ...

    async def __aenter__(self) -> Self: ...

    async def __aexit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None: ...

    def describe(self, image: bytes, mime_type: str) -> str: ...

    async def adescribe(self, image: bytes, mime_type: str) -> str: ...


class RegistryPort(Protocol):
    """Resolves the optional capabilities a conversion may use."""

    ##### PUBLIC #####

    def recognizer(self, ocr: OcrSpec | None) -> RecognizerPort | None: ...

    def reader(self, ocr: OcrSpec | None) -> ReaderPort: ...

    def describer(self, vision: VisionSpec | None) -> DescriberPort | None: ...
