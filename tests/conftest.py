"""Session fixtures shared across the suite."""

import asyncio
import contextlib
import io
import itertools
import sys
import zipfile
from collections.abc import Awaitable, Callable, Iterator, Mapping
from pathlib import Path
from types import TracebackType
from typing import Final, NamedTuple, Self

import pytest

from anytomd.engines.registry import RegistryEngine
from anytomd.infra.config.vision import VisionSettings
from anytomd.models.shared.specs import VisionSpec
from anytomd.providers.adapters.document.convert.native import NativeConvertAdapter
from anytomd.providers.adapters.document.ocr.oar import OarOcrAdapter

RESOURCES: Final = Path(__file__).parent / "resources"

type PathOf = Callable[[str], Path]
type RawOf = Callable[[str], bytes]
type Uninstall = Callable[[str], None]


class Finished(NamedTuple):
    """What a spawned process left: its exit code and what it wrote."""

    returncode: int
    stdout: str
    stderr: str


type Spawn = Callable[[list[str], Mapping[str, str] | None], Awaitable[Finished]]

REL_NS: Final = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS: Final = "http://schemas.openxmlformats.org/package/2006/content-types"
DOC_NS: Final = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL_OFFICE: Final = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def docx_with_images(count: int, descr: str = "", image: bytes | None = None) -> bytes:
    """DOCX archive with `count` embedded images awaiting description."""
    drawings = "\n".join(
        f"""<w:p><w:r><w:drawing><wp:inline><wp:docPr descr="{descr}"/>
      <a:graphic><a:graphicData><pic:pic><pic:blipFill>
        <a:blip r:embed="rId{index + 2}"/>
      </pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"""
        for index in range(count)
    )
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="{DOC_NS}" xmlns:r="{REL_OFFICE}"
    xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
    xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
    xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
  <w:body>
    <w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Image Gallery</w:t></w:r></w:p>
    {drawings}
  </w:body>
</w:document>"""
    rels = "".join(
        f'<Relationship Id="rId{index + 2}" Type="{REL_OFFICE}/image" Target="media/image{index + 1}.png"/>'
        for index in range(count)
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            f"""<?xml version="1.0"?><Types xmlns="{CT_NS}">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>""",
        )
        archive.writestr(
            "_rels/.rels",
            f"""<?xml version="1.0"?><Relationships xmlns="{REL_NS}">
<Relationship Id="rId1" Type="{REL_OFFICE}/officeDocument" Target="word/document.xml"/></Relationships>""",
        )
        archive.writestr(
            "word/_rels/document.xml.rels",
            f"""<?xml version="1.0"?><Relationships xmlns="{REL_NS}">{rels}</Relationships>""",
        )
        archive.writestr("word/document.xml", body)
        archive.writestr("word/media/placeholder.png", b"\x89PNG\r\n\x1a\n" + bytes(60))
        for index in range(count):
            archive.writestr(f"word/media/image{index + 1}.png", image or _PNG)
    return buffer.getvalue()


_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000020000000200802000000fc18ed"
    "a30000002a4944415478da63b823274753c4306ac1a805a3168c5a306ac1a805"
    "a3168c5a306ac1a805a3160c150b009236603df43ffd0b0000000049454e44ae"
    "426082"
)


def text_pdf(text: str) -> bytes:
    """One-page PDF carrying `text` in its text layer, with a valid xref table."""
    stream = f"BT /F1 24 Tf 72 700 Td ({text}) Tj ET".encode()
    bodies = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    header = b"%PDF-1.4\n"
    objects = [f"{number} 0 obj\n".encode() + body + b"\nendobj\n" for number, body in enumerate(bodies, start=1)]
    offsets = list(itertools.accumulate((len(obj) for obj in objects[:-1]), initial=len(header)))
    xref = len(header) + sum(map(len, objects))
    table = f"xref\n0 {len(bodies) + 1}\n0000000000 65535 f \n".encode() + b"".join(
        f"{offset:010d} 00000 n \n".encode() for offset in offsets
    )
    trailer = f"trailer\n<< /Size {len(bodies) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return header + b"".join(objects) + table + trailer


@pytest.fixture(scope="session")
def gallery_docx() -> bytes:
    """DOCX with three describable images."""
    return docx_with_images(3)


@pytest.fixture(scope="session")
def single_image_docx() -> bytes:
    """DOCX with one describable image."""
    return docx_with_images(1)


class FakeVision:
    """A vision backend that answers from a script and records every image it was shown."""

    def __init__(self, answer: str = "A red square", error: Exception | None = None, concurrency: int = 4) -> None:
        self.answer = answer
        self.error = error
        self.concurrency = concurrency
        self.calls: list[tuple[bytes, str]] = []
        self.live = 0
        self.peak = 0
        self.closed: list[str] = []
        self.rendezvous = 0
        self.met = asyncio.Event()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None:
        self.closed.append("sync")

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None:
        self.closed.append("async")

    def describe(self, image: bytes, mime_type: str) -> str:
        self.calls.append((image, mime_type))
        match self.error:
            case Exception() as error:
                raise error
        return self.answer

    async def adescribe(self, image: bytes, mime_type: str) -> str:
        ### With `rendezvous` set, each call waits (at most 2 s) until that many are in flight: overlap proven, not timed.
        self.live += 1
        self.peak = max(self.peak, self.live)
        _ = self.live >= self.rendezvous and self.met.set()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self.met.wait(), 2)
        self.live -= 1
        return self.describe(image, mime_type)


@pytest.fixture
def fake_vision(monkeypatch: pytest.MonkeyPatch) -> FakeVision:
    """The vision fallback wired to a scripted backend, OCR left as installed."""
    vision = FakeVision()
    monkeypatch.setattr(RegistryEngine, "describer", lambda self, spec: vision)
    monkeypatch.setattr(RegistryEngine, "require", lambda self, spec: vision)
    return vision


@pytest.fixture(autouse=True)
def _isolate_engines(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> Iterator[None]:
    ### Unit determinism: no unit loads the real ONNX engine (auto falls to liteparse), and both caches are class-wide.
    if request.node.get_closest_marker("integration") is None and request.node.get_closest_marker("ocr") is None:
        monkeypatch.setattr(OarOcrAdapter, "available", False)
    RegistryEngine._common_liteparse.cache_clear()
    RegistryEngine._common_oar.cache_clear()
    yield
    RegistryEngine._common_liteparse.cache_clear()
    RegistryEngine._common_oar.cache_clear()


@pytest.fixture
def spawn() -> Spawn:
    """Runs a command to completion without blocking the loop."""

    async def _spawn(command: list[str], env: Mapping[str, str] | None = None) -> Finished:
        process = await asyncio.create_subprocess_exec(
            *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, env=env
        )
        out, err = await process.communicate()
        return Finished(process.returncode or 0, out.decode(), err.decode())

    return _spawn


@pytest.fixture
def native() -> NativeConvertAdapter:
    """The compiled engine's adapter."""
    return NativeConvertAdapter()


@pytest.fixture
def registry() -> RegistryEngine:
    """The engine that resolves the optional providers."""
    return RegistryEngine()


@pytest.fixture
def missing_extra(monkeypatch: pytest.MonkeyPatch) -> Uninstall:
    """Uninstaller: makes a third-party library of an extra unimportable for one test."""

    def _remove(library: str) -> None:
        monkeypatch.setitem(sys.modules, library, None)
        _ = [
            monkeypatch.delitem(sys.modules, module, raising=False)
            for module in (
                "anytomd.providers.adapters.document.parse.liteparse",
                "anytomd.providers.drivers.model.vision.openai",
                "anytomd.infra.config.vision",
            )
        ]

    return _remove


@pytest.fixture(scope="session")
def vision_spec() -> VisionSpec:
    """The real vision model from ANYTOMD_VISION_*; an unset one is a broken environment, so it fails."""
    spec = VisionSettings().spec()
    assert spec is not None, "no vision model configured: set ANYTOMD_VISION_MODEL"
    return spec


@pytest.fixture(scope="session")
def resources() -> Path:
    """Root of the fixture tree."""
    return RESOURCES


@pytest.fixture(scope="session")
def path_of(resources: Path) -> PathOf:
    """Resolver returning the Path of a uniquely named fixture by filename."""

    def _resolve(filename: str) -> Path:
        found = list(resources.rglob(filename))
        assert len(found) == 1, f"{filename!r} is not unique in the resource tree"
        return found[0]

    return _resolve


@pytest.fixture(scope="session")
def raw(path_of: PathOf) -> RawOf:
    """Reader returning the bytes of a uniquely named fixture by filename."""

    def _read(filename: str) -> bytes:
        return path_of(filename).read_bytes()

    return _read
