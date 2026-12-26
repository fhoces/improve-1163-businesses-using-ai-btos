# How Many Businesses Are Using AI? (Goldschlag, 2025): the author's Stata programs in Python

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/btos.py`: the cleaning program (`0_config.do` and the national and sector parts of `1_clean_btos.do`): reads a BTOS workbook as Stata's
  `import excel` does, names the period columns by position, joins the two wordings of the AI questions, and reshapes to one row per question and period.
- `code/run_all.py`: runs the cleaning on both downloads, makes the data of Figures 1 to 3 and the numbers printed in the article
  (`2_btos_ai.do`), and compares everything with the author's cleaned files and figure data. Writes `out/main.txt` and `out/checks.txt`.
- `test/run_tests.py`: changes that must make a check fail (next period, answer "No", period labels moved by one column, planted cells).
- `inputs/SOURCES.tsv`: each input file of the author's repository, with its address and sha256.
- `log/frozen.txt`: the choices and checks written before the first run.
- `out/choices.tsv`: every choice the article leaves open, with its place in the article or the programs.

Run from this folder: `python3 code/run_all.py inputs`, then `python3 test/run_tests.py inputs`.
