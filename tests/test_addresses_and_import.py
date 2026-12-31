from pathlib import Path

import pytest

from rooms import addresses
from rooms.writings import import_dir, strip_attribution
from tests.conftest import seed_world


def test_parse_and_reject() -> None:
    assert addresses.parse("writings:ten-forward/the-address-is-a-promise") == (
        "writings",
        "ten-forward/the-address-is-a-promise",
    )
    with pytest.raises(addresses.AddressError):
        addresses.parse("nope")
    with pytest.raises(addresses.AddressError):
        addresses.validate("codex:missing-slash")


def test_strip_byline() -> None:
    text = "# Title\n*By Someone — Wave*\n\nBody line.\n"
    out = strip_attribution(text)
    assert "By Someone" not in out
    assert "Body line." in out


def test_import_corpus(conn) -> None:
    seed_world(conn)
    corpus = Path(__file__).resolve().parent.parent / "corpus"
    imported = import_dir(conn, corpus, tick=0, room_id="room:studio")
    assert len(imported) >= 7
    row = conn.execute(
        "SELECT body, author_agent FROM writings WHERE address = ?",
        ("writings:ensemble/mythomax-13b-05-the-hermit-crab-and-the-working-dog",),
    ).fetchone()
    assert row is not None
    assert row["author_agent"] is None
    assert "By Gryphe" not in row["body"]
    assert addresses.exists(
        "writings:ensemble/mythomax-13b-05-the-hermit-crab-and-the-working-dog",
        conn,
    )
