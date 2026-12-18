
from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# Configuration

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "datasets"

OUTPUT_DIR = BASE_DIR / "evaluation_results" / "urlbert"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CLASSES = [
    "benign",
    "defacement",
    "phishing",
    "malware"
]

COLORS = [
    "#22c55e",
    "#8b5cf6",
    "#f59e0b",
    "#ef4444"
]

SAMPLES_PER_CLASS = 100


# Load original dataset

print("=" * 60)
print("WEB GUARD AI - DATASET PREPROCESSING")
print("=" * 60)

df = pd.read_csv(
    DATASET_DIR / "malicious_urls.csv"
)

df.columns = df.columns.str.strip().str.lower()

print("\nOriginal dataset shape:", df.shape)
print("Columns:", df.columns.tolist())

if not {"url", "type"}.issubset(df.columns):
    raise ValueError(
        "Dataset must contain url and type columns."
    )

original_count = len(df)


# Clean dataset

df = df[["url", "type"]].copy()

df = df.dropna(subset=["url", "type"])

df["url"] = df["url"].astype(str).str.strip()

df["type"] = (
    df["type"].astype(str).str.strip().str.lower()
)

df = df[df["url"] != ""]

df = df[df["type"].isin(CLASSES)]


# Remove conflicting labels

label_counts = df.groupby("url")["type"].nunique()

conflicts = label_counts[label_counts > 1].index

df = df[~df["url"].isin(conflicts)]


# Remove duplicate URLs

df = df.drop_duplicates(
    subset=["url"]
).reset_index(drop=True)

distribution = (
    df["type"]
    .value_counts()
    .reindex(CLASSES, fill_value=0)
)

print("\nCleaned dataset distribution:")

print(distribution)

if distribution.min() < 2:
    raise ValueError(
        "Insufficient samples in one or more classes."
    )


# Save cleaned dataset

df.to_csv(
    DATASET_DIR / "cleaned_urls.csv",
    index=False
)

print("\nCleaned dataset saved successfully.")


# Generate balanced evaluation dataset

sample_count = min(
    SAMPLES_PER_CLASS,
    int(distribution.min())
)

balanced = pd.concat(

    [
        df[df["type"] == label].sample(
            n=sample_count,
            random_state=42
        )
        for label in CLASSES
    ],

    ignore_index=True

)

balanced = balanced.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)

balanced.to_csv(
    DATASET_DIR / "evaluation_urls.csv",
    index=False
)

print("\nBalanced evaluation dataset:")

print(balanced["type"].value_counts())


# Generate graphs

def generate_graph(counts, title, filename):

    plt.figure(figsize=(10, 6))

    bars = plt.bar(
        [label.title() for label in CLASSES],
        counts.values,
        color=COLORS,
        edgecolor="black"
    )

    plt.bar_label(
        bars,
        padding=4,
        fmt="%d"
    )

    plt.title(
        title,
        fontsize=15,
        fontweight="bold"
    )

    plt.xlabel("URL Categories")
    plt.ylabel("Number of URLs")

    plt.ylim(0, counts.max() * 1.2)

    plt.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


generate_graph(
    distribution,
    "Malicious URL Dataset Distribution",
    "cleaned_dataset_distribution.png"
)

generate_graph(
    balanced["type"].value_counts().reindex(
        CLASSES,
        fill_value=0
    ),
    "Balanced URLBERT Evaluation Dataset",
    "balanced_dataset_distribution.png"
)


# Final summary

print("\n" + "=" * 60)

print("DATASET PREPROCESSING SUMMARY")

print("=" * 60)

print("Original URLs:", original_count)

print("Cleaned URLs:", len(df))

print("Removed URLs:", original_count - len(df))

print("Evaluation samples:", len(balanced))

print("Samples per class:", sample_count)

print("Graphs saved to:", OUTPUT_DIR)

print("\nDATASET PREPROCESSING COMPLETED SUCCESSFULLY")

print("=" * 60)
