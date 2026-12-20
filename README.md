<div align="center">

# 📧 SpamFinder: Email & SMS Spam Detector

**Paste any email or text message and find out in seconds whether it's spam, and exactly why.**

A machine-learning web app built with scikit-learn, NLTK and FastAPI, with a modern web interface,
a 3D scanner animation, a REST API, a Streamlit app and a command-line tool.

[**🌐 Live demo**](https://spamfinder-jeko.onrender.com) · [**🔍 Open the scanner**](https://spamfinder-jeko.onrender.com/app/) · [**📖 API docs**](https://spamfinder-jeko.onrender.com/docs)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.10-F7931E?logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D-000000?logo=threedotjs&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-14%20passing-brightgreen)
![Accuracy](https://img.shields.io/badge/accuracy-98.7%25-success)

<img src="docs/screenshots/landing-hero.jpg" alt="SpamFinder landing page" width="900" />

</div>

> **Note:** the live demo runs on Render's free plan. If nobody has used it for a while, the first visit can take up to a minute while the server wakes up.

---

## 📑 Table of contents

- [About the project](#-about-the-project)
- [Screenshots](#-screenshots)
- [Features](#-features)
- [How it works](#-how-it-works)
- [Model performance](#-model-performance)
- [Tech stack](#-tech-stack)
- [Project structure](#-project-structure)
- [Getting started](#-getting-started)
- [Usage](#-usage): web app, REST API, command line, Streamlit
- [Deployment](#-deployment)
- [Testing](#-testing)
- [Limitations](#-limitations)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)

---

## 💡 About the project

Spam and scam messages, such as fake prizes, bogus bank alerts and "act now" pressure, are a daily nuisance and
a real security risk. **SpamFinder** gives anyone a quick second opinion: paste a message and it tells you
whether it looks like spam, how confident it is, and which words gave it away.

The project covers the full machine-learning workflow:

1. **Data:** the public [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) dataset (5,572 labelled messages, 5,169 after removing duplicates).
2. **Preprocessing:** NLP cleaning with NLTK (tokenizing, stop-word removal, stemming).
3. **Modelling:** five classifiers are trained and compared, and the best one by F1 score is deployed.
4. **Explainability:** every prediction lists the words that pushed it towards spam.
5. **Product:** a user-friendly web app, a REST API and a CLI, packaged with Docker and deployed to the cloud.

---

## 📸 Screenshots

### Landing page

| Hero section | Common scams & safety tips |
|---|---|
| <img src="docs/screenshots/landing-hero.jpg" alt="Landing page hero" /> | <img src="docs/screenshots/landing-scams.jpg" alt="Common scams section" /> |

### Scanner app

| Spam detected | Safe message |
|---|---|
| <img src="docs/screenshots/scanner-spam.jpg" alt="Scanner flagging a spam message" /> | <img src="docs/screenshots/scanner-safe.jpg" alt="Scanner showing a safe message" /> |

| Checking many messages at once | Accuracy, explained in plain language |
|---|---|
| <img src="docs/screenshots/scanner-batch.jpg" alt="Batch check of a CSV file" /> | <img src="docs/screenshots/scanner-accuracy.jpg" alt="Accuracy tab" /> |

### Mobile

<img src="docs/screenshots/mobile.jpg" alt="SpamFinder on a phone" width="300" />

---

## ✨ Features

### For everyday users

| | Feature | What it does |
|---|---|---|
| ⚡ | **Instant verdict** | "Looks like spam" or "Looks safe" in under a second |
| 📊 | **Spam chance** | Shows how likely the message is to be spam (0–100%), not just a label |
| 🖍️ | **Warning signs** | Highlights the suspicious words (e.g. *prize*, *urgent*, *claim*) right inside your message |
| 🛡️ | **Safety advice** | Tells you what to do next: don't click links, don't share codes, and so on |
| 🎚️ | **Adjustable strictness** | One slider: *catch more spam* ↔ *fewer false alarms* |
| 📁 | **Check many messages** | Upload a CSV or TXT file, see the riskiest messages first, download the results |
| 🕘 | **Recent checks** | Your last checks, stored only in your own browser |
| 🌌 | **3D scanner** | An animated Three.js core that glows amber while checking, then red for spam or green for safe |
| 📱 | **Responsive** | Works on phones, tablets and desktops, and respects reduced-motion settings |
| 🔒 | **Private** | Messages are checked and forgotten: nothing is saved on the server |

### For developers

| | Feature | What it does |
|---|---|---|
| 🔌 | **REST API** | `POST /api/predict`, `POST /api/batch`, `GET /api/metrics`, with interactive docs at `/docs` |
| 💻 | **CLI** | `python predict.py "message"`, which also accepts files, stdin and JSON output |
| 🔁 | **Reproducible training** | `python train.py` retrains all models and saves the best one with its metrics |
| 🧪 | **Tests** | A 14-test `pytest` suite covering preprocessing, prediction and every API endpoint |
| 🐳 | **Docker** | A lean image with pinned dependencies, ready for Render, Railway, Fly.io or any Docker host |
| 📈 | **Streamlit app** | An alternative UI with a model dashboard and confusion matrix |

---

## 🧠 How it works

```
 Message ──► Clean text ──► TF-IDF vector ──► Classifier ──► Spam probability ──► Verdict + warning signs
             (NLTK)         (3,000 terms)     (Extra Trees)    (0–1)               (threshold, default 0.5)
```

1. **Preprocessing** (`spam_utils.transform_text`)
   - Convert to lowercase and split into tokens with NLTK.
   - Keep only alphanumeric tokens, and drop English stop words ("the", "is", …) and punctuation.
   - Reduce each word to its stem with the Porter stemmer ("winning" and "wins" become "win").
2. **Vectorizing:** a TF-IDF vectorizer turns the cleaned text into weights for the **3,000** most frequent terms.
3. **Classifying:** the trained model returns the probability that the message is spam. The message is
   labelled spam when that probability is at or above the **threshold** (0.5 by default, adjustable by the user).
4. **Explaining:** during training, every term gets a *spam score* (the log-ratio of its average TF-IDF weight in
   spam versus normal messages). The 300 strongest are saved in `spam_terms.json`, and any that appear in your
   message are listed and highlighted as warning signs.

---

## 📊 Model performance

Five models were trained on the same stratified 80/20 split and evaluated on **1,034 messages they had never seen**.
The model with the best **F1 score** is deployed.

| Model | Accuracy | Precision | Recall | F1 score |
|---|---:|---:|---:|---:|
| 🏆 **Extra Trees** *(deployed)* | **98.7%** | **98.4%** | **91.6%** | **94.9%** |
| Linear SVM | 98.5% | 94.6% | 93.9% | 94.3% |
| Random Forest | 98.4% | 100.0% | 87.0% | 93.1% |
| Multinomial Naive Bayes | 97.9% | 100.0% | 83.2% | 90.8% |
| Logistic Regression | 97.3% | 86.0% | 93.9% | 89.8% |

**Confusion matrix of the deployed model (test set)**

| | Predicted: not spam | Predicted: spam |
|---|---:|---:|
| **Actual: not spam** | 901 ✅ | 2 ❌ |
| **Actual: spam** | 11 ❌ | 120 ✅ |

In plain terms: only **2 of 903** genuine messages were wrongly flagged, and **120 of 131** spam messages were caught.
High precision was a deliberate goal, because wrongly flagging a genuine message is worse for users than missing the occasional spam.

---

## 🛠️ Tech stack

| Layer | Technologies |
|---|---|
| Machine learning | scikit-learn (TF-IDF, Extra Trees, SVM, Naive Bayes, Logistic Regression, Random Forest), NumPy, pandas |
| NLP | NLTK (tokenizer, stop words, Porter stemmer) |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | HTML, CSS and vanilla JavaScript; Three.js for the 3D scanner; Inter font |
| Alternative UI | Streamlit |
| Testing | pytest, FastAPI TestClient (httpx) |
| Deployment | Docker, Render (Blueprint `render.yaml`) |

---

## 🗂️ Project structure

```
Email_spam_detector/
├── api.py                 # FastAPI app: REST API + serves the web frontend
├── spam_utils.py          # Text preprocessing + SpamDetector class (shared by everything)
├── train.py               # Trains and compares 5 models, saves the best one
├── predict.py             # Command-line predictor
├── app.py                 # Streamlit app (alternative UI)
├── web/
│   ├── index.html         # Landing page
│   ├── landing.css        #   └ styles
│   ├── landing.js         #   └ live stats, example preview, try-it demo
│   └── app/               # Scanner app
│       ├── index.html     #   └ layout
│       ├── style.css      #   └ styles
│       ├── app.js         #   └ checking, batch upload, history, accuracy tab
│       └── scene.js       #   └ Three.js 3D scanner animation
├── tests/
│   ├── test_spam_utils.py # Preprocessing and prediction tests
│   └── test_api.py        # API and web page tests
├── docs/screenshots/      # Images used in this README
├── Email_spam.ipynb       # Original data exploration notebook
├── spam.csv               # Dataset (SMS Spam Collection)
├── model.pkl              # Trained classifier         ┐
├── vectorizer.pkl         # Fitted TF-IDF vectorizer   │ created by
├── metrics.json           # Evaluation results         │ train.py
├── spam_terms.json        # Spam-indicator words       ┘
├── Dockerfile             # Production container
├── render.yaml            # Render deployment blueprint
├── requirements.txt       # Full dependencies (development)
└── requirements-deploy.txt# Minimal pinned dependencies (production)
```

---

## 🚀 Getting started

### Prerequisites

- Python **3.10 or newer** (3.12 recommended)
- Git

### 1. Clone and install

```bash
git clone https://github.com/himanshugithub360/Email_spam_detector.git
cd Email_spam_detector

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

The NLTK data it needs (`punkt`, `punkt_tab`, `stopwords`) downloads automatically the first time it's used.

### 2. Start the web app

```bash
uvicorn api:app --reload
```

| Page | URL |
|---|---|
| Landing page | http://localhost:8000 |
| Scanner | http://localhost:8000/app/ |
| Interactive API docs | http://localhost:8000/docs |

### 3. (Optional) Retrain the model

The repository already includes a trained model. Retrain it if you change the dataset or upgrade scikit-learn:

```bash
python train.py
```

This trains all five models, prints a comparison table, and saves the best one by F1 score together with
`metrics.json` and `spam_terms.json`.

---

## 📖 Usage

### Web app

1. Open the scanner at `/app/`.
2. Paste a message, or click one of the examples.
3. Optionally adjust **How strict should it be?**
4. Click **Check message** to see the verdict, the spam chance, safety advice and the highlighted warning signs.
5. Use **Many messages** to upload a CSV (you pick the text column) or a TXT file (one message per line),
   then download the results as a CSV.

### REST API

**Check one message**

```bash
curl -X POST https://spamfinder-jeko.onrender.com/api/predict \
     -H "Content-Type: application/json" \
     -d '{"text": "WINNER! Claim your free prize now, call 09061701461", "threshold": 0.5}'
```

```json
{
  "text": "WINNER! Claim your free prize now, call 09061701461",
  "label": "Spam",
  "is_spam": true,
  "spam_probability": 0.84,
  "spam_words": ["claim", "prize", "free", "winner", "call"]
}
```

**All endpoints**

| Method | Endpoint | Body | Returns |
|---|---|---|---|
| `GET` | `/api/health` | – | `{"status": "ok"}` |
| `POST` | `/api/predict` | `{"text": str, "threshold": float = 0.5}` | A single prediction (see above) |
| `POST` | `/api/batch` | `{"texts": [str], "threshold": float = 0.5}` (max 5,000) | `{"count", "spam", "results": [...]}` |
| `GET` | `/api/metrics` | – | Scores for every model, the confusion matrix and the top spam terms |

An empty message, or a threshold outside 0–1, returns `422 Unprocessable Entity`.

**Python example**

```python
import requests

res = requests.post(
    "https://spamfinder-jeko.onrender.com/api/predict",
    json={"text": "Are we still meeting for lunch tomorrow?"},
)
print(res.json()["label"])  # Not Spam
```

### Command line

```bash
python predict.py "Congratulations! You've won a free iPhone. Click here to claim now"
python predict.py "Are we still meeting for lunch tomorrow?" --threshold 0.6
python predict.py --file messages.txt --json      # one message per line
echo "see you at 5" | python predict.py -          # read from stdin
```

### Streamlit app

```bash
streamlit run app.py
```

Then open http://localhost:8501. It offers single checks, batch upload, a model dashboard and session history.

---

## ☁️ Deployment

The app is live at **https://spamfinder-jeko.onrender.com** and redeploys automatically on every push to `main`.

**Deploy your own copy in one click:**

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/himanshugithub360/Email_spam_detector)

**Or run it anywhere with Docker:**

```bash
docker build -t spamfinder .
docker run -p 7860:7860 spamfinder
# open http://localhost:7860
```

The image uses minimal, pinned dependencies (`requirements-deploy.txt`), with scikit-learn matching the version the
model was trained with. NLTK data is built into the image and the app runs as a non-root user. It listens on `$PORT`,
or on 7860 by default, so it also works on Railway, Fly.io and Hugging Face Spaces.

---

## 🧪 Testing

```bash
pytest
```

The 14 tests cover text preprocessing, predictions and thresholds, every API endpoint (including validation
errors), and serving of the landing page and scanner.

---

## ⚠️ Limitations

- **Trained on SMS-style English messages.** Long, heavily formatted emails or other languages may score less accurately.
- **Word-based model.** It judges the words used, not links, senders or attachments, so a cleverly worded scam can
  slip through. Some newer scam styles (e.g. fake parcel-fee texts) are under-represented in the 2012 dataset.
- **A second opinion, not a guarantee.** Always be careful with messages that ask for money, passwords or one-time codes.

---

## 🛣️ Roadmap

- [ ] Transformer model (e.g. DistilBERT) for better recall on newer scam styles
- [ ] Link and sender analysis alongside the text
- [ ] Browser extension and Gmail / Outlook add-on
- [ ] Multilingual support
- [ ] User feedback ("this was wrong") to improve the model over time

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository.
2. Create a branch: `git checkout -b feature/my-feature`
3. Make your changes and run `pytest`.
4. Commit and push: `git commit -m "Add my feature"` and `git push origin feature/my-feature`
5. Open a pull request.

For bigger changes, please open an issue first to discuss what you'd like to change.

---

<div align="center">

Made with ❤️ by [himanshugithub360](https://github.com/himanshugithub360)

If you find this project useful, please consider giving it a ⭐

</div>
