"""liteparse: local OCR for images and the PDF reader. Imported only when the `ocr` or `pdf` extra is installed."""

from types import TracebackType
from typing import ClassVar, Self

import liteparse

from anytomd.infra.errors import MalformedDocumentError
from anytomd.infra.logger import logger
from anytomd.models.providers.base import Isolation, Locality, ProviderSpec, Workload
from anytomd.models.shared.documents import Document
from anytomd.models.shared.recognition import Recognition
from anytomd.models.shared.specs import OcrSpec
from anytomd.models.shared.warnings import DocumentWarning
from anytomd.ports.providers.document import ParsePort


class LiteparseParseAdapter(ParsePort):
    """One OCR engine and one PDF engine, both in-process, built from one `OcrSpec`."""

    __slots__ = ("_ocr", "_pdf")

    spec: ClassVar[ProviderSpec] = ProviderSpec(
        name="liteparse", locality=Locality.EMBEDDED, workload=Workload.CPU_BOUND, isolation=Isolation.THREAD
    )

    ##### PRIVATE #####

    @staticmethod
    def _common_kwargs(spec: OcrSpec) -> dict:
        return {
            "ocr_language": spec.language,
            "dpi": float(spec.dpi),
            "skip_diagonal_text": spec.skip_diagonal_text,
            "quiet": True,
            **({"tessdata_path": spec.tessdata_path} if spec.tessdata_path is not None else {}),
            **({"ocr_backend": spec.backend} if spec.backend in ("tesseract", "ocria-nano") else {}),
        }

    @staticmethod
    def _common_text(result: liteparse.ParseResult) -> str:
        return result.pages[0].text.strip() if result.pages else ""

    @staticmethod
    def _common_document(result: liteparse.ParseResult) -> Document:
        return Document(
            markdown="\n\n".join(page.markdown for page in result.pages),
            text="\n\n".join(page.text for page in result.pages),
            pages=result.num_pages,
            warnings=tuple(
                DocumentWarning("skipped_element", f"page {error.page_num}: {error.message}", f"page {error.page_num}")
                for error in result.page_errors
            ),
        )

    @staticmethod
    def _common_refusal(error: liteparse.ParseError) -> MalformedDocumentError:
        return MalformedDocumentError(f"PDF could not be read: {error}")

    ############################################################

    ##### PUBLIC #####

    def __init__(self, spec: OcrSpec, *, pdf_ocr: bool = True) -> None:
        common = self._common_kwargs(spec)
        self._ocr = liteparse.LiteParse(ocr_enabled=True, output_format="json", **common)
        self._pdf = liteparse.LiteParse(ocr_enabled=pdf_ocr, output_format="markdown", **common)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: type[BaseException] | BaseException | TracebackType | None) -> None:
        return None

    async def health(self) -> bool:
        """Always ready: the work happens in this process and holds nothing open."""
        return True

    def recognize(self, image: bytes) -> Recognition:
        """The image's text, or `""` when it holds none; a warning when reading itself failed."""
        try:
            return Recognition(self._common_text(self._ocr.parse(image)))
        except liteparse.ParseError as error:
            logger.debug("ocr could not read the image: %s", error)
            return Recognition("", DocumentWarning("ocr_failed", str(error), "image"))

    async def arecognize(self, image: bytes) -> Recognition:
        """`recognize`, off the event loop."""
        try:
            return Recognition(self._common_text(await self._ocr.aparse(image)))
        except liteparse.ParseError as error:
            logger.debug("ocr could not read the image: %s", error)
            return Recognition("", DocumentWarning("ocr_failed", str(error), "image"))

    def read(self, source: str | bytes) -> Document:
        """A PDF, every page in reading order."""
        try:
            return self._common_document(self._pdf.parse(source))
        except liteparse.ParseError as error:
            raise self._common_refusal(error) from error

    async def aread(self, source: str | bytes) -> Document:
        """`read`, off the event loop."""
        try:
            return self._common_document(await self._pdf.aparse(source))
        except liteparse.ParseError as error:
            raise self._common_refusal(error) from error
