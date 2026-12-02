"""VisionSettings: ANYTOMD_VISION_* to a VisionSpec, None without a model."""

import pytest

from anytomd.infra.config.vision import VisionSettings
from anytomd.models.shared.specs import VisionSpec


async def test_vision_without_model_is_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ANYTOMD_VISION_MODEL", raising=False)
    assert VisionSettings().spec() is None


async def test_vision_spec_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANYTOMD_VISION_MODEL", "qwen")
    monkeypatch.setenv("ANYTOMD_VISION_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("ANYTOMD_VISION_MAX_TOKENS", "32")
    assert VisionSettings().spec() == VisionSpec(model="qwen", base_url="https://example.test/v1", max_tokens=32)
