
"use strict";

const el = id => document.getElementById(id);

let baselines = [];

let pendingAction = null;

let versionFilter = "";

let busy = false;


// ==========================================
// API CONNECTION
// ==========================================

async function api(path, data) {

    const options = {

        cache: "no-store"

    };

    if (data !== undefined) {

        options.method = "POST";

        options.headers = {

            "Content-Type": "application/json"

        };

        options.body = JSON.stringify(data);

    }

    const response = await fetch(

        "/api/baselines/" + path,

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

    el("baselineMessage").textContent = text;

    el("baselineMessage").style.color =

        error ? "#fb7185" : "#4ade80";

}


async function runTask(task) {

    if (busy) return;

    busy = true;

    el("confirmChange").disabled = true;

    try {

        await task();

    } catch (error) {

        message(error.message, true);

        if (el("reviewDialog").open) {

            el("comparisonSummary").textContent +=

                "\nError: " + error.message;

        }

    } finally {

        busy = false;

        el("confirmChange").disabled =

            !el("approveChange").checked;

    }

}


// ==========================================
// SAFE DOM HELPERS
// ==========================================

function textElement(tag, value) {

    const element = document.createElement(tag);

    element.textContent = value ?? "";

    return element;

}


function actionButton(label, className, callback) {

    const button = textElement("button", label);

    button.className = className;

    button.addEventListener("click", () => {

        runTask(callback);

    });

    return button;

}


// ==========================================
// LOAD STATISTICS
// ==========================================

async function loadStatistics() {

    const stats = await api("statistics");

    el("activeCount").textContent =

        stats.active_baselines;

    el("versionCount").textContent =

        stats.archived_versions;

    el("archivedCount").textContent =

        stats.archived_websites;

    el("deletedCount").textContent =

        stats.deleted_websites;

}


// ==========================================
// LOAD REGISTERED WEBSITES
// ==========================================

async function loadBaselines() {

    baselines = await api("list");

    renderBaselines();

}


function renderBaselines() {

    const container = el("baselineCards");

    container.replaceChildren();

    const query = el("baselineSearch")

        .value.toLowerCase().trim();

    const records = baselines.filter(record =>

        `${record.title} ${record.url}`

            .toLowerCase().includes(query)

    );

    if (!records.length) {

        container.textContent =

            "No matching registered websites.";

        return;

    }

    for (const record of records) {

        const card = document.createElement("article");

        card.className = "baseline-card";

        const heading = textElement(

            "h3",

            record.title || "Untitled Website"

        );

        const url = textElement("p", record.url);

        const created = textElement(

            "p",

            "Registered: " + record.created_at

        );

        const updated = textElement(

            "p",

            "Last updated: " + record.updated_at

        );

        const hash = textElement(

            "p",

            "SHA-256: " + record.content_hash

        );

        const actions = document.createElement("div");

        actions.className = "baseline-actions";

        actions.append(

            actionButton(

                "View Baseline",

                "view-button",

                () => viewBaseline(record.url)

            ),

            actionButton(

                "Update Baseline",

                "update-button",

                () => previewUpdate(record.url)

            ),

            actionButton(

                "Version History",

                "history-button",

                async () => {

                    versionFilter = record.url;

                    await loadVersions();

                    el("versionList").scrollIntoView({

                        behavior: "smooth"

                    });

                }

            ),

            actionButton(

                "Delete Baseline",

                "delete-button",

                () => previewDelete(record.url)

            )

        );

        card.append(

            heading,

            url,

            created,

            updated,

            hash,

            actions

        );

        container.append(card);

    }

}


// ==========================================
// REVIEW DIALOG
// ==========================================

function openReview({

    title,

    website,

    original,

    current = null,

    summary = "",

    leftHeading = "Trusted Content",

    rightHeading = "Updated Content",

    approvalText = "",

    confirmText = "Confirm",

    action = null

}) {

    pendingAction = action;

    el("dialogTitle").textContent = title;

    el("dialogWebsite").textContent = website;

    el("originalContent").textContent = original;

    el("updatedContent").textContent = current ?? "";

    el("leftHeading").textContent = leftHeading;

    el("rightHeading").textContent = rightHeading;

    el("comparisonSummary").textContent = summary;

    el("rightPanel").hidden = current === null;

    el("approvalArea").hidden = action === null;

    el("approvalText").textContent = approvalText;

    el("confirmChange").textContent = confirmText;

    el("approveChange").checked = false;

    el("confirmChange").disabled = true;

    if (!el("reviewDialog").open) {

        el("reviewDialog").showModal();

    }

}


// ==========================================
// VIEW TRUSTED CONTENT
// ==========================================

async function viewBaseline(url) {

    const record = await api("view", { url });

    openReview({

        title: "Trusted Baseline Snapshot",

        website: record.url,

        original: record.content,

        summary:

            "SHA-256: " + record.content_hash +

            "\nUpdated: " + record.updated_at

    });

}


// ==========================================
// PREVIEW WEBSITE UPDATE
// ==========================================

async function previewUpdate(url) {

    const authorized = window.confirm(

        "Do you own this website or have explicit " +

        "permission to retrieve and monitor its content?"

    );

    if (!authorized) return;

    message("Retrieving current website content...");

    const result = await api("preview-update", {

        url,

        authorized: true

    });

    const comparison = result.comparison;

    const highRisk = comparison.risk_level === "High";

    const similarity = comparison.similarity == null

        ? "Unavailable"

        : comparison.similarity + "%";

    const summary =

        "Detection: " + comparison.status +

        "\nRisk: " + comparison.risk_level +

        "\nSimilarity: " + similarity +

        "\nSuspicious phrases: " +

        (comparison.suspicious_keywords || []).join(", ") +

        (highRisk

            ? "\nWARNING: Potential defacement detected. " +

              "Do not approve until independently verified."

            : "");

    openReview({

        title: "Review Baseline Update",

        website: result.url,

        original: result.original,

        current: result.current,

        summary,

        approvalText:

            "I independently verified that this content " +

            "is legitimate and approve replacing the baseline.",

        confirmText: "Approve Baseline Update",

        action: async () => {

            return api("update", {

                token: result.token,

                approved: true

            });

        }

    });

    message("Snapshot retrieved. Review before approving.");

}


// ==========================================
// SAFE DELETION
// ==========================================

async function previewDelete(url) {

    const record = await api("view", { url });

    openReview({

        title: "Delete Trusted Baseline",

        website: record.url,

        original: record.content,

        summary:

            "This website will be removed from active monitoring. " +

            "Its current baseline will be archived.",

        approvalText:

            "I approve removing this website from active monitoring.",

        confirmText: "Delete and Archive",

        action: async () => {

            return api("delete", {

                url: record.url,

                expected_hash: record.content_hash,

                approved: true

            });

        }

    });

}


// ==========================================
// LOAD VERSION HISTORY
// ==========================================

async function loadVersions() {

    const path = versionFilter

        ? "versions?url=" + encodeURIComponent(versionFilter)

        : "versions";

    const versions = await api(path);

    el("versionFilter").textContent = versionFilter

        ? "Showing versions for: " + versionFilter

        : "Showing all archived versions";

    const container = el("versionList");

    container.replaceChildren();

    if (!versions.length) {

        container.textContent =

            "No archived baseline versions yet.";

        return;

    }

    for (const version of versions) {

        const card = document.createElement("article");

        card.className = "version-card";

        card.append(

            textElement(

                "h3",

                "Archived Version #" + version.version_id

            ),

            textElement("p", version.url),

            textElement("p", version.title),

            textElement(

                "p",

                "Archived: " + version.archived_at

            ),

            textElement(

                "p",

                "Reason: " + version.change_reason

            ),

            textElement(

                "p",

                "SHA-256: " + version.content_hash

            )

        );

        const actions = document.createElement("div");

        actions.className = "baseline-actions";

        actions.append(

            actionButton(

                "View Version",

                "view-button",

                () => previewVersion(

                    version.version_id, false

                )

            ),

            actionButton(

                "Restore Version",

                "restore-button",

                () => previewVersion(

                    version.version_id, true

                )

            )

        );

        card.append(actions);

        container.append(card);

    }

}


// ==========================================
// REVIEW AND RESTORE VERSION
// ==========================================

async function previewVersion(id, restore) {

    const result = await api("version/" + id);

    const version = result.version;

    const current = result.current;

    openReview({

        title: restore

            ? "Restore Archived Baseline"

            : "Archived Baseline Snapshot",

        website: version.url,

        original: current

            ? current.content

            : "No active baseline exists.",

        current: version.content,

        leftHeading: "Current Active Baseline",

        rightHeading: "Archived Version #" + id,

        summary:

            "Archived: " + version.archived_at +

            "\nReason: " + version.change_reason +

            "\nRestoring does not modify the live website.",

        approvalText:

            "I have verified this archived content and " +

            "approve restoring it as the trusted baseline.",

        confirmText: "Restore Trusted Baseline",

        action: restore ? async () => {

            return api("restore", {

                version_id: id,

                approved: true,

                expected_hash: current

                    ? current.content_hash

                    : null,

                expect_missing: current === null

            });

        } : null

    });

}


// ==========================================
// CONFIRM APPROVED OPERATION
// ==========================================

el("approveChange").addEventListener("change", () => {

    el("confirmChange").disabled =

        busy || !el("approveChange").checked;

});


el("confirmChange").addEventListener("click", () => {

    if (!pendingAction || !el("approveChange").checked) {

        return;

    }

    runTask(async () => {

        const result = await pendingAction();

        pendingAction = null;

        el("reviewDialog").close();

        message(result.message);

        await refreshAll();

    });

});


el("closeDialog").addEventListener("click", () => {

    if (!busy) {

        pendingAction = null;

        el("reviewDialog").close();

    }

});


el("reviewDialog").addEventListener("cancel", event => {

    if (busy) {

        event.preventDefault();

    } else {

        pendingAction = null;

    }

});


// ==========================================
// REFRESH DASHBOARD
// ==========================================

async function refreshAll() {

    await Promise.all([

        loadStatistics(),

        loadBaselines(),

        loadVersions()

    ]);

}


el("baselineSearch").addEventListener(

    "input", renderBaselines

);


el("refreshBaselines").addEventListener("click", () => {

    runTask(refreshAll);

});


el("showAllVersions").addEventListener("click", () => {

    versionFilter = "";

    runTask(loadVersions);

});


runTask(refreshAll);
