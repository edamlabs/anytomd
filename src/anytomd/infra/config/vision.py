"""Vision model settings from the environment (`ANYTOMD_VISION_*`); needs the `vlm` extra."""

from pydantic_settings import BaseSettings, SettingsConfigDict

from anytomd.models.shared.specs import VisionSpec


class VisionSettings(BaseSettings):
    """`ANYTOMD_VISION_MODEL` switches the vision fallback on; the rest refines it."""

    model_config = SettingsConfigDict(env_prefix="ANYTOMD_VISION_")

    MODEL: str | None = None
    BASE_URL: str | None = None
    API_KEY: str | None = None
    PROMPT: str | None = None
    MAX_TOKENS: int | None = None
    CONCURRENCY: int | None = None

    def spec(self) -> VisionSpec | None:
        """The configured model as a spec, or None when no model is set."""
        overrides = {
            key.lower(): value for key, value in self.model_dump(exclude={"MODEL"}).items() if value is not None
        }
        return VisionSpec(model=self.MODEL, **overrides) if self.MODEL else None
