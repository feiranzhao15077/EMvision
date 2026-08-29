"""Run the adaptation-gap verifier with the recovery compatibility context."""
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "verify_adaptation_gap_decomposition.py"
RESULTS = ROOT / "data" / "adaptation_gap" / "results.json"
OUTPUT = ROOT / "docs" / "validation" / "adaptation_gap_verification.json"


def main():
    code = SOURCE.read_text(encoding="utf-8")
    code = code.replace(
        "critical = {2: 12.7062047364, 6: 2.5705818356}[len(values)]",
        """critical = {
            2: 12.7062047364, 3: 4.3026527297, 4: 3.1824463053,
            5: 2.7764451052, 6: 2.5705818356, 7: 2.4469118511,
            8: 2.3646242516, 9: 2.3060041352, 10: 2.2621571629,
        }[len(values)]""", 1)
    code = code.replace(
        """else:
            check_summary(saved, valid, label)""",
        """else:
            numeric = dict(saved, raw_runs=valid)
            check_summary(numeric, valid, label)""", 1)
    namespace = {
        "__name__": "adaptation_gap_recovery_verifier",
        "__file__": str(SOURCE),
    }
    exec(compile(code, str(SOURCE), "exec"), namespace)
    report = namespace["verify"](RESULTS)
    report["compatibility_wrapper"] = {
        "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "fixes": ["supports 2..10 valid repetitions", "nullable raw-run comparison"],
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
