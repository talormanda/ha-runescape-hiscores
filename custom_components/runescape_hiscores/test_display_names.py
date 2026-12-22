"""The two skills whose API names differ from the in-game names get renamed."""
import importlib.util, pathlib

p = pathlib.Path(__file__).parent.parent / "custom_components" / "runescape_hiscores" / "const.py"
spec = importlib.util.spec_from_file_location("const", p)
const = importlib.util.module_from_spec(spec); spec.loader.exec_module(const)

assert const.SKILL_DISPLAY_NAMES["Hitpoints"] == "Constitution"
assert const.SKILL_DISPLAY_NAMES["Runecraft"] == "Runecrafting"
assert "Attack" not in const.SKILL_DISPLAY_NAMES          # everything else is untouched
print("display names ok")
