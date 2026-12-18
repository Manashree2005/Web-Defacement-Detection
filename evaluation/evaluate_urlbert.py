
import argparse
import json
import time
from pathlib import Path

import pandas as pd
import numpy as np

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
    roc_curve,
    auc,
    precision_recall_curve,
    average_precision_score
)

from model.predict import predict_url


BASE_DIR = Path(__file__).resolve().parent.parent

DATASET = BASE_DIR / "datasets" / "evaluation_urls.csv"

OUTPUT = BASE_DIR / "evaluation_results" / "urlbert"

OUTPUT.mkdir(parents=True, exist_ok=True)

CLASSES = [
    "Benign",
    "Defacement",
    "Malware",
    "Phishing"
]

COLORS = [
    "#22c55e",
    "#8b5cf6",
    "#ef4444",
    "#f59e0b"
]


def save_graph(filename):

    plt.tight_layout()

    plt.savefig(
        OUTPUT / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


def evaluate(samples_per_class=100):

    print("=" * 60)
    print("WEB GUARD AI - URLBERT EVALUATION")
    print("=" * 60)

    if not DATASET.exists():

        raise FileNotFoundError(
            "Run evaluation.prepare_dataset first."
        )

    df = pd.read_csv(DATASET)

    df["type"] = (
        df["type"].astype(str).str.strip().str.title()
    )

    groups = []

    for label in CLASSES:

        group = df[df["type"] == label]

        if group.empty:

            raise ValueError(
                f"Missing class: {label}"
            )

        groups.append(
            group.sample(
                min(samples_per_class, len(group)),
                random_state=42
            )
        )

    df = pd.concat(groups).sample(
        frac=1,
        random_state=42
    ).reset_index(drop=True)

    records = []
    failures = []

    for index, row in df.iterrows():

        start = time.perf_counter()

        try:

            result = predict_url(row["url"])

            elapsed = time.perf_counter() - start

            predicted = result["prediction"]

            scores = {
                label: float(result["all_scores"][label])
                for label in CLASSES
            }

            values = np.array(list(scores.values()))

            if (
                predicted not in CLASSES
                or not np.isfinite(values).all()
                or np.any(values < 0)
                or np.any(values > 1)
                or not np.isclose(
                    values.sum(), 1, atol=0.01
                )
            ):

                raise ValueError("Invalid prediction.")

            records.append({

                "url": row["url"],

                "actual": row["type"],

                "predicted": predicted,

                "confidence": float(
                    result["confidence"]
                ),

                "inference_seconds": elapsed,

                **{
                    f"score_{label}": value
                    for label, value in scores.items()
                }

            })

            print(
                f"[{index + 1}/{len(df)}] "
                f"{row['type']} -> {predicted}"
            )

        except Exception as error:

            failures.append({

                "url": row["url"],

                "actual": row["type"],

                "error": str(error)

            })

            print("[FAILED]", error)

    pd.DataFrame(
        failures,
        columns=["url", "actual", "error"]
    ).to_csv(
        OUTPUT / "failed_predictions.csv",
        index=False
    )

    if not records:

        raise RuntimeError("No successful predictions.")

    results = pd.DataFrame(records)

    results.to_csv(
        OUTPUT / "predictions.csv",
        index=False
    )

    actual = results["actual"]
    predicted = results["predicted"]

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=CLASSES
    )

    report = classification_report(
        actual,
        predicted,
        labels=CLASSES,
        output_dict=True,
        zero_division=0
    )

    metrics = {

        "attempted_samples": len(df),

        "successful_predictions": len(results),

        "failed_predictions": len(failures),

        "prediction_coverage": len(results) / len(df),

        "accuracy": float(
            accuracy_score(actual, predicted)
        ),

        "precision_macro": float(
            precision_score(
                actual, predicted,
                labels=CLASSES,
                average="macro",
                zero_division=0
            )
        ),

        "recall_macro": float(
            recall_score(
                actual, predicted,
                labels=CLASSES,
                average="macro",
                zero_division=0
            )
        ),

        "f1_macro": float(
            f1_score(
                actual, predicted,
                labels=CLASSES,
                average="macro",
                zero_division=0
            )
        ),

        "average_inference_seconds": float(
            results["inference_seconds"].mean()
        ),

        "roc_auc": {},

        "average_precision": {},

        "per_class": {}

    }

    for i, label in enumerate(CLASSES):

        tp = int(matrix[i, i])
        fp = int(matrix[:, i].sum() - tp)
        fn = int(matrix[i, :].sum() - tp)
        tn = int(matrix.sum() - tp - fp - fn)

        metrics["per_class"][label] = {

            "precision": report[label]["precision"],

            "recall": report[label]["recall"],

            "f1_score": report[label]["f1-score"],

            "support": int(report[label]["support"]),

            "specificity":
                tn / (tn + fp) if tn + fp else None,

            "false_positive_rate":
                fp / (fp + tn) if fp + tn else None,

            "false_negative_rate":
                fn / (fn + tp) if fn + tp else None

        }

    pd.DataFrame(report).transpose().to_csv(
        OUTPUT / "classification_report.csv"
    )

    pd.DataFrame(
        matrix,
        index=CLASSES,
        columns=CLASSES
    ).to_csv(
        OUTPUT / "confusion_matrix.csv"
    )

    # GRAPH 1: CONFUSION MATRIX

    fig, ax = plt.subplots(figsize=(8, 6))

    ConfusionMatrixDisplay(
        matrix,
        display_labels=CLASSES
    ).plot(
        ax=ax,
        cmap="Blues",
        values_format="d"
    )

    ax.set_title("URLBERT Confusion Matrix")

    save_graph("confusion_matrix.png")

    # GRAPH 2: OVERALL PERFORMANCE

    names = [
        "Accuracy",
        "Precision",
        "Recall",
        "F1-score"
    ]

    values = [
        metrics["accuracy"] * 100,
        metrics["precision_macro"] * 100,
        metrics["recall_macro"] * 100,
        metrics["f1_macro"] * 100
    ]

    plt.figure(figsize=(8, 5))

    bars = plt.bar(names, values, color=COLORS)

    plt.bar_label(bars, fmt="%.2f%%", padding=4)

    plt.ylim(0, 110)
    plt.ylabel("Performance (%)")
    plt.title("URLBERT Overall Performance")

    save_graph("overall_performance.png")

    # GRAPH 3: ROC CURVES

    plt.figure(figsize=(8, 6))

    for i, label in enumerate(CLASSES):

        binary = (actual == label).astype(int)

        if binary.nunique() < 2:

            metrics["roc_auc"][label] = None
            continue

        fpr, tpr, _ = roc_curve(
            binary,
            results[f"score_{label}"]
        )

        score = float(auc(fpr, tpr))

        metrics["roc_auc"][label] = score

        plt.plot(
            fpr,
            tpr,
            color=COLORS[i],
            label=f"{label}: AUC={score:.3f}"
        )

    plt.plot([0, 1], [0, 1], "--", color="gray")

    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title("URLBERT ROC Curves")
    plt.legend()
    plt.grid(alpha=0.2)

    save_graph("roc_curve.png")

    # GRAPH 4: PRECISION-RECALL

    plt.figure(figsize=(8, 6))

    for i, label in enumerate(CLASSES):

        binary = (actual == label).astype(int)

        if binary.nunique() < 2:

            metrics["average_precision"][label] = None
            continue

        precision, recall, _ = precision_recall_curve(
            binary,
            results[f"score_{label}"]
        )

        ap = float(
            average_precision_score(
                binary,
                results[f"score_{label}"]
            )
        )

        metrics["average_precision"][label] = ap

        plt.plot(
            recall,
            precision,
            color=COLORS[i],
            label=f"{label}: AP={ap:.3f}"
        )

    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title("URLBERT Precision-Recall Curves")
    plt.legend()

    save_graph("precision_recall.png")

    # GRAPH 5: CLASS-WISE PERFORMANCE

    x = np.arange(len(CLASSES))

    plt.figure(figsize=(10, 6))

    for i, metric in enumerate([
        "precision", "recall", "f1_score"
    ]):

        values = [
            metrics["per_class"][label][metric] * 100
            for label in CLASSES
        ]

        bars = plt.bar(
            x + (i - 1) * 0.25,
            values,
            width=0.25,
            label=metric.replace("_", " ").title()
        )

        plt.bar_label(
            bars,
            fmt="%.1f",
            fontsize=8
        )

    plt.xticks(x, CLASSES)
    plt.ylim(0, 110)
    plt.ylabel("Performance (%)")
    plt.title("Class-wise Performance")
    plt.legend()

    save_graph("classwise_performance.png")

    # GRAPH 6: INFERENCE TIME

    plt.figure(figsize=(9, 5))

    plt.plot(
        results["inference_seconds"].values
    )

    plt.axhline(
        metrics["average_inference_seconds"],
        linestyle="--",
        color="red",
        label="Average"
    )

    plt.xlabel("Prediction Number")
    plt.ylabel("Time (seconds)")
    plt.title("URLBERT Inference Time")
    plt.legend()

    save_graph("inference_time.png")

    # GRAPH 7: ERROR RATES

    plt.figure(figsize=(9, 5))

    for i, metric in enumerate([
        "false_positive_rate",
        "false_negative_rate"
    ]):

        values = [
            metrics["per_class"][label][metric]
            for label in CLASSES
        ]

        values = [
            v * 100 if v is not None else np.nan
            for v in values
        ]

        plt.bar(
            x + (i - 0.5) * 0.35,
            values,
            width=0.35,
            label=metric.replace("_", " ").title()
        )

    plt.xticks(x, CLASSES)
    plt.ylabel("Error Rate (%)")
    plt.title("Classification Error Rates")
    plt.legend()

    save_graph("error_rates.png")

    results[
        actual != predicted
    ].to_csv(
        OUTPUT / "incorrect_predictions.csv",
        index=False
    )

    results[
        (actual == "Benign")
        & (predicted != "Benign")
    ].to_csv(
        OUTPUT / "benign_false_positives.csv",
        index=False
    )

    results[
        (actual == "Defacement")
        & (predicted != "Defacement")
    ].to_csv(
        OUTPUT / "missed_defacements.csv",
        index=False
    )

    with open(
        OUTPUT / "metrics.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metrics,
            file,
            indent=4,
            allow_nan=False
        )

    print("\nFINAL URLBERT RESULTS")

    for key in [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
        "prediction_coverage"
    ]:

        print(
            f"{key}: {metrics[key] * 100:.2f}%"
        )

    print("Failed predictions:", len(failures))

    print("\nURLBERT EVALUATION COMPLETED")

    return metrics


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--samples",
        type=int,
        default=100
    )

    args = parser.parse_args()

    if args.samples < 1:

        parser.error("--samples must be positive.")

    evaluate(args.samples)
