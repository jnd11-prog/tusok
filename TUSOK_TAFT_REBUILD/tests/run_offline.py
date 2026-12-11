"""Run the headless vendor-rule tests outside Roblox.

Luau's compound assignments (x += 1) are rewritten to plain Lua first, then
tests/test_rules.lua runs against the translated CartRules and CartConfig.

Interpreter: $LUA if set, else the first of texlua, lua5.4, lua5.3, lua, luajit
on PATH, else the `lupa` Python package (pip install lupa).
"""
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "tests" / "test_rules.lua"
COMPOUND = re.compile(
    r"(?P<lhs>\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[[^\]]+\])*)\s*(?P<op>\+|-)=(?P<rhs>[^;\n]+)"
)


def translate(directory: Path) -> None:
    for name in ("CartConfig.lua", "CartRules.lua"):
        source = (ROOT / "src" / "ReplicatedStorage" / name).read_text("utf-8")
        fixed = COMPOUND.sub(
            lambda m: f'{m["lhs"]} = {m["lhs"]} {m["op"]} ({m["rhs"].strip()})', source
        )
        (directory / name).write_text(fixed, "utf-8")


def find_binary():
    if os.environ.get("LUA"):
        return os.environ["LUA"]
    for name in ("texlua", "lua5.4", "lua5.3", "lua", "luajit"):
        if shutil.which(name):
            return name
    return None


def run_with_binary(binary: str, directory: Path) -> int:
    result = subprocess.run([binary, str(TEST), str(directory)], capture_output=True, text=True)
    print(result.stdout, result.stderr, sep="", end="")
    return result.returncode


def run_with_lupa(directory: Path) -> int:
    try:
        from lupa import LuaRuntime
    except ImportError:
        print("No Lua interpreter found. Install lua5.4, or: pip install lupa", file=sys.stderr)
        return 2
    lua = LuaRuntime()
    lua.execute(f"arg = {{[1] = {str(directory)!r}}}".replace("'", '"'))
    try:
        lua.execute(TEST.read_text("utf-8"))
    except Exception as error:  # a failed assert() surfaces as a LuaError
        print(error, file=sys.stderr)
        return 1
    return 0


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        translate(directory)
        binary = find_binary()
        return run_with_binary(binary, directory) if binary else run_with_lupa(directory)


if __name__ == "__main__":
    sys.exit(main())
