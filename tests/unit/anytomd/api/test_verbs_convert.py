"""convert: every format, both input shapes, every option, the result and the error contract."""

import errno
import os
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

import anytomd as ad
from anytomd.engines.registry import RegistryEngine
from anytomd.models.shared.recognition import Recognition
from anytomd.models.shared.specs import OcrSpec
from anytomd.models.shared.warnings import DocumentWarning
from tests.conftest import PathOf, RawOf

ENGINE_FORMATS = [
    ("notes.txt", "Plain memo body."),
    ("table.csv", "| Alice | 30 |"),
    ("page.html", "[link](https://example.com)"),
    ("data.xml", "```xml"),
    ("payload.json", "```json"),
    ("kernel.ipynb", "```python"),
    ("script.py", "```python"),
    ("settings.yaml", "port: 8080"),
    ("essay.md", "*emphasis*"),
    ("report.docx", "# Quarterly Report"),
    ("deck.pptx", "## Slide 1"),
    ("book.xlsx", "## Sales"),
]


class _PathLike:
    def __init__(self, target: str) -> None:
        self._target = target

    def __fspath__(self) -> str:
        return self._target


##### FORMATS #####


@pytest.mark.parametrize(("fixture", "marker"), ENGINE_FORMATS, ids=[f for f, _ in ENGINE_FORMATS])
async def test_convert_path_formats(path_of: PathOf, fixture: str, marker: str) -> None:
    assert marker in ad.convert(path_of(fixture)).markdown


@pytest.mark.parametrize(("fixture", "marker"), ENGINE_FORMATS, ids=[f for f, _ in ENGINE_FORMATS])
async def test_convert_bytes_formats(raw: RawOf, fixture: str, marker: str) -> None:
    assert marker in ad.convert(raw(fixture), format=fixture.rsplit(".", 1)[1]).markdown


@pytest.mark.parametrize(
    "fixture",
    [
        "shot.png",
        "snap.jpg",
        "anim.gif",
        "still.webp",
        "pixel.bmp",
        "raster.tiff",
        "scene.heic",
        "cover.avif",
        "vector.svg",
    ],
    ids=["png", "jpg", "gif", "webp", "bmp", "tiff", "heic", "avif", "svg"],
)
async def test_convert_image_without_ocr_is_the_engine_reference(path_of: PathOf, fixture: str) -> None:
    assert ad.convert(path_of(fixture), ocr=False).markdown.startswith("![](image")


##### INPUTS #####


@pytest.mark.parametrize("shape", [str, os.fspath, _PathLike], ids=["str", "fspath", "pathlike"])
async def test_convert_path_shapes(path_of: PathOf, shape: Callable[[str], str | os.PathLike[str]]) -> None:
    assert ad.convert(shape(str(path_of("notes.txt")))).markdown == "Plain memo body.\nSecond line.\n"


async def test_convert_bytearray(raw: RawOf) -> None:
    assert "| Alice | 30 |" in ad.convert(bytearray(raw("table.csv")), format="csv").markdown


@pytest.mark.parametrize("spelling", ["csv", ".csv", "CSV", ".CSV"], ids=["plain", "dot", "upper", "dot-upper"])
async def test_convert_format_is_normalized(raw: RawOf, spelling: str) -> None:
    assert "| Alice | 30 |" in ad.convert(raw("table.csv"), format=spelling).markdown


async def test_convert_format_overrides_the_extension(path_of: PathOf, tmp_path: Path) -> None:
    disguised = tmp_path / "table.txt"
    disguised.write_bytes(path_of("table.csv").read_bytes())
    assert "| Alice | 30 |" in ad.convert(disguised, format="csv").markdown


async def test_convert_detects_office_type_by_content(path_of: PathOf, tmp_path: Path) -> None:
    opaque = tmp_path / "export.dat"
    opaque.write_bytes(path_of("book.xlsx").read_bytes())
    assert "## Sales" in ad.convert(opaque).markdown


@pytest.mark.skipif(sys.platform != "linux", reason="only Linux file systems accept undecodable names")
async def test_convert_undecodable_path(tmp_path: Path) -> None:
    target = tmp_path / os.fsdecode(b"memo-\xff.txt")
    target.write_bytes(b"undecodable name")
    assert ad.convert(target).markdown == "undecodable name"


##### RESULT #####


async def test_convert_document_fields(path_of: PathOf) -> None:
    document = ad.convert(path_of("report.docx"), images=True)
    assert document.title == "Quarterly Report"
    assert "**" not in document.text
    assert "Quarterly Report" in document.text
    assert [name for name, _ in document.images] == ["chart.png"]
    assert document.images[0][1].startswith(b"\x89PNG")
    assert document.warnings == ()
    assert document.pages is None


async def test_convert_document_is_frozen(path_of: PathOf) -> None:
    document = ad.convert(path_of("notes.txt"))
    with pytest.raises(AttributeError):
        document.markdown = "overwrite"  # ty: ignore[invalid-assignment]


async def test_convert_text_is_extracted_not_stripped(raw: RawOf) -> None:
    assert ad.convert(raw("table.csv"), format="csv").text == "Name\tAge\nAlice\t30\nBob\t25\n"


async def test_convert_title_from_html_head(path_of: PathOf) -> None:
    assert ad.convert(path_of("page.html")).title == "Docs Page"


async def test_convert_title_none_without_heading(path_of: PathOf) -> None:
    assert ad.convert(path_of("notes.txt")).title is None


async def test_convert_empty_text() -> None:
    assert ad.convert(b"", format="txt").markdown == ""


##### OPTIONS #####


async def test_convert_images_off_by_default(path_of: PathOf) -> None:
    assert ad.convert(path_of("report.docx")).images == ()


async def test_convert_comments(path_of: PathOf) -> None:
    plain, commented = ad.convert(path_of("report.docx")), ad.convert(path_of("report.docx"), comments=True)
    assert "# Comments" not in plain.markdown
    assert "Verify against ledger." in commented.markdown


async def test_convert_max_image_bytes_drops_extraction(path_of: PathOf) -> None:
    assert ad.convert(path_of("report.docx"), images=True, max_image_bytes=0).images == ()


##### WARNINGS #####


@pytest.mark.parametrize(
    ("payload", "code", "fragment"),
    [
        (b"Caf\xe9 con leche", "unsupported_feature", "windows-1252"),
        ("Bom text".encode("utf-16"), "unsupported_feature", "UTF-16"),
        (b"\xff\xfe\x00", "malformed_segment", "replacement"),
    ],
    ids=["windows-1252", "utf-16", "truncated"],
)
async def test_convert_warnings(payload: bytes, code: str, fragment: str) -> None:
    warning = ad.convert(payload, format="txt").warnings[0]
    assert warning.code == code
    assert fragment in warning.message
    assert warning.location is None


async def test_convert_warning_location(path_of: PathOf) -> None:
    warning = ad.convert(path_of("shot.png"), images=True, ocr=False, max_image_bytes=0).warnings[0]
    assert (warning.code, warning.location) == ("resource_limit_reached", "image.png")


async def test_convert_lenient_parsers_survive_damage(raw: RawOf) -> None:
    assert ad.convert(raw("riddled.docx"), format="docx").markdown == ""
    assert "Revenue grew" in ad.convert(raw("latin.docx"), format="docx").markdown


##### ERRORS #####


@pytest.mark.parametrize(
    ("fixture", "format", "match"),
    [
        ("shredded.docx", "docx", "failed to read ZIP archive: "),
        ("hollow.docx", "docx", "missing word/document.xml"),
        ("slime.xlsx", "xlsx", "failed to read spreadsheet"),
        ("manglednb.ipynb", "ipynb", "invalid JSON"),
        ("mangledjson.json", "json", "malformed document"),
    ],
    ids=["zip", "hollow", "spreadsheet", "notebook", "json"],
)
async def test_convert_broken_documents(raw: RawOf, fixture: str, format: str, match: str) -> None:
    with pytest.raises(ad.MalformedDocumentError, match=match):
        ad.convert(raw(fixture), format=format)


async def test_convert_strict_promotes_warnings() -> None:
    with pytest.raises(ad.MalformedDocumentError, match="strict mode"):
        ad.convert(b"Caf\xe9", format="txt", strict=True)


@pytest.mark.parametrize("format", ["nope", "bin", "exe"], ids=["nope", "bin", "exe"])
async def test_convert_unknown_format(raw: RawOf, format: str) -> None:
    with pytest.raises(ad.UnknownFormatError, match="unsupported format"):
        ad.convert(raw("notes.txt"), format=format)


async def test_convert_bytes_need_a_format() -> None:
    with pytest.raises(ad.UnknownFormatError, match="bytes need a format"):
        ad.convert(b"anything")


async def test_convert_plain_zip_is_unknown(path_of: PathOf) -> None:
    with pytest.raises(ad.UnknownFormatError, match="zip"):
        ad.convert(path_of("alien.zip"))


async def test_convert_unknown_extension(path_of: PathOf) -> None:
    with pytest.raises(ad.UnknownFormatError):
        ad.convert(path_of("mystery.unknown"))


@pytest.mark.parametrize(("source", "format"), [("table.csv", "csv"), ("report.docx", None)], ids=["bytes", "path"])
async def test_convert_input_too_large(raw: RawOf, path_of: PathOf, source: str, format: str | None) -> None:
    given = raw(source) if format else path_of(source)
    with pytest.raises(ad.InputTooLargeError) as caught:
        ad.convert(given, format=format, max_input_bytes=4)
    assert caught.value.size > caught.value.limit == 4


async def test_convert_zip_bomb_guard(raw: RawOf) -> None:
    with pytest.raises(ad.InputTooLargeError) as caught:
        ad.convert(raw("report.docx"), format="docx", max_zip_bytes=100)
    assert caught.value.limit == 100


async def test_convert_missing_file(tmp_path: Path) -> None:
    target = tmp_path / "absent.docx"
    with pytest.raises(FileNotFoundError) as caught:
        ad.convert(target)
    assert caught.value.errno == errno.ENOENT


@pytest.mark.skipif(sys.platform == "win32", reason="Windows reports directories as PermissionError")
async def test_convert_directory(tmp_path: Path) -> None:
    with pytest.raises(IsADirectoryError):
        ad.convert(tmp_path)


async def test_convert_every_failure_is_a_conversion_error(raw: RawOf) -> None:
    with pytest.raises(ad.ConversionError):
        ad.convert(raw("shredded.docx"), format="docx")


##### THE OCR OPTION (P-02, P-09) #####


class _ScriptedRecognizer:
    def __init__(self, text: str, warning: DocumentWarning | None = None) -> None:
        self.recognition = Recognition(text, warning)
        self.images: list[bytes] = []

    def recognize(self, image: bytes) -> Recognition:
        self.images.append(image)
        return self.recognition


type Install = Callable[..., tuple[_ScriptedRecognizer, list[OcrSpec | None]]]


@pytest.fixture
def scripted_ocr(monkeypatch: pytest.MonkeyPatch) -> Install:
    """Swap the recognizer for a scripted one, recording the spec the registry was asked with."""

    def _install(text: str, warning: DocumentWarning | None = None) -> tuple[_ScriptedRecognizer, list]:
        engine, seen = _ScriptedRecognizer(text, warning), []
        monkeypatch.setattr(
            RegistryEngine, "recognizer", lambda self, ocr: (seen.append(ocr), engine if ocr is not None else None)[1]
        )
        return engine, seen

    return _install


async def test_convert_passes_the_spec_through(scripted_ocr: Install, path_of: PathOf) -> None:
    spec = ad.OcrSpec(language="spa", dpi=200)
    engine, seen = scripted_ocr("LETRA")
    document = ad.convert(path_of("shot.png"), ocr=spec)
    assert seen == [spec]
    assert engine.images
    assert "LETRA" in document.markdown


async def test_convert_true_reads_the_environment(
    scripted_ocr: Install, path_of: PathOf, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANYTOMD_OCR_LANGUAGE", "deu")
    _, seen = scripted_ocr("TEXT")
    ad.convert(path_of("shot.png"), ocr=True)
    assert seen[0] is not None
    assert seen[0].language == "deu"


async def test_convert_false_asks_for_no_recognizer(scripted_ocr: Install, path_of: PathOf) -> None:
    _, seen = scripted_ocr("x")
    document = ad.convert(path_of("shot.png"), ocr=False)
    assert seen == [None]
    assert not document.markdown.startswith("x")


async def test_convert_ocr_failure_surfaces_a_warning(scripted_ocr: Install, path_of: PathOf) -> None:
    warning = DocumentWarning("ocr_failed", "traineddata download refused", "image")
    scripted_ocr("", warning)
    codes = [item.code for item in ad.convert(path_of("shot.png")).warnings]
    assert "ocr_failed" in codes


async def test_convert_ocr_success_carries_no_warning(scripted_ocr: Install, path_of: PathOf) -> None:
    scripted_ocr("CLEAN")
    assert "ocr_failed" not in [item.code for item in ad.convert(path_of("shot.png")).warnings]
