"""Discover all plain test_* functions, including tests omitted by __main__.
No pytest dependency. A failing function produces a nonzero exit code.
"""
import json
import hashlib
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
    results = []
    for path in sorted((ROOT/"tests").glob("test_*.py")):
        if selected and path.stem not in selected:
            continue
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception:
            failed += 1
            results.append(dict(file=path.name,test="module_import",status="failed",error=traceback.format_exc()))
            traceback.print_exc()
            continue
        for name, fn in vars(mod).items():
            if name.startswith("test_") and callable(fn):
                start = time.perf_counter()
                try:
                    fn()
                    passed += 1
                    results.append(dict(file=path.name,test=name,status="passed",elapsed_s=time.perf_counter()-start))
                    print("PASS", path.stem, name, round(time.perf_counter()-start, 2), flush=True)
                except Exception:
                    failed += 1
                    results.append(dict(file=path.name,test=name,status="failed",error=traceback.format_exc()))
                    print("FAIL", path.stem, name, flush=True)
                    traceback.print_exc()
    print(f"TOTAL passed={passed} failed={failed}", flush=True)
    report = dict(passed=passed,failed=failed,selected=sorted(selected),tests=results,
        source_sha256={str(p.relative_to(ROOT)).replace("\\","/"):hashlib.sha256(p.read_bytes()).hexdigest()
          for folder in ("src","tests","scripts") for p in (ROOT/folder).glob("*.py")})
    out=ROOT/"docs/validation"/("test_results_selected.json" if selected else "test_results.json")
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return bool(failed) or passed == 0


if __name__ == "__main__":
    raise SystemExit(main())
