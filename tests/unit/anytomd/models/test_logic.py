"""The business vocabulary: every image extension maps to an image MIME type; three routes."""

from anytomd.models.logic import DESCRIPTION_LABEL, IMAGE_MIMES, PDF, Route


async def test_logic_images_are_image_mimes() -> None:
    assert all(mime.startswith("image/") for mime in IMAGE_MIMES.values())
    assert PDF not in IMAGE_MIMES
    assert DESCRIPTION_LABEL == "Image description: "


async def test_logic_routes_members() -> None:
    assert [route.value for route in Route] == ["native", "image", "pdf"]
