import { useState } from "react";
import { DataGrid } from "@microsoft/fabric-datagrid";
import type { CellValue, GridColumnDef } from "@microsoft/fabric-datagrid";
import { KpiCard, VegaVisual } from "@microsoft/fabric-visuals";
import { convertDataTableToRows } from "@microsoft/fabric-visuals-core";
import type { KeyboardEvent, ReactNode } from "react";
import { InteractionManager } from "@microsoft/fabric-interaction-manager";
import type { DataTable } from "@microsoft/fabric-visuals-core";
import { InteractionManagerProvider, useManagedInteractionSource } from "@microsoft/fabric-interaction-manager/react";
import { useQueryFactoryTarget } from "@/hooks/use-query-factory-target";
import { useSemanticModelQuery } from "@/hooks/use-semantic-model-query";
import { useThemeContext } from "@/hooks/theme.context";
import { toDataTable } from "@/lib/to-data-table";
import {
    aboutData,
    discoveryToApplication,
    followThroughChart,
    followThroughColumnMetadata,
    kpiCards,
    pursuedPostings,
} from "@/queries";

const FOLLOW_THROUGH_ORDER = [
    "Applied (recorded)",
    "Open, no application recorded",
    "Closed, no application recorded",
    "Dismissed, no application recorded",
] as const;

const DISCOVERY_STEPS = [
    "Discovered",
    "Evaluated",
    "Qualified",
    "Pursued",
    "Applied",
] as const;

type DashboardPage = "follow-through" | "discovery-to-application";

const FOLLOW_THROUGH_STYLES = {
    applied: {
        card: "border-t-follow-through-applied",
        dot: "bg-follow-through-applied",
    },
    open: {
        card: "border-t-follow-through-open",
        dot: "bg-follow-through-open",
    },
    closed: {
        card: "border-t-follow-through-closed",
        dot: "bg-follow-through-closed",
    },
    dismissed: {
        card: "border-t-follow-through-dismissed",
        dot: "bg-follow-through-dismissed",
    },
} as const;

const KPI_CARDS = [
    { title: "Pursued", column: "PursuedPostings", format: "0", blankAsZero: true },
    { title: "Applied", column: "ApplicationsRecorded", format: "0", blankAsZero: true, status: "applied" },
    { title: "Open, no application", column: "OpenNoApplication", format: "0", blankAsZero: true, status: "open" },
    { title: "Closed, no application", column: "ClosedNoApplication", format: "0", blankAsZero: true, status: "closed" },
    { title: "Dismissed, no application", column: "DismissedNoApplication", format: "0", blankAsZero: true, status: "dismissed" },
    { title: "Pay stated", column: "PayStatedShare", format: "0%", blankAsZero: false },
] as const;

const ABOUT_FIELDS = [
    { label: "Export", column: "ExportName" },
    { label: "Created (UTC)", column: "ExportCreated" },
    { label: "Loaded (UTC)", column: "LoadedIntoReport" },
    { label: "Checks", column: "ExporterChecks" },
    { label: "Integrity", column: "IntegrityStatus" },
] as const;

const POSTINGS_GRID_COLUMNS: GridColumnDef[] = [
    { id: "Employer", header: "Employer", width: 130, minWidth: 125, sortable: true },
    { id: "Title", header: "Title", width: 110, minWidth: 105, sortable: true },
    { id: "Label", header: "Label", width: 80, minWidth: 75, sortable: true },
    { id: "Labelled", header: "Labelled", width: 140, minWidth: 135, sortable: true },
    { id: "FollowThrough", header: "Follow-through", width: 155, minWidth: 150, sortable: true },
    { id: "DismissalReason", header: "Dismissal reason", width: 150, minWidth: 145, sortable: true },
    { id: "Fit", header: "Fit", width: 70, minWidth: 65, sortable: true, numericStyling: true },
    { id: "Priority", header: "Priority", width: 90, minWidth: 85, sortable: true, numericStyling: true },
    { id: "PayMin", header: "Pay min", width: 110, minWidth: 105, sortable: true, numericStyling: true },
    { id: "PayMax", header: "Pay max", width: 110, minWidth: 105, sortable: true, numericStyling: true },
    { id: "Period", header: "Period", width: 100, minWidth: 95, sortable: true },
].map((column) => ({
    ...column,
    cellRenderer: (value: CellValue) => renderPostingsCell(column.id, value),
}));

const interactionConfiguration = {
    semanticModelId: "<semantic-model-id>",
    fields: {
        FollowThrough: {
            table: "fact_job_evaluation",
            column: "follow_through",
            dataType: "string",
        },
    },
    components: {
        followThroughChart: {
            kind: "visual",
            selectableFields: ["FollowThrough"],
            sourceEffect: "filter",
            canFilter: true,
            canHighlight: false,
        },
        postingsGrid: {
            kind: "grid",
            selectableFields: [],
            canFilter: true,
            canHighlight: false,
        },
    },
    rules: [
        {
            sourceId: "followThroughChart",
            targetId: "postingsGrid",
            targetEffect: "filter",
        },
    ],
} as const;

function getCellValue(table: DataTable, columnName: string): unknown {
    const columnIndex = table.columns.findIndex((column) => column.name === columnName);
    if (columnIndex < 0 || table.rows.length === 0) return undefined;
    return table.rows[0][columnIndex];
}

function getRowCellValue(table: DataTable, row: unknown[], columnName: string): unknown {
    const columnIndex = table.columns.findIndex((column) => column.name === columnName);
    return columnIndex < 0 ? undefined : row[columnIndex];
}

function getDiscoverySummary(table: DataTable) {
    const stepRows = DISCOVERY_STEPS.map((step) =>
        table.rows.find((row) => getRowCellValue(table, row, "Step") === step),
    );
    const rows = stepRows.filter((row): row is unknown[] => row !== undefined);
    if (rows.length !== DISCOVERY_STEPS.length) return undefined;

    const counts = rows.map((row) => {
        const value = getRowCellValue(table, row, "Count");
        return value === null ? 0 : typeof value === "number" ? value : undefined;
    });
    if (!counts.every((count): count is number => typeof count === "number")) return undefined;

    const summaryRow = rows[0];
    if (!summaryRow) return undefined;
    const summaryValue = (columnName: string) => {
        const value = getRowCellValue(table, summaryRow, columnName);
        return value === null ? 0 : typeof value === "number" ? value : undefined;
    };
    const recommended = summaryValue("Recommended");
    const qualified = summaryValue("Qualified");
    const pursuedRecommended = summaryValue("PursuedRecommended");
    const pursuedNotRecommended = summaryValue("PursuedNotRecommended");
    if (
        recommended === undefined
        || qualified === undefined
        || pursuedRecommended === undefined
        || pursuedNotRecommended === undefined
    ) {
        return undefined;
    }

    return {
        hasIncreasingStep: counts.some(
            (count, index) => index > 0 && count > counts[index - 1],
        ),
        recommended,
        qualified,
        pursuedRecommended,
        pursuedNotRecommended,
        stepCounts: counts,
    };
}

function getCountValue(value: unknown, isLoading: boolean): number | string {
    if (typeof value === "number") return value;
    if (value === null) return 0;
    return isLoading ? "Loading..." : "Unavailable";
}

function formatUtcDateTime(value: string): string {
    return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(value)
        ? `${value.slice(0, 10)} ${value.slice(11, 16)}`
        : value;
}

function getAboutValue(value: unknown, dateTime = false): string {
    if (typeof value === "string") return dateTime ? formatUtcDateTime(value) : value;
    if (typeof value === "number") return String(value);
    if (value instanceof Date) {
        const isoValue = value.toISOString();
        return dateTime ? formatUtcDateTime(isoValue) : isoValue;
    }
    return value === null ? "—" : "Unavailable";
}

function renderPostingsCell(columnId: string, value: CellValue): ReactNode {
    if (value === null || value === undefined) return null;
    if (columnId === "FollowThrough" && typeof value === "string") {
        const statusStyle = value === "Applied (recorded)"
            ? FOLLOW_THROUGH_STYLES.applied
            : value === "Open, no application recorded"
                ? FOLLOW_THROUGH_STYLES.open
                : value === "Closed, no application recorded"
                    ? FOLLOW_THROUGH_STYLES.closed
                    : value === "Dismissed, no application recorded"
                        ? FOLLOW_THROUGH_STYLES.dismissed
                        : undefined;
        return (
            <span className="inline-flex items-center gap-2 whitespace-normal break-words">
                {statusStyle && <span aria-hidden="true" className={`h-2 w-2 shrink-0 rounded-full ${statusStyle.dot}`} />}
                {value}
            </span>
        );
    }
    if (columnId === "Labelled" && typeof value === "string") {
        return <span className="whitespace-nowrap">{value.slice(0, 10)}</span>;
    }
    if ((columnId === "PayMin" || columnId === "PayMax") && typeof value === "number") {
        return (
            <span className="whitespace-nowrap">
                {new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(value)}
            </span>
        );
    }
    if ((columnId === "Fit" || columnId === "Priority") && typeof value === "number") {
        return (
            <span className="whitespace-nowrap">
                {new Intl.NumberFormat("en-US", {
                    minimumFractionDigits: 1,
                    maximumFractionDigits: 1,
                }).format(value)}
            </span>
        );
    }
    return <span className="whitespace-normal break-words">{String(value)}</span>;
}

function completeFollowThroughGroups(table: DataTable): DataTable | undefined {
    const groupIndex = table.columns.findIndex((column) => column.name === "FollowThrough");
    const countIndex = table.columns.findIndex((column) => column.name === "PursuedPostings");
    if (groupIndex < 0 || countIndex < 0) return undefined;

    const counts = new Map<string, number>();
    for (const row of table.rows) {
        const group = row[groupIndex];
        const count = row[countIndex];
        if (typeof group !== "string" || (count !== null && typeof count !== "number")) {
            return undefined;
        }
        counts.set(group, count ?? 0);
    }

    return {
        columns: table.columns,
        rows: FOLLOW_THROUGH_ORDER.map((group) => [group, counts.get(group) ?? 0]),
    };
}

function DiscoveryToApplicationPage() {
    const { theme } = useThemeContext();
    const query = discoveryToApplication();
    const result = useSemanticModelQuery(query);
    const table = result.data?.status === "success"
        ? toDataTable(result.data.table, query.columnMetadata)
        : undefined;
    const summary = table ? getDiscoverySummary(table) : undefined;
    const queryError = result.error?.message
        ?? (result.data?.status === "error" ? result.data.error.message : undefined);

    return (
        <section
            aria-labelledby="discovery-page-title"
            className="space-y-5"
            id="panel-discovery-to-application"
            role="tabpanel"
            tabIndex={0}
        >
            <header className="space-y-2">
                <h2
                    className="font-page-title text-page-title text-emphasis-foreground"
                    id="discovery-page-title"
                >
                    From discovery to application
                </h2>
                <p className="font-page-subtitle text-page-subtitle text-muted-foreground">
                    How many postings reached each step in this CareerOS demo export. Every number is synthetic.
                </p>
            </header>

            {queryError ? (
                <p className="text-200 text-destructive" role="alert">
                    Discovery-to-application data unavailable: {queryError}
                </p>
            ) : table && summary ? (
                <>
                    <VegaVisual
                        header={{ title: "Postings at each step" }}
                        spec={query.vegaLiteSpec}
                        data={table}
                        theme={theme}
                        style={{ height: 360 }}
                    />
                    {summary.hasIncreasingStep && (
                        <p className="text-200 text-muted-foreground">
                            In this export a step is larger than the one before it, so the steps are not nested.
                        </p>
                    )}
                    <p className="text-300 text-foreground">
                        CareerOS recommended {summary.recommended} of the {summary.qualified} qualified postings.
                        {" "}Pursued: {summary.pursuedRecommended} of those, plus {summary.pursuedNotRecommended} not recommended.
                    </p>
                </>
            ) : (
                <div className="flex h-80 items-center justify-center rounded-xl border bg-card text-300 text-muted-foreground">
                    {result.isLoading
                        ? "Loading discovery-to-application..."
                        : "Discovery-to-application data returned an unexpected result shape."}
                </div>
            )}
        </section>
    );
}

function Dashboard() {
    const { theme } = useThemeContext();
    const [activePage, setActivePage] = useState<DashboardPage>("follow-through");
    const chartSource = useManagedInteractionSource("followThroughChart");
    const kpiResult = useSemanticModelQuery(kpiCards);
    const chartResult = useSemanticModelQuery(followThroughChart());
    const aboutResult = useSemanticModelQuery(aboutData);
    const postingsResult = useQueryFactoryTarget("postingsGrid", pursuedPostings, {});

    const kpiTable = kpiResult.data?.status === "success"
        ? toDataTable(kpiResult.data.table, kpiCards.columnMetadata)
        : undefined;
    const chartTable = chartResult.data?.status === "success"
        ? completeFollowThroughGroups(toDataTable(
            chartResult.data.table,
            followThroughColumnMetadata,
        ))
        : undefined;
    const aboutTable = aboutResult.data?.status === "success"
        ? toDataTable(aboutResult.data.table, aboutData.columnMetadata)
        : undefined;
    const hasPostingsData = postingsResult.status === "ready"
        || postingsResult.status === "refreshing"
        || postingsResult.status === "refresh-error";

    const queryErrors = [
        kpiResult.error?.message
            ?? (kpiResult.data?.status === "error" ? kpiResult.data.error.message : undefined),
        chartResult.error?.message
            ?? (chartResult.data?.status === "error" ? chartResult.data.error.message : undefined),
        aboutResult.error?.message
            ?? (aboutResult.data?.status === "error" ? aboutResult.data.error.message : undefined),
    ].filter((message): message is string => message !== undefined);
    const chartShapeError = chartResult.data?.status === "success" && chartTable === undefined
        ? "The chart query returned an unexpected result shape."
        : undefined;
    const handlePageTabKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
        event.preventDefault();
        const nextPage = activePage === "follow-through"
            ? "discovery-to-application"
            : "follow-through";
        setActivePage(nextPage);
        requestAnimationFrame(() => document.getElementById(`page-tab-${nextPage}`)?.focus());
    };

    return (
        <main className="min-h-screen bg-background px-5 py-8 text-foreground md:px-8">
            <div className="mx-auto w-full max-w-7xl space-y-6">
                <header className="space-y-2">
                    <h1 className="font-page-title text-page-title text-emphasis-foreground">
                        What happened to the jobs I pursued
                    </h1>
                    <p className="font-page-subtitle text-page-subtitle text-muted-foreground">
                        CareerOS demo export. Every number is synthetic. Pursued = postings CareerOS labelled Apply or Stretch.
                    </p>
                </header>

                <nav aria-label="Dashboard pages" className="border-b border-border">
                    <div className="-mb-px flex gap-2" role="tablist">
                        <button
                            aria-controls="panel-follow-through"
                            aria-selected={activePage === "follow-through"}
                            className={activePage === "follow-through"
                                ? "border-b-2 border-brand px-4 py-2 text-300 font-semibold text-foreground"
                                : "border-b-2 border-transparent px-4 py-2 text-300 text-muted-foreground hover:text-foreground"}
                            id="page-tab-follow-through"
                            onClick={() => setActivePage("follow-through")}
                            onKeyDown={handlePageTabKeyDown}
                            role="tab"
                            tabIndex={activePage === "follow-through" ? 0 : -1}
                            type="button"
                        >
                            Follow-through
                        </button>
                        <button
                            aria-controls="panel-discovery-to-application"
                            aria-selected={activePage === "discovery-to-application"}
                            className={activePage === "discovery-to-application"
                                ? "border-b-2 border-brand px-4 py-2 text-300 font-semibold text-foreground"
                                : "border-b-2 border-transparent px-4 py-2 text-300 text-muted-foreground hover:text-foreground"}
                            id="page-tab-discovery-to-application"
                            onClick={() => setActivePage("discovery-to-application")}
                            onKeyDown={handlePageTabKeyDown}
                            role="tab"
                            tabIndex={activePage === "discovery-to-application" ? 0 : -1}
                            type="button"
                        >
                            Discovery to application
                        </button>
                    </div>
                </nav>

                {activePage === "follow-through" ? (
                    <div
                        aria-labelledby="page-tab-follow-through"
                        className="space-y-6"
                        id="panel-follow-through"
                        role="tabpanel"
                        tabIndex={0}
                    >
                <section aria-label="Pursued posting summary" className="grid auto-rows-fr grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
                    {KPI_CARDS.map((card) => {
                        const rawValue = kpiTable ? getCellValue(kpiTable, card.column) : undefined;
                        const metricValue = card.blankAsZero
                            ? getCountValue(rawValue, kpiResult.isLoading)
                            : typeof rawValue === "number"
                                ? rawValue
                                : rawValue === null
                                    ? null
                                    : kpiResult.isLoading ? "Loading..." : "Unavailable";
                        const cardStyle = "status" in card
                                ? FOLLOW_THROUGH_STYLES[card.status]
                                : undefined;

                        return (
                            <KpiCard
                                key={card.column}
                                header={{ title: card.title }}
                                theme={theme}
                                callout={{ metric: { value: metricValue, format: card.format } }}
                                className="h-full"
                                containerRootClassName="h-full [&_h4]:min-h-12 [&_h4]:overflow-visible [&_h4]:text-clip [&_h4]:whitespace-normal [&_h4]:break-words"
                                containerClassName={cardStyle
                                    ? `border-t-4 ${cardStyle.card}`
                                    : undefined}
                            />
                        );
                    })}
                </section>

                {queryErrors.map((message, index) => (
                    <p key={`${index}-${message}`} className="text-200 text-destructive" role="alert">
                        {message}
                    </p>
                ))}

                <section aria-label="Follow-through chart">
                    {chartTable ? (
                        <VegaVisual
                            header={{ title: "Follow-through" }}
                            spec={followThroughChart().vegaLiteSpec}
                            data={chartTable}
                            theme={theme}
                            style={{ height: 280 }}
                            selections={chartSource.selections}
                            selectableFields={chartSource.selectableFields}
                            onInteraction={chartSource.onInteraction}
                        />
                    ) : (
                        <div className="flex h-72 items-center justify-center rounded-xl border bg-card text-300 text-muted-foreground">
                            {chartShapeError
                                ?? (chartResult.isLoading ? "Loading follow-through..." : "Follow-through chart unavailable.")}
                        </div>
                    )}
                    {chartSource.error && (
                        <p className="mt-2 text-200 text-destructive" role="alert">
                            {chartSource.error.message}
                        </p>
                    )}
                </section>

                <section aria-label="Pursued postings">
                    {hasPostingsData ? (
                        <DataGrid
                            header={{ title: "Pursued postings" }}
                            data={convertDataTableToRows(postingsResult.data)}
                            columns={POSTINGS_GRID_COLUMNS}
                            theme={theme}
                            containerRootClassName="h-120"
                            defaultSort={[
                                { columnId: "Labelled", direction: "desc" },
                                { columnId: "Employer", direction: "asc" },
                            ]}
                            capabilities={{ disableFiltering: true }}
                        />
                    ) : (
                        <div className="flex h-120 items-center justify-center rounded-xl border bg-card text-300 text-muted-foreground">
                            {postingsResult.status === "loading"
                                ? "Loading pursued postings..."
                                : postingsResult.status === "error"
                                    ? `Pursued postings unavailable: ${postingsResult.error.message}`
                                    : "Pursued postings unavailable."}
                        </div>
                    )}
                    {postingsResult.status === "refresh-error" && (
                        <p className="mt-2 text-200 text-destructive" role="alert">
                            Could not update this table; the retained rows are stale. {postingsResult.error.message}
                        </p>
                    )}
                </section>
                    </div>
                ) : (
                    <DiscoveryToApplicationPage />
                )}

                <footer className="rounded-xl border bg-card p-5">
                    <h2 className="font-visual-title text-visual-title text-emphasis-foreground">
                        About this data
                    </h2>
                    {aboutTable ? (
                        <dl className="mt-4 grid grid-cols-2 gap-4 md:grid-cols-5">
                            {ABOUT_FIELDS.map((field) => (
                                <div key={field.column} className="min-w-0">
                                    <dt className="text-200 text-muted-foreground">{field.label}</dt>
                                    <dd className="mt-1 break-words text-300 font-medium">
                                        {getAboutValue(
                                            getCellValue(aboutTable, field.column),
                                            field.column === "ExportCreated" || field.column === "LoadedIntoReport",
                                        )}
                                    </dd>
                                </div>
                            ))}
                        </dl>
                    ) : (
                        <p className="mt-3 text-200 text-muted-foreground">
                            {aboutResult.isLoading
                                ? "Loading export details..."
                                : "Export details unavailable."}
                        </p>
                    )}
                </footer>
            </div>
        </main>
    );
}

function App() {
    const [manager] = useState(() => new InteractionManager(interactionConfiguration));

    return (
        <InteractionManagerProvider manager={manager}>
            <Dashboard />
        </InteractionManagerProvider>
    );
}

export default App;
