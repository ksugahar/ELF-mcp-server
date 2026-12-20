"""Definition files are read from the local installation (synthetic stand-ins here)."""
from __future__ import annotations

import pytest

from elf_mcp_server.product_defs import check_cards, input_catalog, lookup_message

CATALOG = """[General]
CoilDivs  = 8 4
[Properties]
M02 = TPropSeries, Current/Voltage, COI1 AMP1
[Part Types]
MCL = Coil, M02 *C01
[Part-Elem Relation]
MCL = MCL8T MCL6T
[MAGIC Blocks]
PRE  = HBUN COI1 AMP1
MOME = TIME NCPU
MOMC = TIME FREQ
"""
MESSAGES = "ELFERR 600\n@7  0\nE1 First english line.\nJ1 First japanese line.\n@7  0\nE1 Second variant.\n"


@pytest.fixture()
def home(tmp_path, monkeypatch):
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "MaiEdit3.def").write_text(CATALOG, encoding="utf-8")
    (tmp_path / "bin" / "ELFERR.def").write_bytes(MESSAGES.encode("cp932"))
    return str(tmp_path)


def test_catalog_index_and_filters(home) -> None:
    index = input_catalog(home)
    assert index["blocks"]["MAGIC"] == ["MOMC", "MOME", "PRE"]
    assert index["part_types"] == {"MCL": "Coil"}
    assert index["editor_defaults"]["CoilDivs"] == "8 4"
    assert input_catalog(home, block="momc")["blocks"] == {"MAGIC": {"MOMC": ["TIME", "FREQ"]}}
    coil = input_catalog(home, part_type="mcl")["part_type"]
    assert coil["required_property_groups"] == ["M02"]
    assert coil["property_groups"]["M02"]["cards"] == ["COI1", "AMP1"]
    assert coil["element_types"] == ["MCL8T", "MCL6T"]
    with pytest.raises(ValueError, match="no block XYZ"):
        input_catalog(home, block="XYZ")
    with pytest.raises(ValueError, match="unknown part type"):
        input_catalog(home, part_type="QQQ")


def test_message_lookup_keeps_variants(home) -> None:
    message = lookup_message(7, product_home=home)
    assert [v["english"] for v in message["variants"]] == ["First english line.", "Second variant."]
    with pytest.raises(ValueError, match="not in ELFERR.def"):
        lookup_message(8, product_home=home)


def test_cards_outside_their_block_are_reported(home) -> None:
    mai = "USE MAGIC 3.50\nPRE\n  COI1 1 0 10 8 8 A\nEND\nSOL MOME\n  TIME 0 1 1\n  FREQ 50\nEND\nSOL XYZ\n  TIME 0\nEND\n"
    result = check_cards(mai, product_home=home)
    assert result["status"] == "fail"
    assert result["cards_not_allowed"] == [{"line": 7, "block": "MOME", "card": "FREQ"}]
    assert result["blocks_not_in_catalog"] == ["XYZ"]
