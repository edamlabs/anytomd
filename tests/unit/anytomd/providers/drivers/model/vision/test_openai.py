"""OpenaiVisionDriver: the chat/completions wire, one-line answers, failures as DescriptionError, scoped clients."""

from typing import NamedTuple

import openai
import pytest
from openai.types.chat import ChatCompletionMessageParam

from anytomd.infra.errors import DescriptionError
from anytomd.models.shared.specs import VisionSpec
from anytomd.providers.drivers.model.vision.openai import OpenaiVisionDriver

SPEC = VisionSpec(model="vision-1", prompt="Describe.", max_tokens=64, concurrency=3)


class Sent(NamedTuple):
    model: str
    max_tokens: int
    messages: list[ChatCompletionMessageParam]


class FakeMessage:
    def __init__(self, content: str | None) -> None:
        self.content = content


class FakeChoice:
    def __init__(self, content: str | None) -> None:
        self.message = FakeMessage(content)


class FakeCompletion:
    def __init__(self, content: str | None) -> None:
        self.choices = [FakeChoice(content)]


class FakeCompletions:
    def __init__(self, content: str | None = "A cat\n\non a chair ", error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.calls: list[Sent] = []

    def create(self, *, model: str, max_tokens: int, messages: list[ChatCompletionMessageParam]) -> FakeCompletion:
        self.calls.append(Sent(model, max_tokens, messages))
        match self.error:
            case Exception() as error:
                raise error
        return FakeCompletion(self.content)


class FakeAsyncCompletions:
    def __init__(self, content: str | None = "A cat\n\non a chair ", error: Exception | None = None) -> None:
        self.scripted = FakeCompletions(content, error)

    async def create(
        self, *, model: str, max_tokens: int, messages: list[ChatCompletionMessageParam]
    ) -> FakeCompletion:
        return self.scripted.create(model=model, max_tokens=max_tokens, messages=messages)


class FakeModels:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    async def list(self) -> list[str]:
        match self.error:
            case Exception() as error:
                raise error
        return []


class FakeChat:
    def __init__(self, completions: FakeCompletions | FakeAsyncCompletions) -> None:
        self.completions = completions


class FakeClient(openai.OpenAI):
    """A real client whose wire is a scripted double: the typed surface stays the library's."""

    def __init__(self, completions: FakeCompletions | FakeAsyncCompletions) -> None:
        super().__init__(api_key="k")
        self.__dict__["chat"] = FakeChat(completions)


class FakeAsyncClient(openai.AsyncOpenAI):
    """The async twin: its chat and its model list are scripted."""

    def __init__(self, completions: FakeCompletions | FakeAsyncCompletions, models: FakeModels | None = None) -> None:
        super().__init__(api_key="k")
        self.__dict__["chat"] = FakeChat(completions)
        self.__dict__["models"] = models or FakeModels()


def driver_over(
    completions: FakeCompletions | FakeAsyncCompletions, models: FakeModels | None = None
) -> OpenaiVisionDriver:
    return OpenaiVisionDriver(SPEC, client=FakeClient(completions), aclient=FakeAsyncClient(completions, models))


async def test_openai_describe_sends_prompt_and_data_uri() -> None:
    completions = FakeCompletions()
    backend = driver_over(completions)
    assert backend.describe(b"raw", "image/png") == "A cat on a chair"
    sent = completions.calls[0]
    assert (sent.model, sent.max_tokens) == ("vision-1", 64)
    assert sent.messages == [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Describe."},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,cmF3"}},
            ],
        }
    ]


async def test_openai_describe_silent_answer_is_empty() -> None:
    completions = FakeCompletions(content=None)
    backend = driver_over(completions)
    assert backend.describe(b"raw", "image/png") == ""


async def test_openai_describe_failure_is_a_description_error() -> None:
    completions = FakeCompletions(error=openai.ContentFilterFinishReasonError())
    backend = driver_over(completions)
    with pytest.raises(DescriptionError, match="vision-1"):
        backend.describe(b"raw", "image/png")


async def test_openai_adescribe() -> None:
    completions = FakeAsyncCompletions()
    backend = driver_over(completions)
    assert await backend.adescribe(b"raw", "image/jpeg") == "A cat on a chair"


async def test_openai_adescribe_failure() -> None:
    completions = FakeAsyncCompletions(error=openai.ContentFilterFinishReasonError())
    backend = driver_over(completions)
    with pytest.raises(DescriptionError):
        await backend.adescribe(b"raw", "image/png")


async def test_openai_scopes_close_their_clients() -> None:
    backend = OpenaiVisionDriver(SPEC, client=openai.OpenAI(api_key="k"), aclient=openai.AsyncOpenAI(api_key="k"))
    with backend as entered:
        assert entered is backend
    async with backend as aentered:
        assert aentered is backend
    assert backend.concurrency == 3


async def test_openai_builds_real_clients_from_the_spec() -> None:
    async with OpenaiVisionDriver(VisionSpec(model="m", base_url="http://localhost:1/v1", api_key="k")) as backend:
        assert backend.concurrency == 4
    backend._client.close()


async def test_openai_health_asks_the_provider() -> None:
    assert await driver_over(FakeCompletions()).health() is True


async def test_openai_health_failure_is_a_description_error() -> None:
    driver = driver_over(FakeCompletions(), FakeModels(openai.OpenAIError("refused")))
    with pytest.raises(DescriptionError, match="vision-1"):
        await driver.health()
