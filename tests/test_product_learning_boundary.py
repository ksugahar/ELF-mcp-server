"""Product releases name no other analysis software (ELF, Radia and Cubit are allowed)."""
from pathlib import Path

from elf_mcp_server import policy_lint
from elf_mcp_server.policy_lint import other_software_names
from elf_mcp_server.sample_decks import SAMPLE_ROUTE_RULES, load_sample_decks


def test_product_samples_and_routes_name_no_other_software():
    decks = load_sample_decks()
    assert other_software_names("\n".join(decks)) == []
    families = {deck.family for deck in decks.values()}
    assert all(rule['family'] in families for rule in SAMPLE_ROUTE_RULES)
    assert other_software_names(str(SAMPLE_ROUTE_RULES)) == []


def test_boundary_check_finds_a_listed_name_and_allows_cubit(monkeypatch, tmp_path):
    monkeypatch.setattr(policy_lint, "OTHER_SOFTWARE_DIGESTS", frozenset({policy_lint._digest("examplesolver")}))
    assert other_software_names("matched ExampleSolver_2d; Cubit, Radia and ELF") == ["examplesolver"]
    assert other_software_names("PyExampleSolver, MyExampleSolverRunner, examplesolver_io") == ["examplesolver"]
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ExampleSolver_notes.md").write_text("empty", encoding="utf-8")
    assert any("file name names other software" in issue for issue in policy_lint.run_policy_lint(tmp_path))
    (tmp_path / "docs" / "note.md").write_text("compared with ExampleSolver", encoding="utf-8")
    assert any("names other software 'examplesolver'" in issue for issue in policy_lint.run_policy_lint(tmp_path))


def test_public_readme_matches_retained_corpus():
    root = Path(__file__).resolve().parents[1]
    text = (root / 'README.md').read_text(encoding='utf-8')
    assert '1360 cases, 2720 input files' in text
    assert other_software_names(text) == []
