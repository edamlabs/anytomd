"""What a source asks of the world: the engine's format detection; and what a source offers its consumers."""

from typing import Protocol


class DetectPort(Protocol):
    """Names the format of a name and its first bytes."""

    def detect(self, name: str, data: bytes) -> str | None: ...


class SourcePort(Protocol):
    """A path or bytes, read when a route needs them."""

    ##### PUBLIC #####

    def load(self) -> bytes: ...

    async def aload(self) -> bytes: ...

    def size(self) -> int: ...
