
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_NAME = "CrabInHoney/urlbert-tiny-v4-malicious-url-classifier"

print("Loading URLBERT model...")

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_NAME
)

model.to(device)
model.eval()

print("URLBERT loaded successfully!")
print("Running on:", device)


LABELS = {
    0: "Benign",
    1: "Defacement",
    2: "Malware",
    3: "Phishing"
}


def predict_url(url):
    """Classify a URL into one of four categories."""

    inputs = tokenizer(
        url,
        return_tensors="pt",
        truncation=True,
        max_length=128
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.softmax(
        outputs.logits,
        dim=1
    )[0]

    predicted_id = int(torch.argmax(probabilities))

    return {
        "url": url,
        "prediction": LABELS[predicted_id],
        "confidence": float(probabilities[predicted_id]),
        "all_scores": {
            LABELS[i]: float(probabilities[i])
            for i in range(len(LABELS))
        }
    }

if __name__ == "__main__":

    print("\nModel label configuration:")
    print(model.config.id2label)

    test_urls = [
        "https://example.com",
        "https://example.com/",
        "http://example.com",
        "www.example.com",
        "example.com"
    ]

    for url in test_urls:
        result = predict_url(url)

        print("\n------------------------------")
        print("URL:", url)
        print("Prediction:", result["prediction"])
        print(
            "Confidence:",
            f"{result['confidence'] * 100:.2f}%"
        )
