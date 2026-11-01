# CareerOS Power BI showcase

*Draft. Chris will finish this README.*

This is Chris's Power BI analysis of the demo export of [CareerOS](https://github.com/crlittle20/careeros).
CareerOS is a job-search tool. The report asks one question: what happened to the postings a job seeker chose to pursue?

**Every number here is synthetic.** The data is CareerOS's demo export. No real job search is in it.

## Who did what

| Part | Who | Status |
|---|---|---|
| Data foundation: loading the export, a load check on every table, real date columns | Claude (AI) | Done, 2026-11-01 |
| Data-check cards: export identity, freshness, and integrity against the export's manifest | Claude (AI) | Done, 2026-11-01 |
| Page shell: title, starter table, label slicer, notes | Claude (AI) | Done, 2026-11-01 |
| This README | Claude (AI) | Draft |
| C1: the follow-through grouping column | Chris | To be written by Chris |
| C2, C3: two age columns | Chris | To be written by Chris |
| M1: pursued postings | Chris | To be written by Chris |
| M2-M4: their outcome groups (open with no application recorded; closed before an application was recorded; applications recorded) | Chris | To be written by Chris |
| M5: pay-stated share | Chris | To be written by Chris |
| M6: medians, such as days from label to close | Chris | To be written by Chris |

## How to open it

1. Install Power BI Desktop (Windows).
2. Clone or download this repository.
3. Open `report/CareerOS_Showcase.pbip` in Power BI Desktop.
4. If Desktop offers to upgrade the project to the TMDL format, choose **Don't upgrade**.
5. Go to **Transform data > Edit parameters**. Set **ExportFolder** to the full path of this repository's `data` folder.
   If you cloned it to `C:\careeros-powerbi-showcase`, the value is already right.
6. Select **Refresh**.

The identity card should read "demo data, analytics-1". The integrity card should read "OK".

## What is in this repository

- `data/`: the CareerOS demo export (13 CSV files and `manifest.json`), copied unchanged.
- `report/`: the Power BI project (`.pbip`, with its semantic model and report folders).
- `_setup/build_showcase_report.py`: the script that built the starting point of `report/`. It runs once and will not write over `report/`.
- `_setup/check_public.py`: a check to run before every commit.

## Before every commit

Power BI Desktop writes your local folder into `model.bim` when you change ExportFolder. Run this first:

```
python _setup/check_public.py
```

If it reports ExportFolder, run `python _setup/check_public.py --fix`. That puts the placeholder back. Then commit.

## Licence

MIT. See [LICENSE](LICENSE). The data and the reused code come from [CareerOS](https://github.com/crlittle20/careeros), also MIT.
