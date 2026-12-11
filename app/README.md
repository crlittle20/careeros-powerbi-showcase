# The app's code

These are the files GitHub Copilot wrote for the app described in the main README, in the section "Also: an app on the
same data". Copilot wrote them in Power BI Desktop for Apps (a Microsoft preview), from prompts written by Claude (AI).
This is the app's latest version, with both tabs. The files are copied unchanged, except for one line: the published
semantic model's ID in `src/App.tsx` is replaced by `<semantic-model-id>`.

## What's here

- `src/App.tsx`: the app itself. It has two tabs:
  - **Follow-through:** the six totals cards, the follow-through bar chart (selecting a bar filters the table) and the
    pursued postings table.
  - **Discovery to application:** the chart of how many postings reached each step, and the line about CareerOS's
    recommendations.

  The "About this data" footer shows on both tabs.
- `src/queries/careeros-overview/`: the first tab's DAX queries (`kpi-cards.dax`, `follow-through.dax`,
  `pursued-postings.dax` and `about-data.dax`), the bar chart's Vega-Lite spec (`follow-through.json`), and `index.ts`,
  which names and formats each query's columns.
- `src/queries/discovery-to-application/`: the second tab's DAX query (`discovery-summary.dax`), its chart spec and
  `index.ts`.
- `src/queries/index.ts`: lists the queries for `App.tsx`.

The queries call the semantic model's measures by name, such as `[Pursued Postings]` and
`[Applications Recorded (Pursued)]`. Those measures are in this repository's model, under `report/`.

## What's not here

The app started from the tool's standard project template, which is Microsoft's and MIT-licensed. The template supplies
the build setup, the sign-in, the code that sends queries to the semantic model, and Microsoft's chart, card and table
components (the `@microsoft/` packages). None of it is copied here, so this folder doesn't build on its own.

Copilot also removed the template's starter screen and changed three template files. The changes are shown here
instead:

- In `rayfin/rayfin.yml`, the connection to the semantic model (both IDs replaced):

  ```yaml
  connectors:
    - name: careeros-showcase
      type: fabric-semanticmodel
      config:
        workspaceId: <workspace-id>
        itemId: <semantic-model-id>
      auth:
        type: delegated
      version: "1"
      operations:
        - name: executeQuery
  ```

- In `src/global.css`, the four follow-through colours:

  ```css
  --color-follow-through-applied: #338ced;
  --color-follow-through-open: #e76624;
  --color-follow-through-closed: #00a888;
  --color-follow-through-dismissed: #d28e05;
  ```

- In `src/lib/connectors.ts`, the lines that register the `careeros-showcase` connection. They use a type file the
  tool generated, `rayfin/connectors/careeros-showcase/schema.ts`.

## Who did what

| Part | Who |
|---|---|
| The code in this folder | GitHub Copilot in Power BI Desktop for Apps |
| The prompts Copilot wrote it from | Claude (AI) |
| Checks of the app's values against the export files | Claude (AI) |
