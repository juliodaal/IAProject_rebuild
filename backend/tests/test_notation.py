import pytest

from app.engine.notation import parse_notation, to_notation


def test_corners():
    assert to_notation((0, 0)) == "A1"
    assert to_notation((9, 9)) == "J10"
    assert to_notation((0, 9)) == "J1"
    assert to_notation((9, 0)) == "A10"


def test_round_trip_every_cell():
    for r in range(10):
        for c in range(10):
            assert parse_notation(to_notation((r, c))) == (r, c)


def test_parse_is_case_and_space_insensitive():
    assert parse_notation(" g2 ") == (1, 6)


@pytest.mark.parametrize("bad", ["", "K1", "A0", "A11", "5A", "AA", "G", "G2X"])
def test_parse_rejects_invalid(bad):
    with pytest.raises(ValueError):
        parse_notation(bad)
