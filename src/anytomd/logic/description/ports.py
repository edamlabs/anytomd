"""What a description asks of the world: the registry that resolves the vision model."""

from typing import Protocol

from anytomd.logic.conversion.ports import DescriberPort
from anytomd.models.shared.specs import VisionSpec


class RegistryPort(Protocol):
    """Resolves the vision model, or raises the reason there is none."""

    def require(self, vision: VisionSpec | None) -> DescriberPort: ...
