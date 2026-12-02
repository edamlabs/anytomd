"""The ports: every backend satisfies its protocol (checked statically by ty, exercised here)."""

from typing import TYPE_CHECKING

from anytomd.models.shared.specs import OcrSpec, VisionSpec
from anytomd.providers.adapters.document.parse.liteparse import LiteparseParseAdapter
from anytomd.providers.drivers.model.vision.openai import OpenaiVisionDriver
from tests.conftest import RawOf, text_pdf

if TYPE_CHECKING:
    from anytomd.ports.providers.document import ReaderPort, RecognizerPort
    from anytomd.ports.providers.model import DescriberPort


async def test_document_liteparse_is_recognizer_and_reader(raw: RawOf) -> None:
    recognizer: RecognizerPort = LiteparseParseAdapter(OcrSpec())
    reader: ReaderPort = LiteparseParseAdapter(OcrSpec(), pdf_ocr=False)
    assert recognizer.recognize(raw("shot.png")).text == ""
    assert reader.read(text_pdf("Port")).pages == 1


async def test_document_openai_is_describer() -> None:
    with OpenaiVisionDriver(VisionSpec(model="m", api_key="k")) as backend:
        describer: DescriberPort = backend
        assert describer.concurrency == 4
    await backend._aclient.close()
