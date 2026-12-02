"""The text an image yielded, read by the OCR ports, their providers and the image rule.

Serves 2 entities: logic, providers/adapters.
"""

from typing import NamedTuple

from anytomd.models.shared.warnings import DocumentWarning


class Recognition(NamedTuple):
    """The text an image yielded, plus the recoverable problem met reading it, if any."""

    text: str
    warning: DocumentWarning | None = None
