"""Python translation of the cleaning chain of the authors (0_config.do and 1_clean_btos.do).

Reads one Census BTOS workbook (first sheet, as Stata's `import excel ..., first`) and returns the long table that
the authors save as <level>_<vintage>_clean.dta: one row per (by-variable, question, period), one column d<k> per
answer k with the percent, and d_s<k> = 1 when the cell was suppressed ("S").
"""
import re
import datetime as dt

import numpy as np
import openpyxl
import pandas as pd

AI_CURRENT = "7"     # question on AI use in the last two weeks (0_config.do, global ailast2wk)
AI_NEXT6MO = "24"    # question on expected AI use in the next six months (global ainext6mo)

# btosRecodeSector: BTOS sector codes to names
SECTOR_NAMES = {
    "11": "Agriculture",
    "21": "Mining, Quarrying, and Oil and Gas Extraction",
    "22": "Utilities",
    "23": "Construction",
    "31": "Manufacturing",
    "42": "Wholesale Trade",
    "44": "Retail Trade",
    "48": "Transportation and Warehousing",
    "51": "Information",
    "52": "Finance and Insurance",
    "53": "Real Estate and Rental and Leasing",
    "54": "Professional, Scientific, and Technical Services",
    "55": "Management of Companies and Enterprises",
    "56": "Administrative and Support and Waste Management and Remediation Services",
    "61": "Educational Services",
    "62": "Health Care and Social Assistance",
    "71": "Arts, Entertainment, and Recreation",
    "72": "Accommodation and Food Services",
    "81": "Other Services (except Public Administration)",
    "XX": "Multi-unit companies operating in multiple sectors",
}

STATA_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,31}$")
NUMBER = re.compile(r"^\s*[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?\s*$")
STATA_EPOCH = dt.date(1960, 1, 1)


def _col_letter(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _cell_str(v):
    """A cell as Stata holds it in a string column: numbers without a trailing .0, empty cell as ""."""
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def read_first_sheet(path):
    """Stata `import excel using path, clear first`, then lowecaseVars.

    Returns (frame of strings, list of Stata variable names, list of header cells as written)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    header = rows[0]
    names = []
    for i, h in enumerate(header):
        cand = re.sub(r"\s+", "", _cell_str(h))
        names.append(cand.lower() if STATA_NAME.match(cand) else _col_letter(i).lower())
    body = [[_cell_str(v) for v in r] for r in rows[1:]]
    body = [r for r in body if any(x != "" for x in r)]
    frame = pd.DataFrame(body, columns=names, dtype=object)
    return frame, names, [_cell_str(h) for h in header]


def collect_time_cols(frame, shift=0):
    """btosCollectTimeCols: variables with names of at most two characters are the time columns; the last one is
    2023 biweek 19 and the labels count upward to the left. `shift` exists only for the test that must fail."""
    time_cols = [c for c in frame.columns if len(c) <= 2]
    year, biweek = 2023, 19 + shift
    while biweek > 26:
        biweek -= 26
        year += 1
    rename = {}
    for c in reversed(time_cols):
        rename[c] = "d%d%02d" % (year, biweek)
        biweek += 1
        if biweek > 26:
            biweek, year = 1, year + 1
    out = frame.rename(columns=rename)
    for c in rename.values():
        out.loc[out[c] == ".", c] = ""
    return out, rename


def header_labels_agree(names, header, rename):
    """Test: the labels given by position equal the period codes written in the header row."""
    bad = []
    for n, h in zip(names, header):
        if n in rename and rename[n] != "d" + h:
            bad.append((h, rename[n]))
    return bad


def _num(s):
    s = s.replace("%", "")
    return float(s) if NUMBER.match(s) else np.nan


def make_long(frame, byvar):
    """btosMakeLong: stitch the two wordings of the AI questions, then reshape to one row per (byvar, question, period)."""
    frame = frame.copy()
    keys = ["questionid", "answerid", byvar]
    dcols = [c for c in frame.columns if re.fullmatch(r"d\d{6}", c)]
    ai = frame[frame["questionid"].isin([AI_CURRENT, AI_NEXT6MO])]
    new = ai[ai["question"].str.contains("business functions", regex=False)]
    old = ai[ai["question"].str.contains("goods or services", regex=False)]
    # merge 1:1 ... using `new', update: master (old wording) keeps its values, empty cells are filled from the new
    # wording; rows only in the new wording are added
    if old.duplicated(keys).any() or new.duplicated(keys).any():
        raise SystemExit("merge 1:1 would fail: keys not unique in the AI rows")
    m = old.merge(new, on=keys, how="outer", suffixes=("", "_new"), indicator=True)
    for c in [c for c in frame.columns if c not in keys]:
        if c + "_new" in m:
            fill = m[c].isna() | (m[c] == "")
            m.loc[fill, c] = m.loc[fill, c + "_new"]
    m = m[list(frame.columns)]
    rest = frame[~frame["questionid"].isin([AI_CURRENT, AI_NEXT6MO])]
    allrows = pd.concat([rest, m], ignore_index=True)
    # destring questionid, replace force; drop if missing(questionid)
    allrows = allrows[allrows["questionid"].map(lambda s: bool(NUMBER.match(s)))].copy()
    allrows["questionid"] = allrows["questionid"].map(lambda s: _cell_str(float(s)))
    allrows["answerid"] = allrows["answerid"].astype(str)
    allrows[byvar] = allrows[byvar].fillna("").astype(str)
    if allrows.duplicated(["answerid", "questionid", byvar]).any():
        raise SystemExit("reshape long would fail: q_a not unique")
    long = allrows.melt(id_vars=["answerid", "questionid", byvar], value_vars=dcols, var_name="date", value_name="d")
    long["d"] = long["d"].fillna("").astype(str).str.replace("%", "", regex=False)
    long["d_s"] = (long["d"] == "S").astype(float)
    long["d"] = long["d"].map(_num)
    long["ansid"] = long["answerid"].map(_num)
    if long["ansid"].isna().any():
        raise SystemExit("reshape wide would fail: answer id not a number")
    long["ansid"] = long["ansid"].astype(int)
    long["date"] = long["date"].str[1:]
    wide = long.pivot_table(index=[byvar, "questionid", "date"], columns="ansid", values=["d", "d_s"],
                            aggfunc="first", dropna=False)
    # keep only (byvar, question, date) cells that exist in the long table
    present = long.groupby([byvar, "questionid", "date"]).size().index
    wide = wide.reindex(present)
    cols = {}
    for k in sorted(long["ansid"].unique()):
        cols["d%d" % k] = wide[("d", k)]
        cols["d_s%d" % k] = wide[("d_s", k)]
    out = pd.DataFrame(cols).reset_index()
    out = out.rename(columns={byvar: "byvars"})
    out["year"] = out["date"].str[:4].astype(int)
    out["biweek"] = out["date"].str[4:6].astype(int).astype(float)
    # start_date = mdy(1,1,year) + (biweek-1)*14, as Stata days since 1 January 1960
    out["start_date"] = [(dt.date(y, 1, 1) - STATA_EPOCH).days + (b - 1) * 14 for y, b in zip(out["year"], out["biweek"])]
    # wdate = yw(year, biweek*2): Stata weeks since 1960w1, 52 weeks a year
    out["wdate"] = [52 * (y - 1960) + int(2 * b) - 1 for y, b in zip(out["year"], out["biweek"])]
    out = out.drop(columns="date")
    lead = ["byvars", "questionid", "year", "biweek", "start_date", "wdate"]
    out = out[lead + [c for c in out.columns if c not in lead]]
    return out.rename(columns={"byvars": byvar})


def clean_national(path):
    frame, names, header = read_first_sheet(path)
    frame, rename = collect_time_cols(frame)
    frame["state"] = "National"
    return make_long(frame, "state"), header_labels_agree(names, header, rename)


def clean_sector(path):
    frame, names, header = read_first_sheet(path)
    frame["sector"] = frame["sector"].map(lambda s: SECTOR_NAMES.get(s, ""))
    frame, rename = collect_time_cols(frame)
    return make_long(frame, "sector"), header_labels_agree(names, header, rename)


def wdate_str(w):
    """Stata %tw display of a weekly date."""
    w = int(w)
    return "%dw%d" % (1960 + w // 52, w % 52 + 1)


def drop_sectors(df):
    """dropSectors."""
    s = df["sector"]
    return df[~((s == "Utilities") | (s == "Agriculture") | s.str.contains("Management") | s.str.contains("Mining"))]
