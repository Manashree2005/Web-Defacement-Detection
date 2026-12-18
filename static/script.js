
const $ = id => document.getElementById(id);

let scanHistory = [];
let currentResult = null;
let toastTimer = null;

const categories = [
    { name: "Benign", key: "benign", color: "#4ade80" },
    { name: "Defacement", key: "defacement", color: "#fbbf24" },
    { name: "Malware", key: "malware", color: "#a78bfa" },
    { name: "Phishing", key: "phishing", color: "#f87171" }
];


// API Request Helper

async function apiRequest(url, options = {}) {

    const response = await fetch(url, options);

    const data = await response.json();

    if (!response.ok || data.status !== "success") {
        throw new Error(data.message || "Request failed.");
    }

    return data;
}


// Notification

function showToast(message, error = false) {

    const toast = $("toast");

    toast.textContent = message;

    toast.className = error ? "toast error" : "toast";

    toast.hidden = false;

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        toast.hidden = true;
    }, 4000);
}


// Backend Health Check

async function checkHealth() {

    const status = $("systemStatus");

    try {

        await apiRequest("/api/health");

        status.textContent = "● System Online";

        status.className = "system-status online";

    } catch (error) {

        status.textContent = "● Backend Offline";

        status.className = "system-status offline";

    }
}


// Load Dashboard Statistics

async function loadStatistics() {

    const data = await apiRequest("/api/statistics");

    const stats = data.statistics;

    $("totalScans").textContent = stats.total_scans;

    $("benignCount").textContent = stats.benign;

    $("highRiskCount").textContent = stats.high_risk;

    $("defacementCount").textContent = stats.defacement;

    updateChart(stats);
}


// Update Doughnut Chart

function updateChart(stats) {

    const total = Number(stats.total_scans) || 0;

    $("chartTotal").textContent = total;

    const legend = $("chartLegend");

    legend.replaceChildren();

    let start = 0;

    const segments = [];

    categories.forEach(category => {

        const count = Number(stats[category.key]) || 0;

        const percent = total ? count / total * 100 : 0;

        const end = start + percent;

        if (percent > 0) {

            segments.push(
                `${category.color} ${start}% ${end}%`
            );

        }

        start = end;

        const row = document.createElement("div");

        row.className = "legend-row";

        const dot = document.createElement("span");

        dot.className = "legend-dot";

        dot.style.backgroundColor = category.color;

        const label = document.createElement("span");

        label.textContent = category.name;

        const value = document.createElement("span");

        value.className = "legend-value";

        value.textContent =
            `${count} (${percent.toFixed(1)}%)`;

        row.append(dot, label, value);

        row.tabIndex = 0;
        row.setAttribute("role", "button");
        row.title = `View ${category.name} scans: ${count}`;
        const selectCategory = () => {
            $("categoryFilter").value = category.name;
            renderHistory();
            location.hash = "history";
        };
        row.addEventListener("click", selectCategory);
        row.addEventListener("keydown", e => {if(e.key === "Enter" || e.key === " "){e.preventDefault();selectCategory();}});
        legend.appendChild(row);

    });

    $("donutChart").style.background = segments.length
        ? `conic-gradient(${segments.join(", ")})`
        : "#24354a";
}


// Scan Website

async function scanWebsite(event) {

    event.preventDefault();

    const url = $("urlInput").value.trim();

    if (!url) {

        showToast("Please enter a website URL.", true);

        return;

    }

    const button = $("scanButton");

    button.disabled = true;

    button.textContent = "Analyzing Website...";

    $("scanStatus").textContent = "ANALYSIS IN PROGRESS";

    $("radar").classList.add("scanning");

    $("scanProgress").hidden = false;

    try {

        const data = await liveScan("/api/scan/live", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({ url })

        });

        displayResult(data.result);

        $("scanStatus").textContent = "SCAN COMPLETED";

        showToast("Security scan completed successfully.");

        $("results").scrollIntoView({
            behavior: "smooth"
        });

        await refreshDashboard();

    } catch (error) {

        $("scanStatus").textContent = "SCAN FAILED";

        showToast(error.message, true);

    } finally {

        button.disabled = false;

        button.textContent = "◎ Initiate Security Scan";

        $("radar").classList.remove("scanning");

        $("scanProgress").hidden = true;

    }
}


// Prediction Colors

function categoryColor(prediction) {

    const category = categories.find(
        item => item.name === prediction
    );

    return category ? category.color : "#94a3b8";
}


// Display Scan Result

function displayResult(result) {

    currentResult = result;

    $("emptyResult").hidden = true;

    $("resultContent").hidden = false;

    $("downloadButton").disabled = false;
    $("pdfButton").disabled = false;

    $("resultUrl").textContent = result.url;

    $("resultPrediction").textContent = result.prediction;

    $("resultPrediction").style.color =
        categoryColor(result.prediction);

    $("resultConfidence").textContent =
        `${Number(result.confidence).toFixed(2)}%`;

    $("resultRisk").textContent = result.risk_level;

    $("resultRisk").style.color =
        result.risk_level === "High"
            ? "#f87171"
            : "#4ade80";

    $("resultDefacement").textContent =
        result.defacement_status || "Not verified";

    $("websiteTitle").textContent =
        result.title || "Unavailable";

    $("websiteDescription").textContent =
        result.description || "Unavailable";

    $("crawlStatus").textContent =
        result.crawl_status || "Unavailable";

    $("crawlMessage").textContent =
        result.crawl_message || "None";

    $("linksCount").textContent =
        result.links_count ?? "Unavailable";

    $("formsCount").textContent =
        result.forms_count ?? "Unavailable";

    $("scriptsCount").textContent =
        result.scripts_count ?? "Unavailable";

    $("scanTime").textContent =
        formatDate(result.scan_time);

    $("extractedContent").textContent =
        result.content || "Webpage content unavailable.";

    displayProbabilityBars(result.all_scores || {});
}


// Classification Probability Bars

function displayProbabilityBars(scores) {

    const container = $("probabilityBars");

    container.replaceChildren();

    categories.forEach(category => {

        const score = Math.min(
            100,
            Math.max(0, Number(scores[category.name] || 0) * 100)
        );

        const row = document.createElement("div");

        row.className = "probability-row";

        const label = document.createElement("div");

        label.className = "probability-label";

        const name = document.createElement("span");

        name.textContent = category.name;

        const value = document.createElement("span");

        value.textContent = `${score.toFixed(2)}%`;

        value.style.color = category.color;

        label.append(name, value);

        const track = document.createElement("div");

        track.className = "probability-track";

        const fill = document.createElement("div");

        fill.className = "probability-fill";

        fill.style.width = `${score}%`;

        fill.style.backgroundColor = category.color;

        track.appendChild(fill);

        row.append(label, track);

        container.appendChild(row);

    });
}


// Format Scan Date

function formatDate(value) {

    if (!value) return "Unavailable";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString();
}


// Load Scan History

async function loadHistory() {

    const data = await apiRequest("/api/history");

    scanHistory = data.history;

    renderHistory();
}


// Render Scan History Table

function renderHistory() {

    const search = $("searchInput").value
        .trim().toLowerCase();

    const filter = $("categoryFilter").value;

    const filtered = scanHistory.filter(scan => {

        const matchesSearch =
            scan.url.toLowerCase().includes(search);

        const matchesCategory =
            filter === "All" || scan.prediction === filter;

        return matchesSearch && matchesCategory;

    });

    const tbody = $("historyBody");

    tbody.replaceChildren();

    if (!filtered.length) {

        const row = document.createElement("tr");

        const cell = document.createElement("td");

        cell.colSpan = 7;

        cell.textContent = "No matching scan records.";

        row.appendChild(cell);

        tbody.appendChild(row);

        return;

    }

    filtered.forEach(scan => {

        const row = document.createElement("tr");

        addCell(row, scan.id);

        addCell(row, scan.url);

        const predictionCell = document.createElement("td");

        const badge = document.createElement("span");

        badge.className = "category-badge";

        badge.textContent = scan.prediction;

        badge.style.color = categoryColor(scan.prediction);

        predictionCell.appendChild(badge);

        row.appendChild(predictionCell);

        addCell(row, `${Number(scan.confidence).toFixed(2)}%`);

        const riskCell = addCell(row, scan.risk_level);

        riskCell.style.color =
            scan.risk_level === "High"
                ? "#f87171"
                : "#4ade80";

        addCell(row, formatDate(scan.scan_time));

        const actions = document.createElement("td");

        const viewButton = document.createElement("button");

        viewButton.textContent = "View";

        viewButton.className = "action-button";

        viewButton.addEventListener("click", () => {
            viewScan(scan.id);
        });

        const deleteButton = document.createElement("button");

        deleteButton.textContent = "Delete";

        deleteButton.className = "action-button delete-button";

        deleteButton.addEventListener("click", () => {
            deleteScan(scan.id);
        });

        actions.append(viewButton, deleteButton);

        row.appendChild(actions);

        tbody.appendChild(row);

    });
}


// Safe Table Cell Creation

function addCell(row, value) {

    const cell = document.createElement("td");

    cell.textContent = value ?? "Unavailable";

    row.appendChild(cell);

    return cell;
}


// View Individual Scan

async function viewScan(id) {

    try {

        const data = await apiRequest(`/api/scan/${id}`);

        displayResult(data.result);

        $("results").scrollIntoView({
            behavior: "smooth"
        });

    } catch (error) {

        showToast(error.message, true);

    }
}


// Delete Scan

async function deleteScan(id) {

    const confirmed = window.confirm(
        `Permanently delete scan #${id}?`
    );

    if (!confirmed) return;

    try {

        await apiRequest(`/api/scan/${id}`, {
            method: "DELETE"
        });

        if (currentResult && currentResult.id === id) {

            currentResult = null;

            $("resultContent").hidden = true;

            $("emptyResult").hidden = false;

            $("downloadButton").disabled = true;
            $("pdfButton").disabled = true;

        }

        showToast("Scan deleted successfully.");

        await refreshDashboard();

    } catch (error) {

        showToast(error.message, true);

    }
}


// Download Security Report

function downloadReport() {

    if (!currentResult) return;

    const result = currentResult;

    const scores = Object.entries(result.all_scores || {})
        .map(([name, value]) =>
            `${name}: ${(Number(value) * 100).toFixed(2)}%`
        )
        .join("\n");

    const report = `
================================================
            WEB GUARD AI SECURITY REPORT
================================================

Scan ID: ${result.id}
Website URL: ${result.url}
Scan Time: ${formatDate(result.scan_time)}

---------------- SECURITY ANALYSIS -------------

Prediction: ${result.prediction}
Model Score: ${result.confidence}%
URL Risk Level: ${result.risk_level}
Defacement Status: ${result.defacement_status}

---------------- CLASSIFICATION SCORES ---------

${scores}

---------------- WEBSITE INFORMATION -----------

Title: ${result.title || "Unavailable"}
Description: ${result.description || "Unavailable"}
Crawl Status: ${result.crawl_status}
Crawl Message: ${result.crawl_message || "None"}

Links: ${result.links_count ?? "Unavailable"}
Forms: ${result.forms_count ?? "Unavailable"}
Scripts: ${result.scripts_count ?? "Unavailable"}

---------------- EXTRACTED CONTENT -------------

${result.content || "Unavailable"}

---------------- IMPORTANT NOTE ----------------

URLBERT predictions are preliminary risk indicators.
They are not proof of website compromise.
Model scores are not calibrated probabilities.
Defacement verification requires additional analysis.

================================================
Generated by WEB GUARD AI
================================================
`;

    const blob = new Blob([report], {
        type: "text/plain;charset=utf-8"
    });

    const objectUrl = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = objectUrl;

    link.download = `WEB_GUARD_Report_${result.id}.txt`;

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => {
        URL.revokeObjectURL(objectUrl);
    }, 1000);

    showToast("Security report downloaded.");
}


// Refresh Dashboard

async function refreshDashboard() {

    const results = await Promise.allSettled([
        loadStatistics(),
        loadHistory()
    ]);

    if (results.some(result => result.status === "rejected")) {

        showToast("Unable to refresh some dashboard data.", true);

    }
}


// Sidebar Navigation

document.querySelectorAll(".nav-link").forEach(link => {

    link.addEventListener("click", () => {

        document.querySelectorAll(".nav-link")
            .forEach(item => item.classList.remove("active"));

        link.classList.add("active");

    });

});


// Initialize Application

document.addEventListener("DOMContentLoaded", async () => {

    $("scanForm").addEventListener("submit", scanWebsite);

    $("searchInput").addEventListener("input", renderHistory);

    $("categoryFilter").addEventListener("change", renderHistory);

    $("refreshButton").addEventListener("click", refreshDashboard);

    $("downloadButton").addEventListener("click", downloadReport);

    await checkHealth();

    await refreshDashboard();

    setInterval(checkHealth, 30000);

});
