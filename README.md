# 📧 Email / SMS Spam Detector

A machine-learning app that tells you whether an email or SMS message is **spam** or **not spam**.
It uses classic NLP preprocessing (tokenizing, stop-word removal, stemming), a **TF-IDF** vectorizer and a
scikit-learn classifier, served through an interactive **3D web app** (Three.js + FastAPI), a Streamlit app and a command-line tool.

**🌐 Live demo: https://spamfinder-jeko.onrender.com** · [Open the scanner](https://spamfinder-jeko.onrender.com/app/)
> Hosted on Render's free plan: the first visit after a quiet spell can take up to a minute while it wakes up.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-orange) ![Streamlit](https://img.shields.io/badge/Streamlit-app-red)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🏠 **Landing page** | A friendly page for everyday users: how it works, common scams and safety tips, and a "try it" demo |
| 🌌 **Scanner app** | A clean checker for one message or a whole list, with plain-language results, safety advice and a 3D scanner core that turns 🟢 green for safe or 🔴 red for spam |
| 🔌 **REST API** | FastAPI endpoints `/api/predict`, `/api/batch`, `/api/metrics` |
| 🔍 **Single message check** | Paste any email/SMS and get an instant *Spam* / *Not Spam* verdict |
| 📊 **Confidence score** | Shows the spam probability, not just a label |
| 🎚️ **Adjustable threshold** | Make the filter stricter or more lenient from the sidebar |
| 🖍️ **Spam-word highlighting** | Highlights the words in your message that are typical of spam |
| 📁 **Batch mode** | Upload a CSV/TXT file, classify every row, and download the results |
| 📈 **Model dashboard** | Accuracy, precision, recall, F1, confusion matrix and a comparison of all trained models |
| 🕘 **History** | Keeps the predictions made in your session |
| 💻 **CLI** | `python predict.py "your message"` – classify from the terminal (supports files and JSON output) |
| 🔁 **Reproducible training** | `python train.py` retrains several models and keeps the best one |
| ✅ **Tests** | `pytest` suite for preprocessing and prediction |

---

## 🗂️ Project structure

```
Email_spam_detector/
├── api.py               # FastAPI backend + serves the 3D frontend
├── web/
│   ├── index.html       # Landing page (landing.css, landing.js)
│   └── app/             # 3D scanner (index.html, style.css, app.js, scene.js)
├── app.py               # Streamlit web app (alternative UI)
├── predict.py           # Command-line predictor
├── train.py             # Trains models, picks the best, saves artifacts
├── spam_utils.py        # Shared text preprocessing + SpamDetector class
├── Email_spam.ipynb     # Original exploration / EDA notebook
├── spam.csv             # Dataset (SMS Spam Collection, 5,572 messages)
├── model.pkl            # Trained classifier        (created by train.py)
├── vectorizer.pkl       # Fitted TF-IDF vectorizer  (created by train.py)
├── metrics.json         # Evaluation results        (created by train.py)
├── spam_terms.json      # Top spam-indicator words  (created by train.py)
├── tests/               # pytest tests
└── requirements.txt
```

---

## 🚀 Getting started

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

The required NLTK data (`punkt`, `punkt_tab`, `stopwords`) is downloaded automatically the first time it is needed.

### 2. (Re)train the model

The repository ships with trained artifacts, but if you change the data or upgrade scikit-learn, retrain:

```bash
python train.py
```

This trains Multinomial Naive Bayes, Logistic Regression, Linear SVM, Random Forest and Extra Trees on an
80/20 split, prints a comparison table, and saves the model with the best **F1 score** together with
`metrics.json` and `spam_terms.json`.

### 3. Run the 3D web app

```bash
uvicorn api:app --reload
```

Then open http://localhost:8000 for the landing page, or go straight to the scanner at
http://localhost:8000/app/. Interactive API docs are at http://localhost:8000/docs.

> The scanner loads Three.js, and both pages load fonts, from a CDN, so the browser needs an internet connection.
> The landing page needs no JavaScript libraries and respects the user's reduced-motion setting.
> Without WebGL the app still works, just without the 3D scanner animation.

**API example**

```bash
curl -X POST http://localhost:8000/api/predict \
     -H "Content-Type: application/json" \
     -d '{"text": "WINNER! Claim your free prize now", "threshold": 0.5}'
```

### 3b. Or run the Streamlit app

```bash
streamlit run app.py
```

Then open http://localhost:8501.

### 4. Use the command line

```bash
python predict.py "Congratulations! You've won a free iPhone. Click here to claim now"
python predict.py "Are we still meeting for lunch tomorrow?" --threshold 0.6
python predict.py --file messages.txt --json      # one message per line
```

---

## ☁️ Deploy

Live at **https://spamfinder-jeko.onrender.com** (redeploys automatically on every push to `main`).

To deploy your own copy:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/himanshugithub360/Email_spam_detector)

The repo includes a `Dockerfile` and a `render.yaml`, so Render builds and runs it on its free plan with no extra setup.
The same `Dockerfile` also works on Railway, Fly.io, Hugging Face Spaces or any Docker host (it listens on `$PORT`, default 7860).

## 🧠 How it works

1. **Preprocessing** – lowercase → tokenize → keep alphanumeric tokens → remove English stop words and punctuation → Porter stemming.
2. **Vectorizing** – TF-IDF with the 3,000 most frequent terms.
3. **Classifying** – several classifiers are compared; the best by F1 is saved.
4. **Explaining** – during training, each word gets a "spam score" (how much more common it is in spam than in normal messages). The app highlights the strongest ones found in your message.

## 📊 Dataset

[SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) – 5,572 labelled messages
(≈13% spam). Duplicates are removed before training.

## 🧪 Running tests

```bash
pytest
```

## 🛣️ Ideas for the future

- Transformer-based model (e.g. DistilBERT) for higher recall
- Gmail / Outlook add-on
- Multilingual support

## 🤝 Contributing

Pull requests are welcome. For bigger changes, please open an issue first to discuss what you would like to change.
