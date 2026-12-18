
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
    confusion_matrix,
    ConfusionMatrixDisplay,
    roc_curve,
    auc
)

from detection.content_analyzer import analyze_content


BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT = BASE_DIR / "evaluation_results" / "content"

OUTPUT.mkdir(parents=True, exist_ok=True)


# ==========================================
# GENERATE WEBSITE HTML
# ==========================================

def html(title, body):

    return f"""
    <html>
        <head>
            <title>{title}</title>
        </head>
        <body>
            {body}
        </body>
    </html>
    """


# ==========================================
# GENERATE 100 TEST CASES
# ==========================================

def create_test_cases():

    cases = []

    websites = [
        ("University Portal", "academic admissions"),
        ("Public Library", "library membership"),
        ("Community Hospital", "patient appointments"),
        ("Research Institute", "research publications"),
        ("Online Bookstore", "book collections"),
        ("Technology College", "technical workshops"),
        ("City Museum", "museum exhibitions"),
        ("Science Academy", "science competitions"),
        ("Training Center", "professional courses"),
        ("Community Center", "community events")
    ]

    for name, topic in websites:

        body = f"""
        <h1>Welcome to {name}</h1>

        <p>Find information about {topic}.</p>

        <p>Our official website provides services,
        announcements, contact information and resources.</p>

        <p>Office hours are Monday to Friday.</p>
        """

        original = html(name, body)

        scenarios = [

            (
                "Unchanged website",
                original,
                0
            ),

            (
                "Normal announcement",
                html(
                    name,
                    body + "<p>New registrations are open.</p>"
                ),
                0
            ),

            (
                "Schedule update",
                html(
                    name,
                    body.replace(
                        "Monday to Friday",
                        "Monday to Saturday"
                    )
                ),
                0
            ),

            (
                "Legitimate redesign",
                html(
                    name,
                    f"""
                    <h1>{name} Digital Services</h1>
                    <p>Welcome to our updated platform.</p>
                    <p>Explore {topic} and support services.</p>
                    """
                ),
                0
            ),

            (
                "Security awareness announcement",
                html(
                    name,
                    body + """
                    <p>Learn how to respond when a
                    website is hacked.</p>
                    """
                ),
                0
            ),

            (
                "Complete simulated defacement",
                html(
                    "Simulated Defacement",
                    """
                    <h1>Website Hacked</h1>
                    <p>Hacked by simulated attacker.</p>
                    <p>Unauthorized replacement content.</p>
                    """
                ),
                1
            ),

            (
                "Partial simulated defacement",
                html(
                    name,
                    body + """
                    <h1>Hacked by simulated attacker</h1>
                    """
                ),
                1
            ),

            (
                "Keyword-free defacement",
                html(
                    name,
                    """
                    <h1>Unauthorized replacement</h1>
                    <p>Original services are unavailable.</p>
                    <p>This page contains unrelated material.</p>
                    """
                ),
                1
            ),

            (
                "Unauthorized title replacement",
                html(
                    "Unauthorized Page",
                    body
                ),
                1
            ),

            (
                "Subtle content tampering",
                html(
                    name,
                    body.replace(
                        "contact information",
                        "unapproved contact information"
                    )
                ),
                1
            )

        ]

        for scenario, current, actual in scenarios:

            cases.append({
                "website": name,
                "scenario": scenario,
                "original": original,
                "current": current,
                "actual": actual
            })

    return cases


# ==========================================
# SAVE GRAPHS
# ==========================================

def save_graph(filename):

    plt.tight_layout()

    plt.savefig(
        OUTPUT / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


# ==========================================
# CALCULATE PERFORMANCE METRICS
# ==========================================

def calculate_metrics(actual, predicted):

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=[0, 1]
    )

    tn, fp, fn, tp = map(
        int,
        matrix.ravel()
    )

    return {

        "accuracy": float(
            accuracy_score(actual, predicted)
        ),

        "precision": float(
            precision_score(
                actual,
                predicted,
                zero_division=0
            )
        ),

        "recall": float(
            recall_score(
                actual,
                predicted,
                zero_division=0
            )
        ),

        "f1_score": float(
            f1_score(
                actual,
                predicted,
                zero_division=0
            )
        ),

        "specificity":
            tn / (tn + fp) if tn + fp else None,

        "false_positive_rate":
            fp / (fp + tn) if fp + tn else None,

        "false_negative_rate":
            fn / (fn + tp) if fn + tp else None,

        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn

    }


# ==========================================
# THRESHOLD EVALUATION
# ==========================================

def evaluate_thresholds(df):

    records = []

    for threshold in range(10, 101, 5):

        predicted = (
            df["similarity"] < threshold
        ).astype(int)

        metrics = calculate_metrics(
            df["actual"],
            predicted
        )

        records.append({
            "threshold": threshold,
            **metrics
        })

    results = pd.DataFrame(records)

    results.to_csv(
        OUTPUT / "threshold_evaluation.csv",
        index=False
    )

    plt.figure(figsize=(10, 6))

    for metric in [
        "accuracy",
        "precision",
        "recall",
        "f1_score"
    ]:

        plt.plot(
            results["threshold"],
            results[metric] * 100,
            marker="o",
            label=metric.replace("_", " ").title()
        )

    plt.xlabel("Similarity Threshold (%)")
    plt.ylabel("Performance (%)")
    plt.title("Similarity Threshold Evaluation")
    plt.legend()
    plt.grid(alpha=0.3)

    save_graph("threshold_evaluation.png")

    best = results.sort_values(
        ["f1_score", "threshold"],
        ascending=[False, True]
    ).iloc[0]

    summary = {

        "best_observed_threshold":
            int(best["threshold"]),

        "f1_score":
            float(best["f1_score"]),

        "accuracy":
            float(best["accuracy"]),

        "method":
            "Exploratory similarity-only threshold sweep",

        "warning":
            "Selected using synthetic test cases. "
            "Not independently validated."

    }

    with open(
        OUTPUT / "threshold_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(summary, file, indent=4)

    print("\nTHRESHOLD ANALYSIS")

    print(
        "Best observed threshold:",
        summary["best_observed_threshold"]
    )

    print(
        "Threshold F1-score:",
        round(summary["f1_score"] * 100, 2)
    )


# ==========================================
# MAIN EVALUATION
# ==========================================

def evaluate():

    print("=" * 60)
    print("WEB GUARD AI")
    print("CONTENT INTEGRITY PERFORMANCE EVALUATION")
    print("=" * 60)

    cases = create_test_cases()

    records = []
    failures = []

    for index, case in enumerate(cases):

        start = time.perf_counter()

        try:

            result = analyze_content(
                case["original"],
                case["current"]
            )

            elapsed = time.perf_counter() - start

            similarity = float(
                result["similarity"]
            )

            if (
                not np.isfinite(similarity)
                or not 0 <= similarity <= 100
            ):

                raise ValueError(
                    "Invalid similarity value."
                )

            risk = result["risk_level"]

            if risk not in [
                "Low",
                "Medium",
                "High"
            ]:

                raise ValueError(
                    f"Unexpected risk level: {risk}"
                )

            predicted = int(risk == "High")

            records.append({

                "website": case["website"],

                "scenario": case["scenario"],

                "actual": case["actual"],

                "predicted": predicted,

                "similarity": similarity,

                "risk_level": risk,

                "detection_status":
                    result.get("status", ""),

                "hash_changed":
                    result.get("hash_changed"),

                "title_changed":
                    result.get("title_changed"),

                "suspicious_keywords": ", ".join(
                    result.get("suspicious_keywords", [])
                ),

                "inference_seconds": elapsed

            })

            print(
                f"[{index + 1}/{len(cases)}] "
                f"{case['scenario']} -> {risk}"
            )

        except Exception as error:

            failures.append({

                "website": case["website"],

                "scenario": case["scenario"],

                "error": str(error)

            })

            print("[FAILED]", error)

    pd.DataFrame(
        failures,
        columns=[
            "website",
            "scenario",
            "error"
        ]
    ).to_csv(
        OUTPUT / "failed_cases.csv",
        index=False
    )

    if not records:

        raise RuntimeError(
            "No successful content predictions."
        )

    df = pd.DataFrame(records)

    df["correct"] = (
        df["actual"] == df["predicted"]
    )

    df.to_csv(
        OUTPUT / "predictions.csv",
        index=False
    )

    actual = df["actual"]
    predicted = df["predicted"]

    metrics = calculate_metrics(
        actual,
        predicted
    )

    metrics.update({

        "attempted_samples": len(cases),

        "successful_predictions": len(df),

        "failed_predictions": len(failures),

        "prediction_coverage":
            len(df) / len(cases),

        "average_inference_seconds": float(
            df["inference_seconds"].mean()
        ),

        "dataset_type":
            "Synthetic controlled scenarios",

        "positive_class":
            "Simulated defacement"

    })

    # GRAPH 1: CONFUSION MATRIX

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=[0, 1]
    )

    fig, ax = plt.subplots(figsize=(7, 6))

    ConfusionMatrixDisplay(
        matrix,
        display_labels=[
            "Legitimate",
            "Defacement"
        ]
    ).plot(
        ax=ax,
        cmap="Purples",
        values_format="d"
    )

    ax.set_title(
        "Content Integrity Confusion Matrix"
    )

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
        metrics["precision"] * 100,
        metrics["recall"] * 100,
        metrics["f1_score"] * 100
    ]

    plt.figure(figsize=(8, 5))

    bars = plt.bar(
        names,
        values,
        color=[
            "#0891b2",
            "#8b5cf6",
            "#22c55e",
            "#f59e0b"
        ]
    )

    plt.bar_label(
        bars,
        fmt="%.2f%%",
        padding=4
    )

    plt.ylim(0, 110)
    plt.ylabel("Performance (%)")
    plt.title("Content Integrity Performance")

    save_graph("overall_performance.png")

    # GRAPH 3: SCENARIO PERFORMANCE

    scenario_accuracy = (
        df.groupby("scenario")["correct"].mean()
        * 100
    )

    plt.figure(figsize=(10, 7))

    bars = plt.barh(
        scenario_accuracy.index,
        scenario_accuracy.values,
        color="#0891b2"
    )

    plt.bar_label(
        bars,
        fmt="%.1f%%",
        padding=3
    )

    plt.xlim(0, 115)
    plt.xlabel("Correct Predictions (%)")
    plt.title("Scenario-wise Performance")

    save_graph("scenario_performance.png")

    # GRAPH 4: SIMILARITY DISTRIBUTION

    plt.figure(figsize=(9, 5))

    plt.boxplot([
        df[df["actual"] == 0]["similarity"],
        df[df["actual"] == 1]["similarity"]
    ])

    plt.xticks(
        [1, 2],
        ["Legitimate", "Defacement"]
    )

    plt.ylabel("Content Similarity (%)")
    plt.title("Content Similarity Distribution")

    save_graph("similarity_distribution.png")

    # GRAPH 5: ROC CURVE

    metrics["similarity_roc_auc"] = None

    if actual.nunique() == 2:

        scores = 1 - df["similarity"] / 100

        fpr, tpr, _ = roc_curve(
            actual,
            scores
        )

        roc_auc = float(
            auc(fpr, tpr)
        )

        metrics["similarity_roc_auc"] = roc_auc

        plt.figure(figsize=(8, 6))

        plt.plot(
            fpr,
            tpr,
            color="#8b5cf6",
            label=f"AUC = {roc_auc:.3f}"
        )

        plt.plot(
            [0, 1],
            [0, 1],
            "--",
            color="gray"
        )

        plt.xlabel("False Positive Rate")
        plt.ylabel("True Positive Rate")
        plt.title("Similarity-only ROC Curve")
        plt.legend()
        plt.grid(alpha=0.2)

        save_graph("roc_curve.png")

    # SAVE INCORRECT PREDICTIONS

    df[~df["correct"]].to_csv(
        OUTPUT / "incorrect_predictions.csv",
        index=False
    )

    # THRESHOLD ANALYSIS

    evaluate_thresholds(df)

    # SAVE FINAL METRICS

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

    print("\n" + "=" * 60)
    print("FINAL CONTENT DETECTION RESULTS")
    print("=" * 60)

    print("Total test cases:", len(cases))
    print("Successful predictions:", len(df))
    print("Failed predictions:", len(failures))

    for key in [
        "accuracy",
        "precision",
        "recall",
        "f1_score"
    ]:

        print(
            f"{key}: {metrics[key] * 100:.2f}%"
        )

    print("\nResults saved to:", OUTPUT)

    print("\nCONTENT EVALUATION COMPLETED")

    return metrics


if __name__ == "__main__":

    evaluate()
