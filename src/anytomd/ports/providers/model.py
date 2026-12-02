"""Ports of the model providers."""

from types import TracebackType
from typing import Protocol, Self

from anytomd.ports.providers.base import LifecycleProviderPort


class DescriberPort(LifecycleProviderPort, Protocol):
    """Describes an image in words with a vision model; scoped by `with` / `async with`, which own its clients."""

    ##### PUBLIC #####

    @property
    def concurrency(self) -> int: ...

    def __enter__(self) -> Self: ...

    def __exit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None: ...

    def describe(self, image: bytes, mime_type: str) -> str: ...

    async def adescribe(self, image: bytes, mime_type: str) -> str: ...
