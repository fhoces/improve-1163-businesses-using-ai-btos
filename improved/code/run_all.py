"""Run everything: python3 code/run_all.py <inputs folder> [<out folder>]

<inputs folder> holds data/raw/<vintage>/{National,Sector}.xlsx of the authors' repository (Census BTOS workbooks) and,
as targets, data/clean/*.dta and results/fig*.csv. Writes the main number, the checks and our tables to <out folder>
(default: out/ next to code/).
"""
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import btos  # noqa: E402

VTG1, VTG2 = "20251208", "20251215"   # the two vintages named in 2_btos_ai.do
TOL = 0.000005


def need(path):
    if not os.path.exists(path):
        raise SystemExit("missing input: " + path)
    return path


def round1(x, places="0.1"):
    return Decimal(repr(float(x))).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def value(df, q, year, biweek, ans=1):
    r = df[(df["questionid"] == q) & (df["year"] == year) & (df["biweek"] == biweek)]
    if len(r) != 1:
        raise SystemExit("expected one row for question %s %d/%d, found %d" % (q, year, biweek, len(r)))
    return float(r["d%d" % ans].iloc[0])


def compare_clean(ours, path, byvar):
    """Our long table against the authors' cleaned .dta: same keys, every column less than TOL apart."""
    theirs = pd.read_stata(path, convert_dates=False, convert_categoricals=False)
    keys = [byvar, "questionid", "year", "biweek"]
    a = ours.copy()
    b = theirs.copy()
    for k in keys:
        a[k] = a[k].astype(str) if k in (byvar, "questionid") else a[k].astype(float)
        b[k] = b[k].astype(str) if k in (byvar, "questionid") else b[k].astype(float)
    notes = []
    if len(a) != len(b):
        notes.append("rows %d vs %d" % (len(a), len(b)))
    if set(a.columns) != set(b.columns):
        notes.append("columns differ: ours only %s, theirs only %s" % (sorted(set(a.columns) - set(b.columns)),
                                                                       sorted(set(b.columns) - set(a.columns))))
    m = a.merge(b, on=keys, how="outer", suffixes=("_o", "_t"), indicator=True)
    nk = int((m["_merge"] != "both").sum())
    if nk:
        notes.append("%d keys not in both" % nk)
    worst = 0.0
    ncell = 0
    for c in [c for c in b.columns if c not in keys and c in a.columns]:
        x = pd.to_numeric(m[c + "_o"], errors="coerce").to_numpy(float)
        y = pd.to_numeric(m[c + "_t"], errors="coerce").to_numpy(float)
        both = ~np.isnan(x) & ~np.isnan(y)
        miss = np.isnan(x) != np.isnan(y)
        if miss.any():
            notes.append("%s: %d cells missing on one side only" % (c, int(miss.sum())))
        if both.any():
            worst = max(worst, float(np.max(np.abs(x[both] - y[both]))))
        ncell += int(both.sum())
    if worst >= TOL:
        notes.append("largest difference %.3g" % worst)
    return (not notes), "rows %d/%d, %d numeric cells compared, largest difference %.2g%s" % (
        len(a), len(b), ncell, worst, ("; " + "; ".join(notes)) if notes else "")


def fig1(sec1, sec2):
    a = sec2[(sec2["questionid"] == "7") & (sec2["year"] == 2025) & (sec2["biweek"] == 25)]
    b = sec1[sec1["questionid"] == "7"]
    df = btos.drop_sectors(pd.concat([b, a], ignore_index=True))
    post = pd.Series(np.nan, index=df.index)
    post[(df["year"] == 2025) & (df["biweek"] >= 19) & (df["biweek"] <= 20)] = 0
    post[(df["year"] == 2025) & (df["biweek"] >= 24) & (df["biweek"] <= 25)] = 1
    df = df.assign(post=post).dropna(subset=["post"])
    g = df.groupby(["sector", "post"])["d1"].mean().unstack("post")
    out = pd.DataFrame({"sector": g.index, "yes2wk_old": g.get(0.0).values, "yes2wk_new": g.get(1.0).values})
    out = out.dropna(subset=["yes2wk_old", "yes2wk_new"])
    return out.sort_values("yes2wk_new", ascending=False, kind="stable").reset_index(drop=True)


def fig2(nat1):
    def series(q):
        d = nat1[nat1["questionid"] == q]
        return d[~(((d["year"] == 2025) & (d["biweek"] >= 24)) | (d["year"] > 2025))]
    g = series("24").set_index("wdate")["d1"]
    lag = pd.Series([g.get(w - 24, np.nan) for w in g.index], index=g.index, name="yes6mo_old_lagged")
    c = series("7").set_index("wdate")["d1"].rename("yes2wk_old")
    out = pd.concat([c, lag], axis=1).sort_index()
    out.index.name = "wdate"
    out = out.reset_index()
    out["wdate"] = out["wdate"].map(btos.wdate_str)
    return out[["wdate", "yes2wk_old", "yes6mo_old_lagged"]]


def fig3(sec2):
    def mean_by_sector(q, name):
        d = sec2[(sec2["questionid"] == q) & (sec2["year"] == 2025) & (sec2["biweek"] >= 24)]
        return btos.drop_sectors(d).groupby("sector")["d1"].mean().rename(name)
    out = pd.concat([mean_by_sector("7", "yes2wk_new"), mean_by_sector("24", "yes6mo_new")], axis=1)
    out = out.dropna().reset_index().rename(columns={"index": "sector"})
    return out.sort_values("yes6mo_new", ascending=False, kind="stable").reset_index(drop=True)


def compare_fig(ours, path, key):
    """Every cell of our figure table against the authors' csv; the key column in the same order, except within ties."""
    theirs = pd.read_csv(path)
    notes = []
    if list(theirs.columns) != list(ours.columns):
        notes.append("columns %s vs %s" % (list(ours.columns), list(theirs.columns)))
    if len(theirs) != len(ours):
        notes.append("rows %d vs %d" % (len(ours), len(theirs)))
    m = ours.merge(theirs, on=key, how="outer", suffixes=("_o", "_t"), indicator=True)
    if (m["_merge"] != "both").any():
        notes.append("keys not in both: %s" % list(m.loc[m["_merge"] != "both", key]))
    worst = 0.0
    for c in [c for c in theirs.columns if c != key]:
        x, y = m[c + "_o"].to_numpy(float), m[c + "_t"].to_numpy(float)
        if (np.isnan(x) != np.isnan(y)).any():
            notes.append("%s: missing on one side" % c)
        both = ~np.isnan(x) & ~np.isnan(y)
        if both.any():
            worst = max(worst, float(np.max(np.abs(x[both] - y[both]))))
    if worst >= TOL:
        notes.append("largest difference %.3g" % worst)
    # order: the sort column of each table, compared as values (ties may come in any order in Stata's gsort)
    sortcol = {"fig1.csv": "yes2wk_new", "fig3.csv": "yes6mo_new"}.get(os.path.basename(path))
    if sortcol and len(theirs) == len(ours):
        if np.max(np.abs(ours[sortcol].to_numpy(float) - theirs[sortcol].to_numpy(float))) >= TOL:
            notes.append("order differs")
    if not sortcol and len(theirs) == len(ours) and list(ours[key]) != list(theirs[key]):
        notes.append("order differs")
    return (not notes), "rows %d/%d, largest difference %.2g%s" % (len(ours), len(theirs), worst,
                                                                   ("; " + "; ".join(notes)) if notes else "")


def main(inp, out):
    raw = os.path.join(inp, "data", "raw")
    os.makedirs(os.path.join(out, "tables"), exist_ok=True)
    tables, header_bad = {}, {}
    for v in (VTG1, VTG2):
        tables[("National", v)], header_bad[("National", v)] = btos.clean_national(need(os.path.join(raw, v, "National.xlsx")))
        tables[("Sector", v)], header_bad[("Sector", v)] = btos.clean_sector(need(os.path.join(raw, v, "Sector.xlsx")))
    for (lvl, v), t in tables.items():
        t.to_csv(os.path.join(out, "tables", "%s_%s_long.csv" % (lvl, v)), index=False)

    nat1, nat2 = tables[("National", VTG1)], tables[("National", VTG2)]
    sec1, sec2 = tables[("Sector", VTG1)], tables[("Sector", VTG2)]
    checks = []

    def add(name, ok, detail):
        checks.append("%s\t%s\t%s" % (name, "passed" if ok else "FAILED", detail))

    main_val = value(nat2, "7", 2025, 24)
    add("C1 main: any business function, National, 2025 biweek 24, vintage %s" % VTG2,
        round1(main_val) == Decimal("17.3"), "ours %r (rounds to %s) against the page's 17.3" % (main_val, round1(main_val)))
    v24 = value(nat1, "7", 2024, 1)
    v20 = value(nat1, "7", 2025, 20)
    add("C2a narrower measure, 2024 biweek 1, vintage %s" % VTG1, round1(v24) == Decimal("4.6"),
        "ours %r against the page's 4.6" % v24)
    add("C2b narrower measure, 2025 biweek 20, vintage %s" % VTG1, round1(v20, "1") == Decimal("10"),
        "ours %r against the page's 10" % v20)
    for (lvl, v), t in tables.items():
        ok, det = compare_clean(t, need(os.path.join(inp, "data", "clean", "%s_%s_clean.dta" % (lvl, v))),
                                "state" if lvl == "National" else "sector")
        add("C3 cleaned table %s %s against the authors' .dta" % (lvl, v), ok, det)
    for (lvl, v), bad in header_bad.items():
        add("C3h period labels by position equal the header row, %s %s" % (lvl, v), not bad,
            "all equal" if not bad else "%d differ, first %s" % (len(bad), bad[:3]))
    figs = {"fig1.csv": (fig1(sec1, sec2), "sector"), "fig2.csv": (fig2(nat1), "wdate"), "fig3.csv": (fig3(sec2), "sector")}
    for name, (df, key) in figs.items():
        df.to_csv(os.path.join(out, "tables", name), index=False)
        ok, det = compare_fig(df, need(os.path.join(inp, "results", name)), key)
        add("C4 %s against the authors' file" % name, ok, det)
    v_old_vtg = value(nat1, "7", 2025, 24)
    add("C5 second look: vintage %s, 2025 biweek 24" % VTG1, abs(v_old_vtg - main_val) < TOL,
        "%r against %r" % (v_old_vtg, main_val))
    exp24 = value(nat2, "24", 2025, 24)
    exp25 = value(nat2, "24", 2025, 25)
    cur25 = value(nat2, "7", 2025, 25)
    checks.append("C6 diagnostic (no gate)\tinfo\texpected minus current use, national: %.1f (biweek 24: %.1f - %.1f), "
                  "%.1f (biweek 25: %.1f - %.1f), against the page's 'about 4 percentage points'"
                  % (exp24 - main_val, exp24, main_val, exp25 - cur25, exp25, cur25))
    checks.append("D1 diagnostic (no gate)\tinfo\tother readings of the period: biweek 25 alone %.1f; mean of 24 and 25 %.2f"
                  % (cur25, (main_val + cur25) / 2))

    with open(os.path.join(out, "checks.txt"), "w") as f:
        f.write("check\tresult\tdetail\n" + "\n".join(checks) + "\n")
    with open(os.path.join(out, "main.txt"), "w") as f:
        f.write("Share of US businesses using AI in any business function, Census BTOS, survey period 2025 biweek 24 "
                "(reference 3 to 16 November 2025), vintage %s: %r percent, rounds to %s (page: 17.3)\n"
                % (VTG2, main_val, round1(main_val)))
    print(open(os.path.join(out, "main.txt")).read().strip())
    print("\n".join(checks))
    nfail = sum("\tFAILED\t" in c for c in checks)
    print("%d checks failed" % nfail)
    return nfail


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(1 if main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "out")) else 0)
