"""Search and routing from everyday Japanese and English goals."""
import pytest

from elf_mcp_server.guide import sections
from elf_mcp_server.recipes import get_recipe
from elf_mcp_server.sample_decks import SAMPLE_ROUTE_RULES, load_sample_decks, search_sample_decks
from elf_mcp_server.search_terms import in_english, query_words, rank
from elf_mcp_server.tools import elf_inspect


def _ask(**query):
    reply = elf_inspect([query])["results"][0]
    assert reply["ok"], reply
    return reply["result"]


@pytest.mark.parametrize("query, family", [
    ("C型電磁石 ギャップ 磁場", "actuator_plunger"),
    ("electromagnet gap field", "actuator_plunger"),
    ("電磁石の吸引力", "relay_solenoid"),
    ("変圧器のインダクタンス", "transformer"),
    ("渦電流損", "ac_loss"),
    ("ワイヤレス給電の結合係数", "wpt"),
    ("SPMモータのコギングトルク", "spm"),
])
def test_everyday_words_find_samples(query, family):
    hits = search_sample_decks(query, top_k=5)
    assert family in hits[0]["family"]
    assert max([h["family"] for h in hits].count(h["family"]) for h in hits) <= 2


@pytest.mark.parametrize("goal, family, section", [
    ("電磁石の吸引力を計算したい", "relay_solenoid", "force_methods"),
    ("calculate the holding force of a relay", "relay_solenoid", "force_methods"),
    ("渦電流損を計算したい", "ac_loss", "sinusoidal"),
    ("変圧器のインダクタンスを求めたい", "", "inductance"),
    ("誘導モータの解析", "induction_cage", None),
    ("コンデンサの電界", None, "elfin"),
    ("非線形計算が収束しない", None, "convergence"),
])
def test_route_from_a_goal(goal, family, section):
    reply = _ask(kind="route", goal=goal)
    assert set(reply["guide_sections"]) <= set(sections())
    if section:
        assert reply["guide_sections"][0] == section
    if family is None:
        assert reply["sample_decks"] == []
    else:
        assert family in reply["sample_decks"][0]["family"]


def test_unrelated_goal_gets_no_deck():
    reply = _ask(kind="route", goal="天気を教えて")
    assert reply["sample_decks"] == [] and reply["guide_sections"] == [] and reply["how_to_get"] == []


def test_every_family_has_a_route_to_an_existing_recipe():
    assert {rule["family"] for rule in SAMPLE_ROUTE_RULES} == {d.family for d in load_sample_decks().values()}
    assert all(get_recipe(rule["recipe"]) for rule in SAMPLE_ROUTE_RULES)


@pytest.mark.parametrize("source", ["samples", "guide", "help", "examples", "recipes", "wiki", "python"])
def test_search_results_can_be_read(source):
    query = {"samples": "リレー", "python": "MotorSpec", "examples": "MOMC", "wiki": "workflow"}.get(source, "mesh")
    hits = _ask(kind="search", source=source, query=query)
    assert hits
    assert _ask(kind="read", source=source, id=hits[0]["id"])


def test_words_and_ranking():
    assert [w.text for w in query_words("SPMモータの逆起電力を計算したい")] == ["spmモータ", "逆起電力"]
    assert in_english("plain text") == "plain text"
    rows = [("a", "magnetic gear", ""), ("b", "magnet", "")]
    assert [h.key for h in rank("magnet", rows)] == ["b"]
    assert rank("", rows) == [] and rank("nothing", rows) == []


def test_electrostatic_goals_are_not_sent_to_the_magnetic_workflow():
    for goal in ("electrostatic force", "静電場の吸引力", "capacitance"):
        reply = _ask(kind="route", goal=goal)
        assert "ELFIN" in reply["how_to_get"][0] and len(reply["how_to_get"]) == 1


def test_everyday_english_aliases_reach_the_routes():
    assert "wpt" in _ask(kind="route", goal="wireless charging")["sample_decks"][0]["family"]
    assert "inductance" in _ask(kind="route", goal="ld/lq")["how_to_get"][0].lower()


@pytest.mark.parametrize("goal", ["induction motor", "誘導モータ"])
def test_device_picks_the_recipe_when_no_quantity_is_named(goal):
    assert "`eddy_current_time_domain`" in _ask(kind="route", goal=goal)["plan"].split("Suggested")[0]


@pytest.mark.parametrize("query", [
    {"kind": "starter", "goal": None}, {"kind": "search", "query": ["a"]}, {"kind": "search", "query": "x " * 200},
])
def test_malformed_queries_are_errors(query):
    assert elf_inspect([query])["results"][0]["ok"] is False


def test_recipe_hits_say_what_is_missing():
    hits = _ask(kind="search", source="recipes", query="cogging torque zebra")
    assert hits and all("zebra" in hit["missing"] for hit in hits)


@pytest.mark.parametrize("goal", ["induced voltage", "誘起電圧", "back EMF"])
def test_induced_voltage_starter_is_magnetic(goal):
    assert _ask(kind="starter", goal=goal)["kind"] == "motor"
