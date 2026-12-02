"""OarOcrAdapter: the spec reaches the native engine, a read returns text, a failure warns instead of passing for blank."""

import pytest

from anytomd import _native
from anytomd.models.shared.specs import OcrSpec
from anytomd.providers.adapters.document.ocr.oar import OarOcrAdapter


class FakeOarEngine:
    """A scripted native engine: no ONNX session in a unit."""

    def __init__(
        self, *, size: str, script: str, columns: bool, model_dir: str | None, threads: int | None, pool: int
    ) -> None:
        self.args = (size, script, columns, model_dir, threads, pool)
        self.text: str = "Rust lee"
        self.confidence: float | None = 0.91
        self.error: Exception | None = None

    def recognize(self, image: bytes) -> tuple[str, float | None]:
        match self.error:
            case Exception() as error:
                raise error
        return self.text, self.confidence


def engine_of(adapter: OarOcrAdapter) -> FakeOarEngine:
    """The scripted engine behind an adapter; anything else would mean the patch did not take."""
    engine = adapter._engine
    assert isinstance(engine, FakeOarEngine)
    return engine


@pytest.fixture(autouse=True)
def _scripted_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_native, "OarEngine", FakeOarEngine, raising=False)


@pytest.fixture
def backend() -> OarOcrAdapter:
    return OarOcrAdapter(OcrSpec(backend="oar", size="small", columns=True), model_dir="/models")


async def test_oar_spec_reaches_the_engine() -> None:
    adapter = OarOcrAdapter(OcrSpec(backend="oar", size="small", columns=True, threads=2), model_dir="/models")
    assert engine_of(adapter).args == ("small", "latin", True, "/models", 2, 1)


async def test_oar_tiny_engines_are_pooled() -> None:
    assert engine_of(OarOcrAdapter(OcrSpec(backend="oar"))).args == ("tiny", "latin", True, None, None, 4)


async def test_oar_recognize_text(backend: OarOcrAdapter) -> None:
    recognition = backend.recognize(b"scan")
    assert (recognition.text, recognition.warning) == ("Rust lee", None)


async def test_oar_recognize_silence_is_a_read(backend: OarOcrAdapter) -> None:
    engine = engine_of(backend)
    engine.text, engine.confidence = "", None
    recognition = backend.recognize(b"blank")
    assert (recognition.text, recognition.warning) == ("", None)


async def test_oar_recognize_failure_warns(backend: OarOcrAdapter) -> None:
    engine_of(backend).error = RuntimeError("model file corrupt")
    recognition = backend.recognize(b"scan")
    warning = recognition.warning
    assert warning is not None
    assert (recognition.text, warning.code, warning.location) == ("", "ocr_failed", "image")
    assert "corrupt" in warning.message


async def test_oar_arecognize(backend: OarOcrAdapter) -> None:
    assert (await backend.arecognize(b"scan")).text == "Rust lee"


async def test_oar_arecognize_failure_warns(backend: OarOcrAdapter) -> None:
    engine_of(backend).error = ValueError("image could not be decoded")
    warning = (await backend.arecognize(b"junk")).warning
    assert warning is not None
    assert warning.code == "ocr_failed"


async def test_oar_script_follows_the_first_language() -> None:
    assert engine_of(OarOcrAdapter(OcrSpec(backend="oar", language="rus+eng"))).args[1] == "cyrillic"


async def test_oar_small_reads_a_language_without_embedded_script() -> None:
    adapter = OarOcrAdapter(OcrSpec(backend="oar", language="chi_sim", size="small"), model_dir="/models")
    assert engine_of(adapter).args[:2] == ("small", "latin")


async def test_oar_tiny_without_script_names_the_way_out() -> None:
    with pytest.raises(ValueError, match=r"no embedded oar recognizer reads 'chi_sim'.*size 'small'"):
        OarOcrAdapter(OcrSpec(backend="oar", language="chi_sim"))


async def test_oar_lifecycle(backend: OarOcrAdapter) -> None:
    async with backend as opened:
        assert await opened.health() is True
