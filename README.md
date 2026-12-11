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

Chris first wrote these calculations for a private report on his own CareerOS data, then rebuilt them here on the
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
- `screenshots/`: the page as built, and the app's Discovery to application tab.
- `app/`: the code Copilot wrote for the app described below, with its own README.
- `_setup/build_showcase_report.py`: the script that built the starting point of `report/`. It runs once and will not
  write over `report/`.
- `_setup/check_public.py`: a check to run before every commit.

## Before every commit

Power BI Desktop writes your local folder into `model.bim` when you change ExportFolder. Run this first:

```
python _setup/check_public.py
```

If it reports ExportFolder, run `python _setup/check_public.py --fix`. That puts the placeholder back. Then commit.

## Also: an app on the same data (Power BI Desktop for Apps, preview)

Demo video (56 s): [LinkedIn post](https://www.linkedin.com/feed/update/urn:li:ugcPost:7536864849642012674/).
A comment on the same post covers the Discovery to application tab below.

CareerOS demo data also drives a small app built in **Power BI Desktop for Apps**, a Microsoft preview.
In that tool, GitHub Copilot writes a web app on top of a published Power BI semantic model. This app reads the same
Power Query grouping and DAX measures as the report page, so a total on a card leads back to the decision behind it.
The code Copilot wrote is in [`app/`](app/).

The app asks the same question as the report page: what happened to the postings the job seeker pursued? Its first tab
has six totals cards, a follow-through bar chart, the pursued postings table, and an "About this data" footer that shows
which export is loaded and whether its checks passed. Selecting a bar filters the table: in the demo below, the
Dismissed bar shows which posting left the open list, why it was dismissed, and which export supplied the record.

A demo followed one change made in CareerOS through to the app. Its screen captures come from several refreshes of the
same three synthetic exports:

1. At the start, 5 postings are pursued and 4 have an application recorded. The fifth (Cascade Health Data) is still open.
2. In CareerOS Demo Mode, that posting is dismissed for seniority and a new export is written. All 83 export checks pass.
3. In Power BI Desktop, the demo switches the export folder, refreshes the report and republishes the existing `CareerOS_Showcase` semantic model. The app reads that model on its next preview refresh.
4. After a refresh, the app shows Open 0 and Dismissed 1. Clicking the Dismissed bar shows Cascade with the reason "seniority".
5. The dismissal is undone in CareerOS and exported again. All 14 export files match the starting export byte for byte, including the manifest. After a republish and refresh, the app again shows 4 applied, 1 open and 0 dismissed.

The app's six cards, chart counts and posting values were checked against the export's CSV files. The check totals come
from the export's manifest, and "Loaded" is the actual refresh time.

A second tab, **Discovery to application**, shows how many postings in the app's export reached each step: 46
discovered, 42 evaluated, 21 qualified, 5 pursued and 4 with an application recorded. Each bar also shows its share of
the step before. "Pursued" is the same group as on the first tab, postings labelled Apply or Stretch, and is not
CareerOS's own recommendation. A line under the chart shows both: CareerOS recommended 5 of the 21 qualified postings,
and 4 of those were pursued, plus 1 that was not recommended (Cascade, the Stretch posting from the demo above). The
last two steps use the same DAX measures as the report. The first three, and the recommendation counts, come from a
query Copilot wrote that counts the export's evaluated, qualified and recommended flags. All of these counts were
checked against the export's CSV files. They are the same in all three of the demo's exports, because a dismissal
doesn't change them.

![The app's Discovery to application tab on CareerOS demo data](screenshots/app_discovery_to_application.png)

| Part | Who |
|---|---|
| The semantic model the app reads (this repository's model) | Chris and Claude (AI), as in the table above |
| The app's code | GitHub Copilot in Power BI Desktop for Apps |
| The prompts Copilot built the app from | Claude (AI) |
| GitHub sign-in, and the OK to publish the model | Chris |
| Checks of the app's values against the export files, the demo runs and the screen captures | Claude (AI) |

Notes:

- All job-search records and results are synthetic (CareerOS Demo Mode).
- The app's exports come from a newer Demo Mode run (export schema revision 3) than this repository's `data/` folder
  (revision 2). The pursued, applied and recommended counts are the same in both. The first three steps of the second
  tab differ: this repository's data has 45 discovered, 40 evaluated and 18 qualified.
- The app ran in the tool's local preview and is not published as a Fabric app. The files Copilot wrote are in `app/`.
  The tool's standard project template is not, so they don't build on their own.
- The export dates come from Demo Mode's fixed clock (2026-11-05). The "Loaded" time is the real refresh time.
- Power BI Desktop for Apps is a preview, so what it offers may change.

## Licence

MIT. See [LICENSE](LICENSE). The data and the reused code come from [CareerOS](https://github.com/crlittle20/careeros), also MIT.
