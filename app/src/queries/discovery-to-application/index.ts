import discoverySummaryQuery from "./discovery-summary.dax?raw";
import discoverySummarySpec from "./discovery-summary.json";

export function discoveryToApplication() {
    return {
        connection: "careeros-showcase",
        query: discoverySummaryQuery,
        columnMetadata: {
            "[Step]": {
                name: "Step",
                displayName: "Step",
            },
            "[Count]": {
                name: "Count",
                displayName: "Postings",
                format: "0",
            },
            "[PreviousStep]": {
                name: "PreviousStep",
                displayName: "Previous step",
            },
            "[PreviousCount]": {
                name: "PreviousCount",
                displayName: "Previous step postings",
                format: "0",
            },
            "[Recommended]": {
                name: "Recommended",
                displayName: "Recommended",
                format: "0",
            },
            "[Qualified]": {
                name: "Qualified",
                displayName: "Qualified",
                format: "0",
            },
            "[PursuedRecommended]": {
                name: "PursuedRecommended",
                displayName: "Pursued recommended",
                format: "0",
            },
            "[PursuedNotRecommended]": {
                name: "PursuedNotRecommended",
                displayName: "Pursued not recommended",
                format: "0",
            },
        },
        vegaLiteSpec: discoverySummarySpec,
    } as const;
}
