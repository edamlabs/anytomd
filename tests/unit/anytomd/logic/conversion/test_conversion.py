"""Conversion: each format to its route."""

import pytest

from anytomd.engines.registry import RegistryEngine
from anytomd.logic.conversion.conversion import Conversion
from anytomd.logic.sources.sources import InputSource
from anytomd.models.logic import Route
from anytomd.models.shared.specs import ConversionSpec
from anytomd.providers.adapters.document.convert.native import NativeConvertAdapter


@pytest.mark.parametrize(
    ("format", "route"),
    [("pdf", Route.PDF), ("png", Route.IMAGE), ("jpeg", Route.IMAGE), ("docx", Route.NATIVE), ("", Route.NATIVE)],
    ids=["pdf", "png", "jpeg", "docx", "unknown"],
)
async def test_conversion_route(
    format: str, route: Route, native: NativeConvertAdapter, registry: RegistryEngine
) -> None:
    assert Conversion(ConversionSpec(), native, registry)._common_route(InputSource(None, b"x", format)) is route
