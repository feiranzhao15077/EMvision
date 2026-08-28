"""CST recognition is suspended until a verified monostatic yaw dataset exists.

The legacy extractor sampled observation directions on a fixed farfield tree.
This file deliberately cannot regenerate the former "external validation".
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def validate_monostatic_provenance(data):
    """Require per-angle direction pairs before admitting a CST classification arm."""
    import numpy as np
    if data.get("observation_kind") != "monostatic_target_yaw":
        raise ValueError("CST input is not a verified monostatic target-yaw sweep")
    rows=data.get("observations",[])
    if not rows:
        raise ValueError("missing per-yaw observations")
    for row in rows:
        k=np.asarray(row.get("incident_k",[]),dtype=float)
        r=np.asarray(row.get("receive_direction",[]),dtype=float)
        if k.shape!=(3,) or r.shape!=(3,) or not np.isclose(np.linalg.norm(k),1) or not np.allclose(r,-k):
            raise ValueError("each receive direction must equal -incident_k")
        if not row.get("successful_solve_id"):
            raise ValueError("missing successful solve provenance")
    if not data.get("stl_sha256") or not data.get("carrier_hz"):
        raise ValueError("missing geometry/frequency provenance")
    return True
def main():
    path=ROOT/"docs/validation/cst_multi_freq_native.json"
    validate_monostatic_provenance(json.loads(path.read_text(encoding="utf-8")))
    raise RuntimeError("Verified input still requires an explicitly configured matched-geometry experiment; no legacy fallback.")
if __name__=="__main__": main()
