"""Dependency guard loaded by the harness through PYTHONPATH.

Blocks every import whose file is neither in the interpreter's standard library
nor inside the scenario run directory. Violations are logged; a sentinel file
proves the guard was active (if missing, the run is invalid, e.g. python3 -S).
"""
import os
import pathlib
import sys
import sysconfig


def _roots():
    roots = {pathlib.Path(sysconfig.get_paths()[k]).resolve() for k in ("stdlib", "platstdlib")}
    roots.add(pathlib.Path(os.environ["BENCH_RUN_DIR"]).resolve())
    return roots


_ALLOWED = _roots()


def _allowed(filename):
    path = pathlib.Path(filename).resolve()
    return any(path == r or r in path.parents for r in _ALLOWED)


MODULE_SUFFIXES = (".py", ".pyc", ".so", ".pyd", ".dylib")


def _hook(event, args):
    # 'import' fires before the file is located (filename is None), so the guard
    # inspects 'open' events for module-type files instead.
    if event != "open":
        return
    path = args[0]
    if isinstance(path, bytes):
        path = os.fsdecode(path)
    if not isinstance(path, str) or not path.endswith(MODULE_SUFFIXES) or _allowed(path):
        return
    with open(os.environ["BENCH_GUARD_LOG"], "a", encoding="utf-8") as log:
        log.write(f"open\t{path}\n")
    raise ImportError(f"module blocked by benchmark guard: {os.path.basename(path)}")


sys.addaudithook(_hook)
with open(os.environ["BENCH_GUARD_SENTINEL"], "w", encoding="utf-8") as sentinel:
    sentinel.write("active\n")

# Chain to the interpreter's own sitecustomize (e.g. Homebrew's, which fixes
# sys.path and sys.executable) so that the guarded interpreter behaves like the
# normal one. Our guard must not replace it.
_stdlib_sitecustomize = pathlib.Path(sysconfig.get_paths()["stdlib"]) / "sitecustomize.py"
if _stdlib_sitecustomize.exists():
    exec(compile(_stdlib_sitecustomize.read_text(encoding="utf-8"), str(_stdlib_sitecustomize), "exec"),
         {"__name__": "sitecustomize", "__file__": str(_stdlib_sitecustomize)})
