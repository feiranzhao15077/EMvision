"""Discover all plain test_* functions, including tests omitted by __main__.
No pytest dependency. A failing function produces a nonzero exit code.
"""
import importlib.util
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/"scripts"))
os.environ.setdefault("MPLCONFIGDIR", str(ROOT/".mplcache"))
os.environ.setdefault("MPLBACKEND", "Agg")


def main():
    selected = set(sys.argv[1:])
    passed = failed = 0
    for path in sorted((ROOT/"tests").glob("test_*.py")):
        if selected and path.stem not in selected:
            continue
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:
            failed += 1
            traceback.print_exc()
            continue
        for name, fn in vars(mod).items():
            if name.startswith("test_") and callable(fn):
                start = time.perf_counter()
                try:
                    fn()
                    passed += 1
                    print("PASS", path.stem, name, round(time.perf_counter()-start, 2), flush=True)
                except Exception:
                    failed += 1
                    print("FAIL", path.stem, name, flush=True)
                    traceback.print_exc()
    print(f"TOTAL passed={passed} failed={failed}", flush=True)
    return bool(failed) or passed == 0


if __name__ == "__main__":
    raise SystemExit(main())
