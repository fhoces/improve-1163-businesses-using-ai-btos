# Improvement of "How Many Businesses Are Using AI?" (Goldschlag)

Economic Innovation Group, web article of 19 December 2025.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: a translation to Python, written by the
census project, of the author's Stata programs, run on the Census Bureau's published survey workbooks. It gives the article's 17.3 percent of US
businesses using AI in any business function, and the author's cleaned files and figure data cell for cell. Everything is in `improved/`. It holds
none of the author's materials and no data: no workbook, no cleaned file, no figure data, no text of the article.

## Where to get the original materials

- **The article**: https://agglomerations.substack.com/p/how-many-businesses-are-using-ai
- **The author's repository** (Stata programs, the Census Bureau's workbooks as downloaded on 9 and 18 December 2025, the cleaned files and the
  figure data): https://github.com/EIG-Research/ai-btos, commit 0bb07e25445d5a274994deee956f384de9e49a95. The files used are listed with their
  fingerprints (sha256) in `improved/inputs/SOURCES.tsv`.
- **The Census Bureau's Business Trends and Outlook Survey (BTOS)**, public: https://www.census.gov/hfp/btos/data_downloads. Later releases may
  change past values; the improvement uses the two downloads filed in the author's repository.

## Running

Python 3.11 with pandas, numpy and openpyxl. Copy the folders `data/` and `results/` of the author's repository into `improved/inputs/`, then from
`improved/`:

    python3 code/run_all.py inputs      # a few seconds; writes out/main.txt, out/checks.txt and out/tables/
    python3 test/run_tests.py inputs    # changes that must break the checks; writes out/tests.txt
