"""Checks on a street export (docs/STREET_EXPORT.md).

  python3 checks/street_export_checks.py sums FOLDER
  python3 checks/street_export_checks.py against TWO_PLAYER_TURN_EXPORT THREE_PLAYER_TURN_EXPORT
"""
import sys
import numpy as np
import pontiac


def sums(folder):
    ex = pontiac.read_street_export(folder)
    worst = 0.0
    step = max(1, len(ex) // 300)
    for n in range(0, len(ex), step):
        r = ex.records[n]
        got = sum(v for v in ex.range_values(n) if v is not None)
        worst = max(worst, abs(got - r["pot_bb"]) / r["pot_bb"])
        idx = sum(v for v in r["range_value_bb"] if v is not None)
        worst = max(worst, abs(idx - r["pot_bb"]) / r["pot_bb"])
    reach = sum(r["line_reach"] for r in ex.records)
    print(f"{len(ex)} records, {len(range(0, len(ex), step))} recomputed; largest miss of the pot {worst:.2e}; reach kept {reach:.4f} of {ex.header['reach_found']:.4f} found")
    ok = worst < 2e-3
    print("PASSED" if ok else "FAILED")
    return ok


def against(two_folder, three_folder):
    two = pontiac.read_turn_export(two_folder)
    three = pontiac.read_street_export(three_folder)
    names3 = three.header["players"]
    first2 = two.records[0]["first_to_act"]
    # the two-player export lists the player out of position first; find who that is in the three-player order
    by_path = {}
    for i, r in enumerate(two.records):
        if r["kind"] == "finished":
            by_path[r["path"]] = i
    spot2 = two.header["spot"]["players"]
    other2 = [p for p in spot2 if p != first2][0]
    live = [p for p, f in zip(names3, three.header["folded_before_the_spot"]) if not f]
    rename = {live[0]: first2, live[1]: other2}
    matched, reached, miss_rv, miss_hand, miss_w, avg_rv, tot = 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0
    for n, r in enumerate(three.records):
        path = r["path"]
        for a, b in rename.items():
            path = path.replace(f"/{a}_", f"/{b}_")
        i = by_path.get(path)
        if i is None:
            continue
        matched += 1
        rv2 = two.range_values(i)
        often = r["line_reach"] > 1e-3
        reached += often
        for k, p in enumerate(live):
            q = names3.index(p)
            d = abs(rv2[k] - r["range_value_bb"][q]) / r["pot_bb"]
            avg_rv += d * r["line_reach"]; tot += r["line_reach"]
            if not often:
                continue
            miss_rv = max(miss_rv, d)
            w2, w3 = two.weights[i, k].astype(float), three.weights[n, q].astype(float)
            miss_w = max(miss_w, float(np.abs(w2 / w2.sum() - w3 / w3.sum()).sum()) / 2)
            v2, v3 = two.values[i, k].astype(float), three.values[n, q].astype(float)
            on = (w2 > 0.2 * w2.max()) & ~np.isnan(v2) & ~np.isnan(v3)
            if on.any():
                miss_hand = max(miss_hand, float(np.abs(v2[on] - v3[on]).max()) / r["pot_bb"])
    print(f"{matched} of {len(three)} three-player records found in the two-player export ({len(by_path)} finished records there); {reached} are reached over 0.1% of the time")
    print(f"range value: average difference {avg_rv / max(tot, 1e-12):.4f} of the pot weighted by reach, largest {miss_rv:.4f} on the lines reached over 0.1%")
    print(f"on those lines: range make-up differs by at most {miss_w:.4f} (0 = same, 1 = nothing in common); a hand's value by at most {miss_hand:.4f} of the pot")
    ok = matched > 0 and avg_rv / max(tot, 1e-12) < 0.01 and miss_rv < 0.05
    print("PASSED" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "sums":
        sys.exit(0 if sums(a[1]) else 1)
    if len(a) == 3 and a[0] == "against":
        sys.exit(0 if against(a[1], a[2]) else 1)
    print(__doc__)
    sys.exit(2)
