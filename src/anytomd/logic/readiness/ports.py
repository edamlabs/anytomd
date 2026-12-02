"""What the readiness probe asks of the world: whether the Rust OCR is built, and which modules load."""

from types import ModuleType
from typing import Protocol


class RegistryPort(Protocol):
    """The engine's answers about what this machine carries."""

    def oar_available(self) -> bool: ...

    def module(self, path: str) -> ModuleType | None: ...
