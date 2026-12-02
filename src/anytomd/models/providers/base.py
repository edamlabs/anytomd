"""What a provider declares about itself: where it works, what it consumes, how to run it."""

from dataclasses import dataclass
from enum import StrEnum, auto


class Locality(StrEnum):
    """Where the work happens."""

    REMOTE = auto()
    EMBEDDED = auto()


class Workload(StrEnum):
    """What the work consumes."""

    IO_BOUND = auto()
    CPU_BOUND = auto()


class Isolation(StrEnum):
    """How to run it without breaking it."""

    LOOP = auto()
    THREAD = auto()


@dataclass(frozen=True, slots=True)
class ProviderSpec:
    """A provider's declaration, read by the layers above and never changed at runtime."""

    name: str
    locality: Locality
    workload: Workload
    isolation: Isolation
