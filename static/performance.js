
const $ = id => document.getElementById(id);

let currentModel = "content";

let requestNumber = 0;

try {

    document.documentElement.dataset.theme =
        localStorage.getItem("wg-theme") || "cyan";

} catch (error) {

    document.documentElement.dataset.theme = "cyan";

}


function percentage(value) {

    if (
        value === null ||
        value === undefined ||
        !Number.isFinite(Number(value))
    ) {
        return "--";
    }

    return (Number(value) * 100).toFixed(2) + "%";

}


function displayMessage(text, error = false) {

    $("message").textContent = text;

    $("message").classList.toggle("error", error);

}


function addSummary(label, value) {

    const item = document.createElement("div");

    item.className = "summary-item";

    const heading = document.createElement("span");

    heading.textContent = label;

    const content = document.createElement("strong");

    content.textContent = value ?? "--";

    item.append(heading, content);

    $("summary").appendChild(item);

}


function renderSummary(metrics) {

    $("summary").replaceChildren();

    addSummary(
        "Attempted Samples",
        metrics.attempted_samples
    );

    addSummary(
        "Successful Predictions",
        metrics.successful_predictions
    );

    addSummary(
        "Failed Predictions",
        metrics.failed_predictions
    );

    addSummary(
        "Prediction Coverage",
        percentage(metrics.prediction_coverage)
    );

    const seconds = metrics.average_inference_seconds;

    addSummary(
        "Average Inference Time",
        Number.isFinite(seconds)
            ? (seconds * 1000).toFixed(2) + " ms"
            : "--"
    );

    if (metrics.specificity !== undefined) {

        addSummary(
            "Specificity",
            percentage(metrics.specificity)
        );

        addSummary(
            "True Positives",
            metrics.true_positive
        );

        addSummary(
            "True Negatives",
            metrics.true_negative
        );

        addSummary(
            "False Positives",
            metrics.false_positive
        );

        addSummary(
            "False Negatives",
            metrics.false_negative
        );

        addSummary(
            "False Positive Rate",
            percentage(metrics.false_positive_rate)
        );

        addSummary(
            "False Negative Rate",
            percentage(metrics.false_negative_rate)
        );

    }

    if (metrics.similarity_roc_auc != null) {

        addSummary(
            "Similarity ROC-AUC",
            Number(metrics.similarity_roc_auc).toFixed(3)
        );

    }

}


function renderClasses(metrics) {

    $("classTable").replaceChildren();

    const classes = metrics.per_class;

    $("classPanel").hidden =
        !classes || Object.keys(classes).length === 0;

    if (!classes) return;

    Object.entries(classes).forEach(([name, data]) => {

        const row = document.createElement("tr");

        const values = [

            name,

            percentage(data.precision),

            percentage(data.recall),

            percentage(data.f1_score),

            data.support ?? "--"

        ];

        values.forEach(value => {

            const cell = document.createElement("td");

            cell.textContent = value;

            row.appendChild(cell);

        });

        $("classTable").appendChild(row);

    });

}


function renderThreshold(threshold) {

    $("thresholdPanel").hidden = !threshold;

    $("thresholdDetails").replaceChildren();

    if (!threshold) return;

    const items = [

        "Best observed similarity threshold: " +
        threshold.best_observed_threshold + "%",

        "Threshold F1-score: " +
        percentage(threshold.f1_score),

        "Threshold accuracy: " +
        percentage(threshold.accuracy),

        threshold.warning ||
        "Exploratory result; not independently validated."

    ];

    items.forEach(text => {

        const p = document.createElement("p");

        p.textContent = text;

        $("thresholdDetails").appendChild(p);

    });

}


function renderGraphs(graphs, model) {

    $("graphGrid").replaceChildren();

    graphs.forEach(filename => {

        const url =
            `/api/performance/${model}/graph/` +
            encodeURIComponent(filename);

        const card = document.createElement("article");

        card.className = "graph-card";

        const title = document.createElement("h3");

        title.textContent = filename

            .replace(/\.png$/, "")

            .replaceAll("_", " ")

            .replace(/\b\w/g, char => char.toUpperCase());

        const button = document.createElement("button");

        const image = document.createElement("img");

        image.src = url + "?t=" + Date.now();

        image.alt = title.textContent;

        image.loading = "lazy";

        button.appendChild(image);

        button.addEventListener("click", () => {

            $("expandedImage").src = image.src;

            $("imageDialog").showModal();

        });

        const download = document.createElement("a");

        download.href = url;

        download.download = filename;

        download.textContent = "↓ Download Graph";

        card.append(title, button, download);

        $("graphGrid").appendChild(card);

    });

}


async function loadPerformance(model) {

    currentModel = model;

    const requestId = ++requestNumber;

    $("results").hidden = true;

    displayMessage("Loading evaluation results...");

    document.querySelectorAll("[data-model]")
        .forEach(button => {

            button.classList.toggle(
                "selected",
                button.dataset.model === model
            );

        });

    try {

        const response = await fetch(
            `/api/performance/${model}`,
            { cache: "no-store" }
        );

        const data = await response.json();

        if (requestId !== requestNumber) return;

        if (!response.ok || data.status !== "success") {

            throw new Error(
                data.message || "Evaluation unavailable."
            );

        }

        const {
            metrics,
            graphs,
            threshold
        } = data.result;

        $("accuracy").textContent =
            percentage(metrics.accuracy);

        $("precision").textContent =
            percentage(
                metrics.precision_macro ?? metrics.precision
            );

        $("recall").textContent =
            percentage(
                metrics.recall_macro ?? metrics.recall
            );

        $("f1").textContent =
            percentage(
                metrics.f1_macro ?? metrics.f1_score
            );

        $("downloadMetrics").href =
            `/api/performance/${model}/download`;

        renderSummary(metrics);

        renderClasses(metrics);

        renderThreshold(threshold);

        renderGraphs(graphs || [], model);

        $("limitations").textContent = model === "content"

            ? "This evaluation uses synthetic controlled " +
              "website scenarios. Only High-risk predictions " +
              "are classified as positive detections. " +
              "Results do not establish real-world accuracy. " +
              "Threshold analysis is exploratory."

            : "URLBERT classifies URL strings rather than " +
              "verifying webpage content. The evaluation " +
              "uses a sampled labeled dataset. Possible " +
              "overlap with model training data is unknown.";

        $("results").hidden = false;

        displayMessage(
            "Evaluation loaded successfully. " +
            (graphs || []).length +
            " performance graphs available."
        );

    } catch (error) {

        if (requestId !== requestNumber) return;

        displayMessage(error.message, true);

    }

}


document.querySelectorAll("[data-model]")
    .forEach(button => {

        button.addEventListener("click", () => {

            loadPerformance(button.dataset.model);

        });

    });


$("refreshButton").addEventListener("click", () => {

    loadPerformance(currentModel);

});


$("closeImage").addEventListener("click", () => {

    $("imageDialog").close();

});


loadPerformance("content");
