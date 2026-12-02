"""Description: images only, labeled exactly as the convert fallback."""

import pytest

from anytomd.engines.registry import RegistryEngine
from anytomd.infra.errors import UnknownFormatError
from anytomd.logic.description.description import Description
from anytomd.logic.sources.sources import InputSource
from tests.conftest import FakeVision


async def test_description_refuses_non_images(registry: RegistryEngine) -> None:
    with pytest.raises(UnknownFormatError, match="'docx'"):
        Description(None, registry).run(InputSource(None, b"x", "docx"))


async def test_description_labels(fake_vision: FakeVision, registry: RegistryEngine) -> None:
    assert (
        Description(None, registry).run(InputSource(None, b"x", "webp")).markdown == "Image description: A red square"
    )
    assert fake_vision.calls[0][1] == "image/webp"
