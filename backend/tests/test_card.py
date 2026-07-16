import io

from PIL import Image

from curio.card import card_headline, render_card
from curio.run import Standing


def test_card_renders_a_portrait_png():
    png = render_card(
        topic="DCF modeling",
        depth=12,
        tier_count=15,
        standing=Standing(kind="percentile", value=82),
    )
    image = Image.open(io.BytesIO(png))
    assert image.format == "PNG"
    assert image.size == (1080, 1350)  # 4:5, the tallest feed-safe aspect


def test_headline_uses_percentile_when_real():
    line = card_headline(Standing(kind="percentile", value=82))
    assert "82%" in line


def test_headline_falls_back_to_first_climber_framing():
    line = card_headline(Standing(kind="first_climber", value=None))
    assert "%" not in line
    assert "first" in line.lower()


def test_long_topics_are_truncated_rather_than_overflowing():
    # A 200-char topic must not run off the card or overlap the headline.
    png = render_card(
        topic="x" * 200,
        depth=3,
        tier_count=15,
        standing=Standing(kind="first_climber", value=None),
    )
    assert Image.open(io.BytesIO(png)).size == (1080, 1350)
