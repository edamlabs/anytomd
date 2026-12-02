"""Detection: whole-content detection for paths and bytes."""

from collections.abc import Callable
from pathlib import Path

from anytomd.logic.detection.detection import Detection
from anytomd.providers.adapters.document.convert.native import NativeConvertAdapter


async def test_detection_path_uses_its_name(path_of: Callable[[str], Path], native: NativeConvertAdapter) -> None:
    assert Detection(native).run(path_of("script.py"), None) == "py"


async def test_detection_name_overrides_the_path(path_of: Callable[[str], Path], native: NativeConvertAdapter) -> None:
    assert Detection(native).run(path_of("notes.txt"), "notes.csv") == "csv"


async def test_detection_arun(raw: Callable[[str], bytes], native: NativeConvertAdapter) -> None:
    assert await Detection(native).arun(raw("book.xlsx"), None) == "xlsx"
