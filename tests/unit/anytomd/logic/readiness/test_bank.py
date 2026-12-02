"""ReadinessBank: every member renders from its own fields and says what it means."""

from string import Formatter

import pytest

from anytomd.logic.readiness.bank import ReadinessBank


@pytest.mark.parametrize("gap", list(ReadinessBank), ids=[gap.name for gap in ReadinessBank])
async def test_bank_member_renders_whole(gap: ReadinessBank) -> None:
    fields = {name: "x" for _, name, _, _ in Formatter().parse(gap.template) if name}
    rendered = gap.render(**fields)
    assert "{" not in rendered
    assert gap.description
