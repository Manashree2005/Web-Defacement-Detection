
"use strict";

(() => {

    const history = document.getElementById(
        "historyList"
    );

    const alerts = document.getElementById(
        "alertList"
    );

    if (!history || !alerts) return;

    let refreshing = false;

    let pending = false;


    async function addReportButtons() {

        if (refreshing) {

            pending = true;

            return;

        }

        refreshing = true;

        try {

            const containers = [

                {
                    element: history,
                    endpoint: "history"
                },

                {
                    element: alerts,
                    endpoint: "alerts"
                }

            ];

            for (const item of containers) {

                const response = await fetch(

                    "/api/monitor/" + item.endpoint,

                    { cache: "no-store" }

                );

                const payload = await response.json();

                if (
                    !response.ok ||
                    payload.status !== "success"
                ) continue;

                const records = payload.result;

                if (!Array.isArray(records)) continue;

                const cards = item.element.querySelectorAll(
                    ".monitor-record"
                );

                for (const card of cards) {

                    if (
                        card.querySelector(
                            ".integrity-download"
                        )
                    ) continue;

                    const heading = card.querySelector("h3");

                    const paragraphs = card.querySelectorAll("p");

                    const timestamp = card.querySelector("small");

                    const matches = records.filter(record =>

                        record.url === paragraphs[0]?.textContent &&

                        record.detection_status === heading?.textContent &&

                        String(record.checked_at ?? "") ===
                            timestamp?.textContent

                    );

                    // Avoid downloading the wrong record
                    // when matching information is ambiguous.

                    if (matches.length !== 1) continue;

                    const record = matches[0];

                    const id = record.id
                        ?? record.monitoring_id
                        ?? record.result?.monitoring_id;

                    if (
                        !Number.isSafeInteger(Number(id))
                        || Number(id) <= 0
                    ) continue;

                    const button = document.createElement(
                        "button"
                    );

                    button.className = "integrity-download";

                    button.textContent = "↓ Download PDF Report";

                    button.style.marginLeft = "10px";

                    button.style.marginTop = "10px";

                    button.style.color = "#4ade80";

                    button.style.borderColor = "#4ade80";

                    button.onclick = async () => {

                        button.disabled = true;

                        button.textContent = "Generating PDF...";

                        try {

                            const report = await fetch(

                                "/api/monitor/report/" +

                                encodeURIComponent(id) +

                                "/pdf"

                            );

                            if (!report.ok) {

                                throw new Error(
                                    "Report generation failed."
                                );

                            }

                            const contentType = (
                                report.headers.get(
                                    "Content-Type"
                                ) || ""
                            );

                            if (
                                !contentType.includes(
                                    "application/pdf"
                                )
                            ) {

                                throw new Error(
                                    "Invalid report response."
                                );

                            }

                            const blob = await report.blob();

                            const url = URL.createObjectURL(blob);

                            const link = document.createElement("a");

                            link.href = url;

                            link.download =
                                `WEB_GUARD_AI_Integrity_${id}.pdf`;

                            document.body.append(link);

                            link.click();

                            link.remove();

                            setTimeout(
                                () => URL.revokeObjectURL(url),
                                1000
                            );

                        } catch (error) {

                            alert(error.message);

                        } finally {

                            button.disabled = false;

                            button.textContent =
                                "↓ Download PDF Report";

                        }

                    };

                    card.append(button);

                }

            }

        } catch (error) {

            console.error(
                "Integrity report controls:",
                error
            );

        } finally {

            refreshing = false;

            if (pending) {

                pending = false;

                addReportButtons();

            }

        }

    }


    const observer = new MutationObserver(records => {

        const relevant = records.some(record =>

            record.target === history ||

            record.target === alerts

        );

        if (relevant) addReportButtons();

    });


    observer.observe(history, {

        childList: true

    });

    observer.observe(alerts, {

        childList: true

    });

    addReportButtons();

})();
