"""The business's vocabulary: the formats conversion knows, and the route each one takes."""

from enum import StrEnum, auto
from types import MappingProxyType
from typing import Final

PDF: Final = "pdf"
DESCRIPTION_LABEL: Final = "Image description: "

IMAGE_MIMES: Final = MappingProxyType(
    {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "gif": "image/gif",
        "webp": "image/webp",
        "bmp": "image/bmp",
        "tiff": "image/tiff",
        "tif": "image/tiff",
        "svg": "image/svg+xml",
        "heic": "image/heic",
        "heif": "image/heif",
        "avif": "image/avif",
    }
)


class Route(StrEnum):
    """Where a format is converted: the engine, the image rule or the PDF reader."""

    NATIVE = auto()
    IMAGE = auto()
    PDF = auto()


### Every format that is not listed here is the engine's.
ROUTES: Final = MappingProxyType({PDF: Route.PDF} | dict.fromkeys(IMAGE_MIMES, Route.IMAGE))
