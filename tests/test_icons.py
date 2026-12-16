"""Tests for in-memory icon generation."""

import pytest

from ssh_key_tray.icons import make_icon_image


def test_default_icon_size_and_mode():
    image = make_icon_image()
    assert image.size == (64, 64)
    assert image.mode == "RGBA"


def test_custom_icon_size():
    assert make_icon_image(32).size == (32, 32)


def test_icon_is_not_blank():
    image = make_icon_image()
    assert image.getbbox() is not None


def test_invalid_size_raises():
    with pytest.raises(ValueError):
        make_icon_image(0)
