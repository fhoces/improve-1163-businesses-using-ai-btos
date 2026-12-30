# Improvement report: the author's Stata programs translated to Python, from the Census Bureau's workbooks

| | |
|---|---|
| Study | How Many Businesses Are Using AI? |
| Authors | Nathan Goldschlag (Economic Innovation Group), 2025 |
| Version used | Web article of 19 December 2025, https://agglomerations.substack.com/p/how-many-businesses-are-using-ai, with the author's repository https://github.com/EIG-Research/ai-btos at commit 0bb07e25 (18 December 2025) |
| Census score before | 3 of 6: licensed software: needs Stata; code and data are public |
| Census score after | 6 of 6: a translation to Python of the author's programs, run on the Census Bureau's published workbooks, gives 17.3 percent; mark "the main number is one published Census estimate, read through the author's full cleaning chain" |
| Date | 26 December 2026 |
| Done by | Claude Opus 5.5 (search, code, checks, report, and a second check by a separate agent), under the census project's improvement protocol |
| Cost | 4.09 dollars at API list prices: 2.08 for the searches, the code and its checks and 2.01 for the second check and this repository |

## 1. Summary
The author's programs and data are public, but the programs are written for Stata, which needs a paid license. This improvement translates the two programs on the path to the main number into Python and runs them on the Census Bureau's workbooks as the author downloaded them. The result is 17.3 percent of US businesses using AI in any business function, as printed, and the translation also gives the author's cleaned files and the data of the three figures, cell for cell.

## 2. What the authors published
- The article, a web page, with three charts and a link to the repository.
- The repository EIG-Research/ai-btos: three Stata programs, the Census Bureau's Business Trends and Outlook Survey (BTOS) workbooks of two downloads (9 and 18 December 2025), the cleaned files that the programs make, and the data of the three figures. The main number is printed by the second program and saved in no file. No log is in the repository.
- Searched on 26 December 2026 for anything newer: the repository's list of changes (the last change is of 18 December 2025, the version used) and a search of the organization's repositories on GitHub (no other repository on this survey).

## 3. What was improved
- **A translation of the cleaning program** (`code/btos.py`). It reads the first sheet of a BTOS workbook the way Stata does, names the period columns by their position as the author's program does, joins the two wordings of the AI questions (the survey changed its wording in November 2025), and reshapes the table to one row per question and period. Suppressed cells are flagged and set to missing, as in the author's program.
- **A translation of the figure program and of the printed numbers** (`code/run_all.py`). It makes the data of Figures 1 to 3, the national share under the new wording, and the two national shares under the old wording that the article cites.
- **Tests that must fail** (`test/run_tests.py`).

## 4. How it was checked
The choices and the match rule were written down before the first run. The rule: the number must round to the printed digits, because a margin of 4 percent would also pass the next survey period (17.2).

| Number | Article | This improvement |
|---|---|---|
| Businesses using AI in any business function, November 2025 | 17.3 | 17.3 |
| Using AI in producing goods or services, beginning of 2024 | 4.6 | 4.6 |
| Same, September 2025 | 10 | 10.0 |

- The author's cleaned files, national and by sector, for both downloads: the same rows and the same values in every cell (about 470,000 cells, no difference).
- The data of Figures 1, 2 and 3 in the repository: every cell equal (largest difference below one millionth).
- The period labels given by position equal those written in the header of each workbook.
- The earlier download gives the same 17.3 for the same period.
- Tests that must fail, and do: the next period gives 17.2; the answer "No" gives 71.6; period labels moved by one column fail the comparison with the author's files; a changed cell in a copy of a workbook fails the main check or the comparison.
- The run from a clean copy gives the same files.
- For information, not a check: the article says businesses expect "an expected increase nationally of about 4 percentage points". No line of the author's programs makes this number. From the same workbook, expected use minus current use is 3.8 points (21.1 against 17.3).

## 5. What it does not do
- It does not estimate anything from survey answers. The 17.3 is the Census Bureau's own weighted estimate for the period, as published in its workbook. The author's chain, and this one, read it out of the table without arithmetic.
- It translates only the parts of the cleaning program on the path to the article's numbers (national and sector files). The state, subsector, size and metropolitan files that the author's program also cleans are not translated.
- It does not use the standard errors that the Census Bureau publishes; the article cites them in a note.

## 6. Choices the paper does not state
- **Survey period.** The article gives one number and the author's program lists two periods. The article names no period for 17.3: "Early in November 2025" dates the change of wording. The improvement takes the first period with the new wording (collected 17 to 30 November 2025, reference dates 3 to 16 November), the only one collected in November; the next period was collected in December. This choice was made knowing both values. The next period gives 17.2, and the mean of both gives 17.25, which rounds to 17.3 only when halves round up. The author's Figures 1 and 3 call both periods together "the November survey".
- **Answer.** "Yes" alone, as the author's program; "Do not know" is neither added nor spread out.
- **Rounding.** Half up to one decimal.
- All choices with their place in the author's programs are in `out/choices.tsv`.

## 7. How to get the data
The inputs are the Census Bureau's public BTOS workbooks, filed in the author's repository (folder `data/raw/`, downloads of 9 and 18 December 2025) at commit 0bb07e25. The Census Bureau's download page is https://www.census.gov/hfp/btos/data_downloads. The author's cleaned files and figure data, in the same repository, are used as targets. This repository holds no data. `inputs/SOURCES.tsv` lists each file with its address and fingerprint (sha256).

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and openpyxl 3.1. Put the author's folders `data/` and `results/` in one folder, then, from the folder `improved/`:

```
python3 code/run_all.py <folder>
python3 test/run_tests.py <folder>
```

The first command writes `out/main.txt`, `out/checks.txt` and the cleaned tables and figure data in `out/tables/` (not kept in this repository, as they repeat the Census Bureau's tables). The second writes `out/tests.txt`. Each stops with a clear message when an input is missing.

## 9. Files
- `code/`: the translation (`btos.py`) and the command that runs everything (`run_all.py`).
- `test/`: the tests that must fail.
- `out/`: the main number, the checks, the tests that must fail and the choices.
- `inputs/SOURCES.tsv`: each input with its address and fingerprint.
- `log/`: the choices and checks written before the first run (`frozen.txt`) and the log of the run.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 6 of 6, does not change.
