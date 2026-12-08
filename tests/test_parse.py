"""Standalone test of the pure parsing logic (no Home Assistant needed)."""
import importlib.util, sys, types, json, pathlib

base = pathlib.Path(__file__).parent.parent / "custom_components" / "runescape_hiscores"

# Load const.py and api.py as a tiny fake package, avoiding the HA-dependent __init__.
pkg = types.ModuleType("rs"); pkg.__path__ = [str(base)]; sys.modules["rs"] = pkg
for name in ("const", "api"):
    spec = importlib.util.spec_from_file_location(f"rs.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); sys.modules[f"rs.{name}"] = mod
    spec.loader.exec_module(mod)
api = sys.modules["rs.api"]

SAMPLE = json.loads('{"name":"aarony","skills":[{"id":0,"name":"Overall","rank":7242,"level":3232,"xp":5567085374},{"id":1,"name":"Attack","rank":1300,"level":120,"xp":200000000},{"id":21,"name":"Runecraft","rank":8285,"level":110,"xp":200000000},{"id":29,"name":"Necromancy","rank":2788,"level":120,"xp":200000000}],"activities":[{"id":0,"name":"Bounty Hunters","rank":-1,"score":15},{"id":27,"name":"Clue Scrolls (easy)","rank":179235,"score":2}]}')

def test_parse_ok():
    d = api.parse_hiscores(SAMPLE)
    assert d["skills"]["Overall"]["xp"] == 5567085374
    assert d["skills"]["Runecraft"]["level"] == 110
    assert d["activities"]["Clue Scrolls (easy)"]["score"] == 2
    assert d["activities"]["Bounty Hunters"]["rank"] == -1

def test_parse_rejects_html():
    for bad in ("<!doctype html>", None, {"skills": "nope"}, {"skills": []}, []):
        try:
            api.parse_hiscores(bad)
        except api.CannotConnect:
            continue
        raise AssertionError(f"should have rejected {bad!r}")

def test_missing_activities_ok():
    d = api.parse_hiscores({"skills": SAMPLE["skills"]})
    assert d["activities"] == {}

if __name__ == "__main__":
    test_parse_ok(); test_parse_rejects_html(); test_missing_activities_ok()
    print("all parse tests passed")
