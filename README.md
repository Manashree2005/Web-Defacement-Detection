
# 🛡️ WEB GUARD AI

### Intelligent Web Defacement Detection and Monitoring System

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Flask](https://img.shields.io/badge/Backend-Flask-green)
![AI](https://img.shields.io/badge/AI-URLBERT-purple)
![Database](https://img.shields.io/badge/Database-SQLite-blue)
![Tests](https://img.shields.io/badge/Tests-46%2F46_Passed-brightgreen)

## 📌 Project Overview

WEB GUARD AI is an intelligent cybersecurity system designed
to classify potentially malicious URLs, monitor website
content integrity and identify potential web defacement.

The system integrates a pretrained URLBERT model, machine
learning, natural language processing, cryptographic hashing
and automated website monitoring through an interactive
cybersecurity dashboard.

## 🎯 Project Objectives

- Identify potentially malicious URLs.
- Detect suspicious website content modifications.
- Maintain trusted website content baselines.
- Automate website integrity monitoring.
- Generate security alerts and reports.
- Visualize model performance and security analytics.

## 🚀 Key Features

- URLBERT malicious URL classification
- Website crawling and content extraction
- SHA-256 integrity verification
- TF-IDF and cosine similarity analysis
- Suspicious keyword detection
- Trusted baseline management
- Baseline version history and restoration
- Automatic website monitoring
- Email notification support
- Interactive security analytics
- PDF security report generation
- Defacement simulation laboratory
- Model performance dashboard
- Scan history
- Customizable dashboard themes

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Deep Learning | URLBERT, PyTorch |
| Machine Learning | Scikit-learn |
| NLP | TF-IDF |
| Similarity Analysis | Cosine Similarity |
| Integrity Verification | SHA-256 |
| Web Crawling | Requests, BeautifulSoup |
| Database | SQLite |
| Visualization | Chart.js, Matplotlib |
| Reports | ReportLab |
| Notifications | SMTP |
| Scheduling | Python Threading |
| IDE | VS Code |

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[User Dashboard] --> B[Flask Backend]
    B --> C[URLBERT Classifier]
    B --> D[Website Crawler]
    D --> E[Content Preprocessing]
    E --> F[Content Integrity Engine]
    G[Trusted Baseline] --> F
    C --> H[SQLite Database]
    F --> H
    F --> I[Security Alerts]
    H --> J[Security Analytics]
    H --> K[PDF Reports]
    L[Automatic Monitoring] --> D
    I --> M[Email Notifications]
```

## 🧠 Detection Methodology

### URL Classification

The pretrained URLBERT model classifies URLs into
four categories:

- Benign
- Defacement
- Malware
- Phishing

### Content Integrity Detection

The current website content is compared against
a trusted baseline using:

1. HTML content extraction
2. Text preprocessing
3. SHA-256 hash comparison
4. TF-IDF vectorization
5. Cosine similarity calculation
6. Suspicious phrase detection
7. Risk classification
8. Security alert generation

URL classification alone does not establish that
a webpage has actually been defaced.

## 📊 Model Performance

| Detection Module | Accuracy |
|---|---:|
| URLBERT Classifier | 96.95% |
| Content Integrity Engine | 60.00% |

### Content Integrity Evaluation

| Metric | Result |
|---|---:|
| Total synthetic test cases | 100 |
| Successful predictions | 100 |
| Failed executions | 0 |
| Accuracy | 60.00% |
| Precision | 66.67% |
| Recall | 40.00% |
| F1-score | 50.00% |
| Specificity | 80.00% |
| Similarity-only ROC-AUC | 0.58 |

### Confusion Matrix

| Actual / Predicted | Legitimate | Defacement |
|---|---:|---:|
| Legitimate | 40 | 10 |
| Simulated Defacement | 30 | 20 |

### URLBERT Confusion Matrix

![URLBERT Confusion Matrix](evaluation_results/urlbert/confusion_matrix.png)

### Content Integrity Confusion Matrix

![Content Confusion Matrix](evaluation_results/content/confusion_matrix.png)

The content evaluation uses controlled synthetic scenarios.
URLBERT training-data overlap has not been independently
verified. The two modules perform different detection tasks,
so their accuracy values must not be combined.

## 🧪 System Integration Testing

| Test Category | Passed |
|---|---:|
| Website Pages | 5/5 |
| Backend APIs | 8/8 |
| Database Integrity | 2/2 |
| Content Detection | 2/2 |
| Model Performance | 14/14 |
| Frontend Files | 14/14 |
| Invalid Request Handling | 1/1 |
| **Total** | **46/46** |

- Executed tests: 46
- Passed tests: 46
- Failed tests: 0
- Automated test pass rate: 100%
- Manual checks reserved for verification: 8

The integration test pass rate is not the same as
model prediction accuracy.

## 📂 Project Structure

```text
Web-Defacement-Detection/
│
├── app.py
├── scanner.py
├── README.md
├── requirements.txt
├── requirements-lock.txt
├── .gitignore
├── .env.example
│
├── crawler/
├── preprocessing/
├── model/
├── detection/
├── database/
├── notifications/
├── reports/
├── routes/
├── templates/
├── static/
├── evaluation/
├── evaluation_results/
│   ├── urlbert/
│   └── content/
│
├── test_pages/
├── test_baseline.py
├── test_baseline_versions.py
├── test_content_analyzer.py
├── test_crawler.py
├── test_database.py
├── test_email.py
├── test_integrity_report.py
├── test_live_monitor.py
├── test_monitor.py
├── test_preprocessing.py
├── test_scheduler.py
└── test_final_system.py
```

## ⚙️ Installation

### 1. Clone the Repository

Copy the repository URL from the GitHub Code button.

Navigate to the cloned project directory:

```cmd
cd Web-Defacement-Detection
```

### 2. Create a Virtual Environment

```cmd
python -m venv venv
```

### 3. Activate the Virtual Environment

Windows CMD:

```cmd
venv\Scripts\activate.bat
```

### 4. Install Dependencies

```cmd
python -m pip install -r requirements-lock.txt
```

If the lock file is unavailable, use:

```cmd
python -m pip install -r requirements.txt
```

An internet connection may be required for the initial
pretrained model download.

### 5. Configure Environment Variables

```cmd
copy .env.example .env
```

Configure SMTP credentials if email notifications
are required. Otherwise, keep email delivery disabled.

Never upload the actual .env file to GitHub.

## ▶️ Run the Application

```cmd
python app.py
```

Open the following URL in your browser:

http://127.0.0.1:5000/

## 🖥️ Application Modules

| Module | Route |
|---|---|
| Main Dashboard | / |
| URL Scanner | /#scanner |
| Website Monitoring | /monitoring |
| Trusted Baselines | /baseline-management |
| Security Analytics | /security-analytics |
| Model Performance | /model-performance |
| Simulation Laboratory | /#simulation |
| Scan History | /#history |
| Settings | /#settings |

## 📈 Run Performance Evaluation

### Content Integrity Evaluation

```cmd
python -m evaluation.evaluate_content
```

### URLBERT Evaluation

Download the Malicious URLs dataset separately:

https://www.kaggle.com/datasets/sid321axn/malicious-urls-dataset

Place the CSV file at:

```text
datasets/malicious_urls.csv
```

The expected columns are url and type.

Prepare the dataset:

```cmd
python -m evaluation.prepare_dataset
```

Run the evaluation:

```cmd
python -m evaluation.evaluate_urlbert --samples 100
```

Evaluation results are saved in the evaluation_results
directory. Rerunning evaluations may overwrite previous
results. Dataset URLs are classified without visiting them.

## 🧪 Run System Tests

Stop Flask and automatic monitoring before testing.
Disable real email delivery during automated tests.

```cmd
python test_final_system.py
```

Check dependencies:

```cmd
python -m pip check
```

## 📸 Application Screenshots

Application screenshots can be added here after capturing
the dashboard, website monitoring, security analytics,
model performance and simulation laboratory pages.

## 🔒 Security and Privacy

The following files are excluded from version control:

- Environment variables and credentials
- Private SQLite databases
- Virtual environments
- Raw malicious URL datasets
- Generated security reports
- Python cache files

Website monitoring must only be performed on websites
for which appropriate authorization has been obtained.

## 🔮 Future Enhancements

- Improved content detection accuracy
- Advanced semantic content analysis
- Visual webpage defacement detection
- Improved subtle tampering detection
- Independent real-world dataset validation
- Production-grade authentication
- Hardened website crawler isolation
- Cloud-based monitoring
- Distributed monitoring architecture

## ⚠️ Disclaimer

WEB GUARD AI is an academic cybersecurity prototype
intended for educational and authorized security
monitoring purposes.

Predictions indicate potential risks and require manual
verification. The system is not intended for production
deployment without additional security hardening.

## 👩‍💻 Developer

**Manashree K. A.**

WEB GUARD AI — Web Defacement Detection System

---

⭐ If you find this project useful, consider starring
the repository.
