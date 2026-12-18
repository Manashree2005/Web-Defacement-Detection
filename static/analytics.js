
"use strict";

const el = id => document.getElementById(id);

let allRecords = [];

let filteredRecords = [];

let loading = false;

const charts = {};

const riskColors = {

    Low: "#4ade80",

    Medium: "#fbbf24",

    High: "#fb7185",

    Unknown: "#94a3b8"

};


// ==========================================
// NORMALIZE MONITORING RECORDS
// ==========================================

function normalizeRecord(record) {

    let result = record.result || {};

    if (typeof result === "string") {

        try {

            result = JSON.parse(result);

        } catch {

            result = {};

        }

    }

    const rawSimilarity =

        record.similarity ?? result.similarity;

    let similarity = null;

    if (

        rawSimilarity !== null &&

        rawSimilarity !== undefined &&

        rawSimilarity !== "" &&

        typeof rawSimilarity !== "boolean"

    ) {

        const value = Number(rawSimilarity);

        if (

            Number.isFinite(value) &&

            value >= 0 &&

            value <= 100

        ) {

            similarity = value;

        }

    }

    const rawRisk = String(

        record.risk_level ??

        result.risk_level ??

        "Unknown"

    ).toLowerCase();

    const risk = {

        low: "Low",

        medium: "Medium",

        high: "High"

    }[rawRisk] || "Unknown";

    const timestamp =

        record.checked_at ??

        result.checked_at ??

        record.scan_time ??

        "";

    const parsedTime = timestamp

        ? new Date(

            String(timestamp).replace(" ", "T")

        ).getTime()

        : NaN;

    return {

        id: record.id ?? record.monitoring_id ?? null,

        url: String(

            record.url ?? result.url ?? "Unknown website"

        ),

        status: String(

            record.detection_status ??

            result.status ??

            record.status ??

            "Unknown"

        ),

        risk,

        similarity,

        timestamp,

        time: parsedTime

    };

}


// ==========================================
// LOAD MONITORING DATA
// ==========================================

async function loadAnalytics() {

    if (loading) return;

    loading = true;

    el("refreshAnalytics").disabled = true;

    try {

        const response = await fetch(

            "/api/monitor/history",

            { cache: "no-store" }

        );

        if (!response.ok) {

            throw new Error("History API request failed.");

        }

        const payload = await response.json();

        const records =

            payload.result ??

            payload.history ??

            payload.data ??

            payload;

        if (!Array.isArray(records)) {

            throw new Error("Unexpected history API format.");

        }

        allRecords = records

            .filter(item => item && typeof item === "object")

            .map(normalizeRecord)

            .sort((a, b) =>

                (b.time || 0) - (a.time || 0)

            );

        updateWebsiteFilter();

        applyFilters();

        el("connectionStatus").textContent = "● Connected";

        el("connectionStatus").style.color = "#4ade80";

        el("analyticsMessage").textContent =

            `Loaded ${allRecords.length} available monitoring records.`;

        if (!window.Chart) {

            el("analyticsMessage").textContent +=

                " Chart.js unavailable; check your internet connection.";

        }

    } catch (error) {

        el("connectionStatus").textContent = "● Connection Error";

        el("connectionStatus").style.color = "#fb7185";

        el("analyticsMessage").textContent =

            error.message + " Previously loaded data may be stale.";

    } finally {

        loading = false;

        el("refreshAnalytics").disabled = false;

    }

}


// ==========================================
// WEBSITE FILTER
// ==========================================

function updateWebsiteFilter() {

    const select = el("websiteFilter");

    const previous = select.value;

    const websites = [

        ...new Set(allRecords.map(record => record.url))

    ].sort();

    select.replaceChildren(

        new Option("All Websites", "")

    );

    for (const website of websites) {

        select.add(new Option(website, website));

    }

    if (websites.includes(previous)) {

        select.value = previous;

    }

}


// ==========================================
// APPLY FILTERS
// ==========================================

function applyFilters() {

    const website = el("websiteFilter").value;

    const period = el("dateFilter").value;

    const cutoff = period === "all"

        ? null

        : Date.now() - Number(period) * 86400000;

    filteredRecords = allRecords.filter(record => {

        const websiteMatches =

            !website || record.url === website;

        const dateMatches =

            cutoff === null ||

            (

                Number.isFinite(record.time) &&

                record.time >= cutoff &&

                record.time <= Date.now()

            );

        return websiteMatches && dateMatches;

    });

    updateStatistics();

    updateCharts();

    updateWebsiteTable();

    updateTimeline();

    el("exportAnalytics").disabled =

        filteredRecords.length === 0;

}


// ==========================================
// AVERAGE SIMILARITY
// ==========================================

function averageSimilarity(records) {

    const values = records

        .map(record => record.similarity)

        .filter(value => value !== null);

    if (!values.length) return null;

    return values.reduce(

        (sum, value) => sum + value, 0

    ) / values.length;

}


function formatSimilarity(value) {

    return value === null

        ? "Unavailable"

        : value.toFixed(2) + "%";

}


// ==========================================
// STATISTICS CARDS
// ==========================================

function updateStatistics() {

    const records = filteredRecords;

    el("totalChecks").textContent = records.length;

    el("lowRisk").textContent = records.filter(

        record => record.risk === "Low"

    ).length;

    el("highRisk").textContent = records.filter(

        record => record.risk === "High"

    ).length;

    el("unknownChecks").textContent = records.filter(

        record => record.risk === "Unknown"

    ).length;

    const average = averageSimilarity(records);

    el("averageSimilarity").textContent =

        average === null ? "—" : average.toFixed(1) + "%";

    el("websiteCount").textContent = new Set(

        records.map(record => record.url)

    ).size;

}


// ==========================================
// GROUP DATA BY WEBSITE AND DATE
// ==========================================

function groupRecords(records, getKey) {

    const groups = new Map();

    for (const record of records) {

        const key = getKey(record);

        if (!groups.has(key)) {

            groups.set(key, []);

        }

        groups.get(key).push(record);

    }

    return groups;

}


function localDateKey(timestamp) {

    const date = new Date(timestamp);

    const year = date.getFullYear();

    const month = String(

        date.getMonth() + 1

    ).padStart(2, "0");

    const day = String(

        date.getDate()

    ).padStart(2, "0");

    return `${year}-${month}-${day}`;

}


// ==========================================
// CREATE OR UPDATE CHART
// ==========================================

function renderChart(id, type, data, options = {}) {

    if (!window.Chart) return;

    if (charts[id]) {

        charts[id].data = data;

        charts[id].update("none");

        return;

    }

    charts[id] = new Chart(el(id), {

        type,

        data,

        options: {

            responsive: true,

            maintainAspectRatio: false,

            animation: false,

            plugins: {

                legend: {

                    labels: {

                        color: "#cbd5e1"

                    }

                }

            },

            ...options

        }

    });

}


// ==========================================
// GENERATE ALL CHARTS
// ==========================================

function updateCharts() {

    const records = filteredRecords;

    const dated = records.filter(

        record => Number.isFinite(record.time)

    );

    const daily = groupRecords(

        dated,

        record => localDateKey(record.time)

    );

    const dates = [...daily.keys()].sort();

    const websites = groupRecords(

        records,

        record => record.url

    );

    const websiteNames = [...websites.keys()];

    const axes = {

        x: {

            ticks: { color: "#94a3b8" },

            grid: { color: "#26354a55" }

        },

        y: {

            beginAtZero: true,

            ticks: { color: "#94a3b8" },

            grid: { color: "#26354a55" }

        }

    };


    // SIMILARITY LINE CHART

    renderChart(

        "similarityChart",

        "line",

        {

            labels: dates,

            datasets: [{

                label: "Average Similarity (%)",

                data: dates.map(date =>

                    averageSimilarity(daily.get(date))

                ),

                borderColor: "#22d3ee",

                backgroundColor: "#22d3ee18",

                pointBackgroundColor: "#22d3ee",

                pointRadius: 5,

                borderWidth: 3,

                fill: true,

                tension: 0.3,

                spanGaps: false

            }]

        },

        {

            scales: {

                ...axes,

                y: {

                    ...axes.y,

                    min: 0,

                    max: 100

                }

            }

        }

    );


    // RISK DOUGHNUT CHART

    const risks = [

        "Low", "Medium", "High", "Unknown"

    ];

    renderChart(

        "riskChart",

        "doughnut",

        {

            labels: risks,

            datasets: [{

                data: risks.map(risk =>

                    records.filter(

                        record => record.risk === risk

                    ).length

                ),

                backgroundColor: risks.map(

                    risk => riskColors[risk]

                ),

                borderWidth: 0,

                hoverOffset: 8

            }]

        },

        {

            cutout: "70%"

        }

    );


    // DAILY ACTIVITY BAR CHART

    renderChart(

        "activityChart",

        "bar",

        {

            labels: dates,

            datasets: [

                {

                    label: "Recorded Checks",

                    data: dates.map(

                        date => daily.get(date).length

                    ),

                    backgroundColor: "#60a5fa",

                    borderRadius: 5

                },

                {

                    label: "High-risk Checks",

                    data: dates.map(date =>

                        daily.get(date).filter(

                            record => record.risk === "High"

                        ).length

                    ),

                    backgroundColor: "#fb7185",

                    borderRadius: 5

                }

            ]

        },

        { scales: axes }

    );


    // WEBSITE THREAT COMPARISON

    renderChart(

        "websiteChart",

        "bar",

        {

            labels: websiteNames,

            datasets: [{

                label: "High-risk Checks",

                data: websiteNames.map(name =>

                    websites.get(name).filter(

                        record => record.risk === "High"

                    ).length

                ),

                backgroundColor: "#fb7185",

                borderRadius: 5

            }]

        },

        {

            indexAxis: "y",

            scales: axes

        }

    );

}


// ==========================================
// WEBSITE SUMMARY TABLE
// ==========================================

function updateWebsiteTable() {

    const table = el("websiteTable");

    table.replaceChildren();

    const websites = groupRecords(

        filteredRecords,

        record => record.url

    );

    if (!websites.size) {

        const row = table.insertRow();

        const cell = row.insertCell();

        cell.colSpan = 5;

        cell.textContent = "No monitoring records available.";

        return;

    }

    for (const [url, records] of websites) {

        const row = table.insertRow();

        const latest = records.find(

            record => Number.isFinite(record.time)

        );

        const values = [

            url,

            records.length,

            formatSimilarity(averageSimilarity(records)),

            records.filter(

                record => record.risk === "High"

            ).length,

            latest?.risk || "Unknown"

        ];

        values.forEach((value, index) => {

            const cell = row.insertCell();

            cell.textContent = value;

            if (index === 4) {

                cell.style.color =

                    riskColors[value] || riskColors.Unknown;

            }

        });

    }

}


// ==========================================
// SECURITY TIMELINE
// ==========================================

function updateTimeline() {

    const container = el("securityTimeline");

    container.replaceChildren();

    if (!filteredRecords.length) {

        container.textContent =

            "No security activity recorded for these filters.";

        return;

    }

    for (const record of filteredRecords.slice(0, 15)) {

        const item = document.createElement("div");

        item.className =

            "timeline-item " + record.risk.toLowerCase();

        const title = document.createElement("h3");

        title.textContent = record.status;

        title.style.color = riskColors[record.risk];

        const website = document.createElement("p");

        website.textContent = record.url;

        const details = document.createElement("p");

        details.textContent =

            `Risk: ${record.risk} | Similarity: ` +

            formatSimilarity(record.similarity);

        const timestamp = document.createElement("p");

        timestamp.textContent =

            Number.isFinite(record.time)

                ? new Date(record.time).toLocaleString()

                : "Timestamp unavailable";

        item.append(

            title,

            website,

            details,

            timestamp

        );

        container.append(item);

    }

}


// ==========================================
// EXPORT FILTERED ANALYTICS TO CSV
// ==========================================

function csvCell(value) {

    let text = String(value ?? "");

    // Protect against spreadsheet formula injection.

    if (/^[\s]*[=+\-@]/.test(text) || /^[\t\r\n]/.test(text)) {

        text = "'" + text;

    }

    return '"' + text.replace(/"/g, '""') + '"';

}


function exportCSV() {

    const rows = [

        [

            "Website",

            "Detection Status",

            "Risk Level",

            "Similarity (%)",

            "Check Time"

        ],

        ...filteredRecords.map(record => [

            record.url,

            record.status,

            record.risk,

            record.similarity,

            record.timestamp

        ])

    ];

    const csv = rows.map(

        row => row.map(csvCell).join(",")

    ).join("\r\n");

    const blob = new Blob(

        ["\uFEFF", csv],

        { type: "text/csv;charset=utf-8;" }

    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download = "WEB_GUARD_AI_Analytics.csv";

    document.body.append(link);

    link.click();

    link.remove();

    setTimeout(

        () => URL.revokeObjectURL(url),

        1000

    );

}


// ==========================================
// INITIALIZE ANALYTICS DASHBOARD
// ==========================================

el("websiteFilter").addEventListener(

    "change", applyFilters

);

el("dateFilter").addEventListener(

    "change", applyFilters

);

el("refreshAnalytics").addEventListener(

    "click", loadAnalytics

);

el("exportAnalytics").addEventListener(

    "click", exportCSV

);

el("exportAnalytics").disabled = true;

loadAnalytics();

setInterval(() => {

    if (!document.hidden) {

        loadAnalytics();

    }

}, 15000);
