
"use strict";

(() => {

    const overview = document.getElementById("overview");

    if (!overview) return;


    // ==========================================
    // CREATE AUTOMATIC MONITORING INTERFACE
    // ==========================================

    const panel = document.createElement("div");

    panel.className = "monitor-panel scheduler-panel";

    panel.innerHTML = `

        <div class="scheduler-header">

            <div>
                <h2>◎ Automatic Monitoring Engine</h2>

                <p class="monitor-muted">
                    Continuous website integrity monitoring
                </p>
            </div>

            <span id="schedulerState"
                  class="scheduler-status">
                ● Stopped
            </span>

        </div>

        <div class="scheduler-controls">

            <div class="scheduler-config">

                <label for="schedulerInterval">
                    Monitoring Interval
                </label>

                <select id="schedulerInterval">

                    <option value="1">Every 1 minute</option>

                    <option value="5" selected>
                        Every 5 minutes
                    </option>

                    <option value="10">
                        Every 10 minutes
                    </option>

                    <option value="15">
                        Every 15 minutes
                    </option>

                    <option value="30">
                        Every 30 minutes
                    </option>

                    <option value="60">
                        Every 1 hour
                    </option>

                </select>

                <label class="monitor-check">

                    <input type="checkbox"
                           id="schedulerAuthorized">

                    I have permission to monitor all
                    registered websites.

                </label>

                <div class="scheduler-buttons">

                    <button id="schedulerStart">
                        ▶ Start Monitoring
                    </button>

                    <button id="schedulerStop" disabled>
                        ■ Stop Monitoring
                    </button>

                </div>

            </div>

            <div class="scheduler-countdown">

                <p class="monitor-muted">
                    NEXT SCHEDULED CHECK
                </p>

                <h1 id="schedulerTimer">--:--</h1>

                <p id="schedulerLastCheck">
                    Last check: Not available
                </p>

            </div>

        </div>

        <div class="scheduler-metrics">

            <div class="scheduler-metric">

                <span class="scheduler-cyan">↻</span>

                <h2 id="schedulerCycles"
                    class="scheduler-cyan">0</h2>

                <p>Completed Cycles</p>

            </div>

            <div class="scheduler-metric">

                <span class="scheduler-purple">◎</span>

                <h2 id="schedulerChecks"
                    class="scheduler-purple">0</h2>

                <p>Recorded Checks</p>

            </div>

            <div class="scheduler-metric">

                <span class="scheduler-red">⚠</span>

                <h2 id="schedulerAlerts"
                    class="scheduler-red">0</h2>

                <p>Security Alerts</p>

            </div>

            <div class="scheduler-metric">

                <span class="scheduler-yellow">!</span>

                <h2 id="schedulerFailures"
                    class="scheduler-yellow">0</h2>

                <p>Failed Checks</p>

            </div>

        </div>

        <div id="schedulerMessage"
             role="status"
             aria-live="polite">
        </div>

        <div class="scheduler-terminal">

            <div class="scheduler-terminal-header">

                ● LIVE ACTIVITY TERMINAL

            </div>

            <div id="schedulerLogs">

                <div class="scheduler-log-info">

                    [SYSTEM] Connecting to monitoring engine...

                </div>

            </div>

        </div>

    `;

    const stats = overview.querySelector(".monitor-stats");

    if (stats) {
        stats.after(panel);
    } else {
        overview.prepend(panel);
    }


    // ==========================================
    // VARIABLES
    // ==========================================

    const el = id => document.getElementById(id);

    let latestStatus = null;

    let previousAlerts = null;

    let previousChecks = null;

    let polling = false;

    let busy = false;

    let notification = null;


    // ==========================================
    // API CONNECTION
    // ==========================================

    async function schedulerApi(path, data) {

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

            "/api/scheduler/" + path,

            options

        );

        const result = await response.json();

        if (
            !response.ok
            || result.status !== "success"
        ) {

            throw new Error(

                result.message || "Scheduler request failed."

            );

        }

        return result;

    }


    function showMessage(message, error = false) {

        el("schedulerMessage").textContent = message;

        el("schedulerMessage").style.color = error

            ? "#fb7185"

            : "var(--monitor-accent)";

    }


    // ==========================================
    // UPDATE BUTTON STATES
    // ==========================================

    function updateControls(state) {

        const stopped = state === "Stopped";

        el("schedulerStart").disabled =
            busy || !stopped;

        el("schedulerStop").disabled =
            busy || state !== "Running";

        el("schedulerInterval").disabled =
            busy || !stopped;

        el("schedulerAuthorized").disabled =
            busy || !stopped;

    }


    // ==========================================
    // START MONITORING
    // ==========================================

    el("schedulerStart").onclick = async () => {

        if (busy) return;

        if (!el("schedulerAuthorized").checked) {

            showMessage(
                "Confirm monitoring authorization first.",
                true
            );

            return;

        }

        busy = true;

        updateControls("Stopped");

        try {

            const interval = Number(

                el("schedulerInterval").value

            );

            const result = await schedulerApi(

                "start",

                {
                    interval: interval,
                    authorized: true
                }

            );

            showMessage(result.message);

            await refreshScheduler();

        } catch (error) {

            showMessage(error.message, true);

        } finally {

            busy = false;

            updateControls(

                latestStatus?.state || "Stopped"

            );

        }

    };


    // ==========================================
    // STOP MONITORING
    // ==========================================

    el("schedulerStop").onclick = async () => {

        if (busy) return;

        busy = true;

        updateControls("Running");

        try {

            const result = await schedulerApi(

                "stop",

                {}

            );

            showMessage(result.message);

            await refreshScheduler();

        } catch (error) {

            showMessage(error.message, true);

        } finally {

            busy = false;

            updateControls(

                latestStatus?.state || "Running"

            );

        }

    };


    // ==========================================
    // COUNTDOWN TIMER
    // ==========================================

    function updateCountdown() {

        const timer = el("schedulerTimer");

        if (!latestStatus) {

            timer.textContent = "--:--";

            return;

        }

        if (latestStatus.state === "Stopping") {

            timer.textContent = "Stopping";

            return;

        }

        if (!latestStatus.running) {

            timer.textContent = "--:--";

            return;

        }

        if (!latestStatus.next_check) {

            timer.textContent = "Checking...";

            return;

        }

        const target = new Date(

            latestStatus.next_check

        ).getTime();

        if (!Number.isFinite(target)) {

            timer.textContent = "--:--";

            return;

        }

        const remaining = Math.max(

            0,

            Math.ceil((target - Date.now()) / 1000)

        );

        const minutes = Math.floor(

            remaining / 60

        );

        const seconds = remaining % 60;

        timer.textContent =

            String(minutes).padStart(2, "0")

            + ":"

            + String(seconds).padStart(2, "0");

    }


    // ==========================================
    // ACTIVITY TERMINAL
    // ==========================================

    function renderLogs(logs) {

        const terminal = el("schedulerLogs");

        const fragment = document.createDocumentFragment();

        const allowed = [

            "info",

            "success",

            "warning",

            "alert",

            "error"

        ];

        if (!logs.length) {

            const line = document.createElement("div");

            line.className = "scheduler-log-info";

            line.textContent =

                "[SYSTEM] Waiting for monitoring to start.";

            fragment.append(line);

        }

        for (const log of [...logs].reverse()) {

            const line = document.createElement("div");

            const level = String(log.level).toLowerCase();

            line.className =

                "scheduler-log-" +

                (allowed.includes(level) ? level : "info");

            line.textContent =

                `[${log.timestamp}] ` +

                `[${log.level}] ${log.message}`;

            fragment.append(line);

        }

        terminal.replaceChildren(fragment);

        terminal.scrollTop = terminal.scrollHeight;

    }


    // ==========================================
    // SECURITY ALERT NOTIFICATION
    // ==========================================

    function showSecurityAlert(count) {

        if (notification) {

            notification.remove();

        }

        notification = document.createElement("div");

        notification.className = "scheduler-notification";

        notification.setAttribute("role", "alert");

        const heading = document.createElement("h3");

        heading.textContent = "⚠ SECURITY ALERT";

        const text = document.createElement("p");

        text.textContent =

            `${count} new high-risk integrity check(s). ` +

            "Manual verification is required.";

        const review = document.createElement("button");

        review.textContent = "Review Alerts";

        review.onclick = () => {

            document.querySelector(

                '.monitor-sidebar button[data-page="alerts"]'

            )?.click();

            notification?.remove();

            notification = null;

        };

        const dismiss = document.createElement("button");

        dismiss.textContent = "Dismiss";

        dismiss.style.marginLeft = "10px";

        dismiss.onclick = () => {

            notification?.remove();

            notification = null;

        };

        notification.append(

            heading,

            text,

            review,

            dismiss

        );

        document.body.append(notification);

    }


    // ==========================================
    // RENDER LIVE SCHEDULER STATUS
    // ==========================================

    function renderStatus(status) {

        latestStatus = status;

        const state = el("schedulerState");

        state.textContent = "● " + status.state;

        state.className =

            "scheduler-status " +

            status.state.toLowerCase();

        el("schedulerCycles").textContent =

            status.total_cycles;

        el("schedulerChecks").textContent =

            status.total_checks;

        el("schedulerAlerts").textContent =

            status.total_alerts;

        el("schedulerFailures").textContent =

            status.failed_checks;

        el("schedulerLastCheck").textContent =

            "Last check: " +

            (

                status.last_check

                ? status.last_check.replace("T", " ")

                : "Not available"

            );

        if (status.state !== "Stopped") {

            el("schedulerInterval").value =

                String(status.interval);

        }

        updateControls(status.state);

        updateCountdown();

        renderLogs(status.logs || []);

    }


    // ==========================================
    // AUTOMATIC STATUS REFRESH
    // ==========================================

    async function refreshScheduler() {

        if (polling) return;

        polling = true;

        try {

            const response = await schedulerApi("status");

            const status = response.result;

            renderStatus(status);

            const newAlerts =

                previousAlerts !== null

                && status.total_alerts > previousAlerts;

            const newChecks =

                previousChecks !== null

                && status.total_checks !== previousChecks;

            if (newChecks || newAlerts) {

                // Refresh existing monitoring dashboard.

                if (typeof refreshAll === "function") {

                    await refreshAll();

                }

            }

            if (newAlerts) {

                showSecurityAlert(

                    status.total_alerts - previousAlerts

                );

            }

            previousAlerts = status.total_alerts;

            previousChecks = status.total_checks;

        } catch (error) {

            showMessage(

                "Scheduler connection: " + error.message,

                true

            );

        } finally {

            polling = false;

        }

    }


    // ==========================================
    // INITIALIZE LIVE UPDATES
    // ==========================================

    refreshScheduler();

    setInterval(refreshScheduler, 3000);

    setInterval(updateCountdown, 1000);

})();
