"""Tests that must fail (log/frozen.txt, section 6): python3 test/run_tests.py <inputs folder>"""
import os
import shutil
import sys
import tempfile
from decimal import Decimal

import openpyxl

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "code"))
import btos  # noqa: E402
import run_all  # noqa: E402


def plant(src_inputs, rel, q, ans, period, new):
    """Copy the inputs to a temporary folder and change one cell of one raw workbook."""
    tmp = tempfile.mkdtemp(prefix="t1163_")
    dst = os.path.join(tmp, "inputs")
    shutil.copytree(src_inputs, dst)
    path = os.path.join(dst, rel)
    wb = openpyxl.load_workbook(path)
    ws = wb.worksheets[0]
    header = [str(c.value) for c in ws[1]]
    col = header.index(period) + 1
    iq, iqt, ia = header.index("Question ID"), header.index("Question"), header.index("Answer ID")
    hit = 0
    for r in ws.iter_rows(min_row=2):
        if str(r[iq].value) == q and str(r[ia].value) == ans and (q not in ("7", "24") or "business functions" in str(r[iqt].value)):
            r[col - 1].value = new
            hit = 1
            break
    if not hit:
        raise SystemExit("plant found no cell")
    wb.save(path)
    return tmp, dst


def main(inp):
    results = []
    nat2, _ = btos.clean_national(os.path.join(inp, "data/raw/20251215/National.xlsx"))
    # T1: period 202525 must fail the rounding rule
    v = run_all.value(nat2, "7", 2025, 25)
    results.append(("T1 period 2025 biweek 25", run_all.round1(v) != Decimal("17.3"), "gives %r" % v))
    # T2: answer 2 ("No") must fail
    v = run_all.value(nat2, "7", 2025, 24, ans=2)
    results.append(("T2 answer 2 (No)", run_all.round1(v) != Decimal("17.3"), "gives %r" % v))
    # T3: labels shifted by one period must fail the header test and the comparison with the authors' file
    frame, names, header = btos.read_first_sheet(os.path.join(inp, "data/raw/20251215/National.xlsx"))
    frame, rename = btos.collect_time_cols(frame, shift=1)
    bad = btos.header_labels_agree(names, header, rename)
    frame["state"] = "National"
    shifted = btos.make_long(frame, "state")
    ok, det = run_all.compare_clean(shifted, os.path.join(inp, "data/clean/National_20251215_clean.dta"), "state")
    results.append(("T3 labels shifted by one", bool(bad) and not ok, "header test: %d differ; C3: %s" % (len(bad), det[:120])))
    # T4: one planted raw cell on the chain of the main number must fail C1 and C3
    tmp, dst = plant(inp, "data/raw/20251215/National.xlsx", "7", "1", "202524", "18.3%")
    out = os.path.join(tmp, "out")
    nfail = run_all.main(dst, out)
    lines = open(os.path.join(out, "checks.txt")).read()
    c1_failed = "C1 main" in lines and "C1 main: any business function, National, 2025 biweek 24, vintage 20251215\tFAILED" in lines
    results.append(("T4 planted 18.3 in the raw cell of the main number", c1_failed and nfail >= 2, "%d checks failed" % nfail))
    shutil.rmtree(tmp)
    # T5: one planted cell off the main number (a sector cell) must fail C3
    tmp, dst = plant(inp, "data/raw/20251208/Sector.xlsx", "3", "1", "202401", "99.9%")
    out = os.path.join(tmp, "out")
    nfail = run_all.main(dst, out)
    lines = open(os.path.join(out, "checks.txt")).read()
    results.append(("T5 planted cell in Sector 20251208", "Sector 20251208 against the authors' .dta\tFAILED" in lines,
                    "%d checks failed" % nfail))
    shutil.rmtree(tmp)
    print("\n" + "\n".join("%s\t%s\t%s" % (n, "failed as it must" if ok else "DID NOT FAIL", d) for n, ok, d in results))
    return all(ok for _, ok, _ in results)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
