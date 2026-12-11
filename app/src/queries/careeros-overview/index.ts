import type { ManagedQueryFactoryParams } from "@microsoft/fabric-interaction-manager";
import { insertInteractionFilters } from "@/lib/query-factory";
import aboutDataQuery from "./about-data.dax?raw";
import followThroughQuery from "./follow-through.dax?raw";
import followThroughSpec from "./follow-through.json";
import kpiCardsQuery from "./kpi-cards.dax?raw";
import pursuedPostingsQuery from "./pursued-postings.dax?raw";

const connection = "careeros-showcase";

export const kpiCards = {
    connection,
    query: kpiCardsQuery,
    columnMetadata: {
        "[Pursued Postings]": {
            name: "PursuedPostings",
            displayName: "Pursued",
            format: "0",
        },
        "[Applications Recorded (Pursued)]": {
            name: "ApplicationsRecorded",
            displayName: "Applied",
            format: "0",
        },
        "[Open No Application Recorded]": {
            name: "OpenNoApplication",
            displayName: "Open, no application",
            format: "0",
        },
        "[Closed No Application Recorded]": {
            name: "ClosedNoApplication",
            displayName: "Closed, no application",
            format: "0",
        },
        "[Dismissed No Application Recorded]": {
            name: "DismissedNoApplication",
            displayName: "Dismissed, no application",
            format: "0",
        },
        "[Pay Stated Share (Pursued)]": {
            name: "PayStatedShare",
            displayName: "Pay stated",
            format: "0%",
        },
    },
} as const;

export const followThroughColumnMetadata = {
    "fact_job_evaluation[follow_through]": {
        name: "FollowThrough",
        displayName: "Follow-through",
    },
    "[Pursued Postings]": {
        name: "PursuedPostings",
        displayName: "Pursued postings",
        format: "0",
    },
} as const;

export function followThroughChart() {
    return {
        connection,
        query: followThroughQuery,
        columnMetadata: followThroughColumnMetadata,
        vegaLiteSpec: followThroughSpec,
    };
}

const pursuedPostingsColumnMetadata = {
    "[Employer]": {
        name: "Employer",
        displayName: "Employer",
    },
    "[Title]": {
        name: "Title",
        displayName: "Title",
    },
    "[Label]": {
        name: "Label",
        displayName: "Label",
    },
    "[Labelled]": {
        name: "Labelled",
        displayName: "Labelled",
        format: "yyyy-mm-dd",
    },
    "[Follow-through]": {
        name: "FollowThrough",
        displayName: "Follow-through",
    },
    "[Dismissal reason]": {
        name: "DismissalReason",
        displayName: "Dismissal reason",
    },
    "[Fit]": {
        name: "Fit",
        displayName: "Fit",
        format: "0.0",
    },
    "[Priority]": {
        name: "Priority",
        displayName: "Priority",
        format: "0.0",
    },
    "[Pay min]": {
        name: "PayMin",
        displayName: "Pay min",
        format: "#,##0",
    },
    "[Pay max]": {
        name: "PayMax",
        displayName: "Pay max",
        format: "#,##0",
    },
    "[Period]": {
        name: "Period",
        displayName: "Period",
    },
} as const;

export function pursuedPostings(
    { interactionFilters = [] }: ManagedQueryFactoryParams = {},
) {
    return {
        connection,
        query: insertInteractionFilters(
            pursuedPostingsQuery,
            interactionFilters,
            "/*__FILTER_ARGUMENTS__*/",
            "afterTable",
        ),
        columnMetadata: pursuedPostingsColumnMetadata,
    };
}

export const aboutData = {
    connection,
    query: aboutDataQuery,
    columnMetadata: {
        "[Export Name]": {
            name: "ExportName",
            displayName: "Export",
        },
        "[Export Created (UTC)]": {
            name: "ExportCreated",
            displayName: "Created (UTC)",
            format: "yyyy-mm-dd hh:nn",
        },
        "[Loaded Into Report (UTC)]": {
            name: "LoadedIntoReport",
            displayName: "Loaded (UTC)",
            format: "yyyy-mm-dd hh:nn",
        },
        "[Exporter Checks]": {
            name: "ExporterChecks",
            displayName: "Checks",
        },
        "[Integrity Status]": {
            name: "IntegrityStatus",
            displayName: "Integrity",
        },
    },
} as const;
