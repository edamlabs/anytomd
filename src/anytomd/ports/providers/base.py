"""The lifecycle every provider lives by: opened, closed, asked how it is."""

from types import TracebackType
from typing import ClassVar, Protocol, Self

from anytomd.models.providers.base import ProviderSpec


class LifecycleProviderPort(Protocol):
    """What a provider declares and how it lives: a spec, `async with`, a health answer."""

    spec: ClassVar[ProviderSpec]

    async def __aenter__(self) -> Self: ...

    async def __aexit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None: ...

    async def health(self) -> bool: ...
