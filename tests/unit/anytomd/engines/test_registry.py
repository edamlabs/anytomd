"""RegistryEngine: optional backends resolve when installed, vanish cleanly when not, one engine per spec."""

import pytest

from anytomd.engines.registry import RegistryEngine
from anytomd.infra.errors import DescriptionError, MissingExtraError
from anytomd.models.shared.specs import OcrSpec, VisionSpec
from tests.conftest import Uninstall


async def test_registry_recognizer_installed(registry: RegistryEngine) -> None:
    assert registry.recognizer(OcrSpec()) is not None


async def test_registry_recognizer_off(registry: RegistryEngine) -> None:
    assert registry.recognizer(None) is None


async def test_registry_recognizer_missing(registry: RegistryEngine, missing_extra: Uninstall) -> None:
    missing_extra("liteparse")
    assert registry.recognizer(OcrSpec()) is None


async def test_registry_reader_missing(registry: RegistryEngine, missing_extra: Uninstall) -> None:
    missing_extra("liteparse")
    with pytest.raises(MissingExtraError, match=r"PDF needs the 'pdf' extra"):
        registry.reader(OcrSpec())


async def test_registry_describer_from_spec(registry: RegistryEngine) -> None:
    describer = registry.describer(VisionSpec(model="m", api_key="k"))
    assert describer is not None
    assert describer.concurrency == 4


async def test_registry_describer_from_environment(registry: RegistryEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANYTOMD_VISION_MODEL", "env-model")
    monkeypatch.setenv("ANYTOMD_VISION_API_KEY", "k")
    monkeypatch.setenv("ANYTOMD_VISION_CONCURRENCY", "2")
    describer = registry.describer(None)
    assert describer is not None
    assert describer.concurrency == 2


async def test_registry_describer_unconfigured(registry: RegistryEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANYTOMD_VISION_MODEL", raising=False)
    assert registry.describer(None) is None


async def test_registry_describer_missing(registry: RegistryEngine, missing_extra: Uninstall) -> None:
    missing_extra("openai")
    assert registry.describer(VisionSpec(model="m")) is None


async def test_registry_require_unconfigured(registry: RegistryEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANYTOMD_VISION_MODEL", raising=False)
    with pytest.raises(DescriptionError, match="ANYTOMD_VISION_MODEL"):
        registry.require(None)


async def test_registry_require_missing(registry: RegistryEngine, missing_extra: Uninstall) -> None:
    missing_extra("openai")
    with pytest.raises(MissingExtraError, match="vlm"):
        registry.require(None)


async def test_registry_settings_missing_falls_back_to_the_spec(
    registry: RegistryEngine, missing_extra: Uninstall
) -> None:
    missing_extra("pydantic_settings")
    assert registry.describer(None) is None


async def test_registry_unrelated_import_errors_propagate(
    registry: RegistryEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(path: str):
        msg = "No module named 'typo'"
        raise ModuleNotFoundError(msg, name="typo")

    monkeypatch.setattr("importlib.import_module", broken)
    with pytest.raises(ModuleNotFoundError, match="typo"):
        registry.recognizer(OcrSpec())


##### P-04 · BACKEND CHOICE #####


class StandInOarAdapter:
    """A stand-in oar backend on a wheel that carries the engine."""

    available = True

    def __init__(self, spec: OcrSpec, model_dir: str | None = None) -> None:
        self.spec, self.model_dir = spec, model_dir


@pytest.fixture
def oar_installed(monkeypatch: pytest.MonkeyPatch) -> type[StandInOarAdapter]:
    monkeypatch.setattr("anytomd.providers.adapters.document.ocr.oar.OarOcrAdapter", StandInOarAdapter)
    return StandInOarAdapter


async def test_registry_auto_prefers_oar_when_built(
    registry: RegistryEngine, oar_installed: type[StandInOarAdapter]
) -> None:
    assert isinstance(registry.recognizer(OcrSpec()), oar_installed)


async def test_registry_auto_skips_oar_for_a_script_it_cannot_read(
    registry: RegistryEngine, oar_installed: type[StandInOarAdapter]
) -> None:
    assert type(registry.recognizer(OcrSpec(language="chi_sim"))).__name__ == "LiteparseParseAdapter"


async def test_registry_oar_takes_the_model_dir_from_env(
    registry: RegistryEngine, oar_installed: type[StandInOarAdapter], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANYTOMD_OCR_MODEL_DIR", "/models")
    recognizer = registry.recognizer(OcrSpec(backend="oar"))
    assert isinstance(recognizer, StandInOarAdapter)
    assert recognizer.model_dir == "/models"


async def test_registry_auto_falls_back_to_liteparse_without_the_engine(registry: RegistryEngine) -> None:
    assert type(registry.recognizer(OcrSpec())).__name__ == "LiteparseParseAdapter"


async def test_registry_oar_without_the_engine_names_the_platform(registry: RegistryEngine) -> None:
    with pytest.raises(ValueError, match="not built for this platform"):
        registry.recognizer(OcrSpec(backend="oar"))


async def test_registry_named_backends_take_liteparse(registry: RegistryEngine) -> None:
    for backend in ("tesseract", "ocria-nano"):
        assert type(registry.recognizer(OcrSpec(backend=backend))).__name__ == "LiteparseParseAdapter"


##### P-05 · ONE ENGINE PER SPEC #####


async def test_registry_engine_cached_per_spec(registry: RegistryEngine) -> None:
    spec = OcrSpec(language="spa")
    assert registry.recognizer(spec) is registry.recognizer(OcrSpec(language="spa"))
    assert registry.recognizer(spec) is not registry.recognizer(OcrSpec(language="fra"))
    ### One instance, both ports.
    assert registry.reader(spec) is registry.recognizer(spec)


async def test_registry_engine_cache_capped(registry: RegistryEngine) -> None:
    for language in ("aa", "ab", "ac", "ad", "ae", "af", "ag", "ah", "ai"):
        registry.recognizer(OcrSpec(language=language))
    assert RegistryEngine._common_liteparse.cache_info().currsize == 8
