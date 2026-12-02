"""Ports of the document providers: each act has a sync and an async (`a`-prefixed) form."""

import os
from collections.abc import Awaitable, Callable
from typing import Protocol

from anytomd.models.shared.documents import Document
from anytomd.models.shared.recognition import Recognition
from anytomd.models.shared.specs import ConversionSpec
from anytomd.ports.providers.base import LifecycleProviderPort

type Source = str | os.PathLike[str] | bytes
type SyncHook = Callable[[bytes, str, str], str]
type AsyncHook = Callable[[bytes, str, str], Awaitable[str]]


class ConvertPort(LifecycleProviderPort, Protocol):
    """Converts and detects the formats the engine knows; image hooks plug OCR and vision into it."""

    ##### PUBLIC #####

    def convert(self, source: Source, format: str | None, spec: ConversionSpec, hook: SyncHook | None) -> Document: ...

    async def aconvert(
        self, source: Source, format: str | None, spec: ConversionSpec, hook: AsyncHook | None
    ) -> Document: ...

    def detect(self, name: str, data: bytes) -> str | None: ...


class RecognizerPort(LifecycleProviderPort, Protocol):
    """Reads the letters an image holds; empty text when it holds none, a warning when reading failed."""

    def recognize(self, image: bytes) -> Recognition: ...

    async def arecognize(self, image: bytes) -> Recognition: ...


class ReaderPort(LifecycleProviderPort, Protocol):
    """Reads a whole document the engine does not convert (PDF)."""

    def read(self, source: str | bytes) -> Document: ...

    async def aread(self, source: str | bytes) -> Document: ...


class ParsePort(RecognizerPort, ReaderPort, Protocol):
    """Both ports at once: one parser recognizes images and reads PDFs."""
