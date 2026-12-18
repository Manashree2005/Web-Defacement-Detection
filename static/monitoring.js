
"use strict";

const $ = id => document.getElementById(id);

let previewToken = null;

const titles = {
    overview: "Monitoring Overview",
    baselines: "Trusted Baselines",
    live: "Live Website Monitoring",
    history: "Monitoring History",
    alerts: "Security Alert Center"
};


// ==========================================
// THEME PERSISTENCE
// ==========================================

try {

    document.documentElement.dataset.theme =
        localStorage.getItem("wg-theme") || "cyan";

} catch (error) {

    document.documentElement.dataset.theme = "cyan";

}


// ==========================================
// API CONNECTION
// ==========================================

async function api(path, data) {

    const options = data === undefined
        ? {}
        : {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        };

    const response = await fetch(
        "/api/monitor/" + path,
        options
    );

    const payload = await response.json();

    if (!response.ok || payload.status !== "success") {

        throw new Error(
            payload.message || "Request failed."
        );

    }

    return payload.result;

}


function message(text, error = false) {

    $("monitorMessage").textContent = text;

    $("monitorMessage").style.color =
        error ? "#fb7185" : "var(--monitor-accent)";

}


async function runTask(button, task) {

    button.disabled = true;

    message("Processing request...");

    try {

        await task();

    } catch (error) {

        message(error.message, true);

    } finally {

        button.disabled = false;

    }

}


// ==========================================
// PAGE NAVIGATION
// ==========================================

function navigate(page) {

    if (!titles[page]) return;

    document.querySelectorAll(".monitor-page")
        .forEach(section => {

            section.hidden = section.id !== page;

        });

    document.querySelectorAll(".monitor-sidebar button")
        .forEach(button => {

            button.classList.toggle(
                "active",
                button.dataset.page === page
            );

        });

    $("pageTitle").textContent = titles[page];

}


document.querySelectorAll("[data-page]")
    .forEach(button => {

        button.addEventListener("click", () => {

            navigate(button.dataset.page);

        });

    });


// ==========================================
// SAFE CONTENT RENDERING
// ==========================================

function element(tag, text, className = "") {

    const node = document.createElement(tag);

    node.textContent = text ?? "";

    node.className = className;

    return node;

}


function riskClass(risk) {

    const allowed = ["high", "medium", "low"];

    const value = String(risk).toLowerCase();

    return "risk-" + (
        allowed.includes(value) ? value : "unknown"
    );

}


function riskColor(risk) {

    return ({
        High: "#fb7185",
        Medium: "#fbbf24",
        Low: "#4ade80"
    })[risk] || "#94a3b8";

}


// ==========================================
// MONITORING STATISTICS
// ==========================================

async function loadStatistics() {

    const stats = await api("statistics");

    $("registeredCount").textContent =
        stats.registered_websites;

    $("checkCount").textContent =
        stats.total_checks;

    $("safeCount").textContent =
        stats.low_risk_checks;

    $("alertCount").textContent =
        stats.high_risk_alerts;

}


// ==========================================
// BASELINE LIST
// ==========================================

async function loadBaselines() {

    const records = await api("baselines");

    const list = $("baselineList");

    const select = $("websiteSelect");

    const previous = select.value;

    list.replaceChildren();

    select.replaceChildren();

    select.add(new Option(
        "Select a registered website",
        ""
    ));

    if (!records.length) {

        list.append(
            element("p", "No trusted websites registered.")
        );

    }

    for (const record of records) {

        const card = element(
            "article", "", "monitor-record"
        );

        card.append(

            element("h3", record.title || "Untitled"),

            element("p", record.url),

            element(
                "small",
                "Registered: " + record.created_at
            )

        );

        list.append(card);

        select.add(new Option(
            record.title + " — " + record.url,
            record.url
        ));

    }

    if (records.some(record => record.url === previous)) {

        select.value = previous;

    }

}


// ==========================================
// PREVIEW WEBSITE
// ==========================================

$("previewButton").onclick = () => runTask(

    $("previewButton"),

    async () => {

        previewToken = null;

        $("previewArea").hidden = true;

        $("approved").checked = false;

        if (!$("authorized").checked) {

            throw new Error(
                "Confirm website monitoring authorization."
            );

        }

        const result = await api("preview", {

            url: $("baselineUrl").value.trim(),

            authorized: true

        });

        previewToken = result.token;

        $("previewTitle").textContent = result.title;

        $("previewUrl").textContent =
            "Final URL: " + result.final_url;

        $("previewContent").textContent =
            result.description + "\n\n" + result.text;

        $("previewArea").hidden = false;

        message("Review the retrieved website content.");

    }

);


// ==========================================
// REGISTER TRUSTED BASELINE
// ==========================================

$("registerButton").onclick = () => runTask(

    $("registerButton"),

    async () => {

        if (!$("approved").checked || !previewToken) {

            throw new Error(
                "Review and approve the website snapshot."
            );

        }

        const token = previewToken;

        previewToken = null;

        const result = await api("register", {

            token: token,

            approved: true

        });

        $("previewArea").hidden = true;

        $("approved").checked = false;

        await refreshAll();

        message(result.message);

    }

);


// ==========================================
// LIVE INTEGRITY CHECK
// ==========================================

$("checkButton").onclick = () => runTask(

    $("checkButton"),

    async () => {

        $("integrityResult").hidden = true;

        const url = $("websiteSelect").value;

        if (!url) {

            throw new Error(
                "Select a registered website."
            );

        }

        const result = await api("check", { url });

        renderResult(result);

        await refreshAll();

        message("Integrity check completed.");

    }

);


// ==========================================
// RENDER INTEGRITY REPORT
// ==========================================

function renderResult(result) {

    $("integrityResult").hidden = false;

    const similarity = result.similarity;

    const available =
        typeof similarity === "number";

    const score = available
        ? Math.max(0, Math.min(100, similarity))
        : 0;

    const color = riskColor(result.risk_level);

    $("similarityValue").textContent =
        available ? score + "%" : "N/A";

    $("similarityRing").style.background =
        `conic-gradient(
            ${color} ${score}%,
            #25354c ${score}%
        )`;

    $("detectionStatus").textContent =
        result.status;

    $("detectionRisk").textContent =
        "Risk Level: " + result.risk_level;

    $("detectionRisk").className =
        riskClass(result.risk_level);

    $("detectionMessage").textContent =
        result.message || "";

    const indicators = $("integrityIndicators");

    indicators.replaceChildren();

    const flag = value =>
        typeof value === "boolean"
            ? (value ? "Yes" : "No")
            : "Unavailable";

    const values = [

        "Hash changed: " +
            flag(result.hash_changed),

        "Title changed: " +
            flag(result.title_changed),

        "Suspicious phrases: " +
            (
                Array.isArray(result.suspicious_keywords)
                    ? result.suspicious_keywords.join(", ")
                        || "None"
                    : "Unavailable"
            )

    ];

    for (const value of values) {

        indicators.append(element("p", value));

    }

    $("addedContent").textContent =
        result.added_content?.join("\n\n")
        || "No added content reported.";

    $("removedContent").textContent =
        result.removed_content?.join("\n\n")
        || "No removed content reported.";

}


// ==========================================
// HISTORY AND ALERTS
// ==========================================

function renderRecords(container, records) {

    container.replaceChildren();

    if (!records.length) {

        container.append(
            element("p", "No records available.")
        );

        return;

    }

    for (const record of records) {

        const card = element(
            "article", "", "monitor-record"
        );

        card.append(

            element("h3", record.detection_status),

            element("p", record.url),

            element(
                "p",
                "Risk: " + record.risk_level,
                riskClass(record.risk_level)
            ),

            element(
                "p",
                "Similarity: " +
                (
                    record.similarity == null
                        ? "Unavailable"
                        : record.similarity + "%"
                )
            ),

            element("small", record.checked_at)

        );

        const details = element(
            "button", "View Integrity Report"
        );

        details.onclick = () => {

            navigate("live");

            renderResult(record.result || {});

        };

        card.append(details);

        container.append(card);

    }

}


// ==========================================
// SIMILARITY CHART
// ==========================================

function renderChart(records) {

    const chart = $("similarityChart");

    chart.replaceChildren();

    const recent = records.slice(0, 8).reverse();

    if (!recent.length) {

        chart.append(
            element("p", "Perform an integrity check first.")
        );

        return;

    }

    for (const record of recent) {

        const row = element("div", "", "chart-row");

        const available =
            typeof record.similarity === "number";

        const score = available
            ? Math.max(
                0, Math.min(100, record.similarity)
            )
            : 0;

        row.append(element(

            "p",

            record.url + " — " +
            (available ? score + "%" : "N/A")

        ));

        const track = element(
            "div", "", "chart-track"
        );

        const fill = element(
            "div", "", "chart-fill"
        );

        fill.style.width = score + "%";

        fill.style.background =
            riskColor(record.risk_level);

        track.append(fill);

        row.append(track);

        chart.append(row);

    }

}


// ==========================================
// REFRESH DASHBOARD
// ==========================================

async function refreshAll() {

    await Promise.all([

        loadStatistics(),

        loadBaselines(),

        api("history").then(records => {

            renderRecords(
                $("historyList"),
                records
            );

            renderChart(records);

        }),

        api("alerts").then(records => {

            renderRecords(
                $("alertList"),
                records
            );

        })

    ]);

}


$("refreshMonitor").onclick = () => runTask(

    $("refreshMonitor"),

    async () => {

        await refreshAll();

        message("Monitoring dashboard updated.");

    }

);


refreshAll().catch(error => {

    message(error.message, true);

});
