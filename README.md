# CareerOS Power BI showcase

This is Chris's Power BI analysis of the demo export of [CareerOS](https://github.com/crlittle20/careeros).
CareerOS is a job-search tool. The report asks one question: what happened to the postings a job seeker chose to pursue?

**Every number here is synthetic.** The data is CareerOS's demo export. No real job search is in it.

![The Pursued postings page on CareerOS demo data](screenshots/pursued_postings.png)

## What the page shows

A posting is *pursued* when the job seeker labelled it Apply or Stretch. Each pursued posting falls into exactly one
group, decided in this order:

1. **Applied:** an application was recorded.
2. **Dismissed:** the job seeker dismissed it in CareerOS without applying.
3. **Closed:** the posting closed before an application was recorded.
4. **Open:** still open, no application recorded.

The totals card counts each group (the four always add up to Pursued), the share of pursued postings that state
their pay, the median number of days from label to close for postings that closed unapplied, and the median days
open postings have been waiting since they were labelled. The Follow-through slicer filters the table only; the
totals stay fixed.

On this demo data, 5 postings are pursued: 4 applied and 1 open. None closed or was dismissed, so those two groups and
the median days to close are blank. The demo export is also dated a few days after the build, so the freshness card
shows a negative export age.

## Who did what

| Part | Who |
|---|---|
| C1: the `follow_through` grouping column (Power Query) | Chris |
| C2 `Days Since Label`, C3 `Days Label to Close`: two age columns (DAX) | Chris |
| M1 Pursued Postings, and the four group measures (Applied, Open, Closed, Dismissed) | Chris |
| M5 Pay Stated Share; M6 Median Days Label to Close; M7 Median Days Waiting (Open) | Chris |
| The page: totals card, Follow-through slicer, page filter, interactions, titles | Chris |
| Data foundation: loading the export, a load check on every table, real date columns | Claude (AI) |
| Data-check cards: export identity, freshness, and integrity against the export's manifest | Claude (AI) |
| Step-by-step guidance, checks of each result, the screenshot, this README | Claude (AI) |

Chris first wrote these calculations for a private report on their own CareerOS data, then rebuilt them here on the
demo data. The private report stays private.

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
- `screenshots/`: the page as built.
- `_setup/build_showcase_report.py`: the script that built the starting point of `report/`. It runs once and will not
  write over `report/`.
- `_setup/check_public.py`: a check to run before every commit.

## Before every commit

Power BI Desktop writes your local folder into `model.bim` when you change ExportFolder. Run this first:

```
python _setup/check_public.py
```

If it reports ExportFolder, run `python _setup/check_public.py --fix`. That puts the placeholder back. Then commit.

## Licence

MIT. See [LICENSE](LICENSE). The data and the reused code come from [CareerOS](https://github.com/crlittle20/careeros), also MIT.
