<div align="center">

# 📧 SpamFinder: Email & SMS Spam Detector

**Paste a text, an email or a screenshot and find out in seconds whether it's a scam, which scam it is,
and exactly what to do next.**

Not just a word-counting spam filter: SpamFinder combines a machine-learning model with a **link inspector**,
**sender checks**, **de-obfuscation**, **multilingual red-flag rules** and **scam-type advice**, served through a
modern web app, a REST API, a Streamlit app and a command-line tool.

[**🌐 Live demo**](https://spamfinder-jeko.onrender.com) · [**🔍 Open the scanner**](https://spamfinder-jeko.onrender.com/app/) · [**📖 API docs**](https://spamfinder-jeko.onrender.com/docs)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.10-F7931E?logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D-000000?logo=threedotjs&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-64%20passing-brightgreen)
![Accuracy](https://img.shields.io/badge/accuracy-99.3%25-success)
![Languages](https://img.shields.io/badge/languages-7-blueviolet)

<img src="docs/screenshots/landing-hero.jpg" alt="SpamFinder landing page" width="900" />

</div>

> **Note:** the live demo runs on Render's free plan. If nobody has used it for a while, the first visit can take up to a minute while the server wakes up.

---

## 📑 Table of contents

- [About the project](#-about-the-project)
- [Screenshots](#-screenshots)
- [What makes it different](#-what-makes-it-different)
- [Features](#-features)
- [How it works](#-how-it-works)
- [Model performance](#-model-performance)
- [Tech stack](#-tech-stack)
- [Project structure](#-project-structure)
- [Getting started](#-getting-started)
- [Usage](#-usage): web app, REST API, command line, Streamlit
- [Browser extension and mail add-ons](#-browser-extension-and-mail-add-ons)
- [Deployment](#-deployment)
- [Testing](#-testing)
- [Limitations](#-limitations)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)

---

## 💡 About the project

Spam and scam messages, such as fake parcel fees, bogus bank alerts, "Hi Mum, this is my new number" and task-job
offers, are a daily nuisance and a real security risk. **SpamFinder** gives anyone a quick, clear second opinion:
paste a message and it tells you how risky it is, which kind of scam it looks like, *why*, and what to do next.

The project covers the full workflow, from data to product:

1. **Data:** the public [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)
   (5,169 unique messages) plus **480 modern messages** generated from templates in `data/make_modern_dataset.py`:
   parcel-fee, KYC, crypto, task-job, tech-support and "Hi Mum" scams, phishing emails, messages in Hindi, Hinglish,
   Spanish, French, German and Portuguese, and genuine notifications such as OTPs and bank alerts.
2. **Normalizing:** undoes the tricks scammers use to slip past filters (`FR33`, `𝐅𝐑𝐄𝐄`, `F R E E`, hidden characters,
   Cyrillic look-alike letters).
3. **Modelling:** five classifiers on word and character n-grams. The best one is chosen by its average F1 on old SMS
   spam and on modern scams.
4. **Rules and checks:** links, senders, attachments and multilingual red-flag phrases are scored alongside the model.
5. **Explaining:** every result lists its red flags with evidence, names the scam type and gives step-by-step advice.
6. **Product:** a web app, a REST API, a CLI and a Streamlit app, packaged with Docker and deployed to the cloud.

---

## 🌟 What makes it different

| A typical spam detector | SpamFinder |
|---|---|
| Says "spam" or "not spam" | Gives a **risk level** (Looks safe · Be careful · Looks like spam · Likely a scam) and a **scam type** with step-by-step advice and where to report it |
| Reads the words only | Also **inspects every link**: look-alike domains (`paypa1.com`, `arnazon.in`), raw IPs, `user@host` tricks, punycode, shorteners, risky TLDs, `.apk`/`.exe` downloads, and links whose text shows a different address than where they really go |
| Ignores who sent it | Opens **full emails (.eml)**: display-name spoofing, look-alike sender domains, Reply-To mismatches, SPF/DKIM/DMARC failures and risky attachments |
| Fooled by `FR33 C4SH` | **De-obfuscates** leetspeak, fancy Unicode letters, spaced-out letters, hidden characters and look-alike letters, and treats the attempt itself as a red flag |
| English only | Understands **English, Hindi, Hinglish, Spanish, French, German and Portuguese**, and says how reliable the result is in other languages |
| Text input only | Reads **screenshots** with on-device OCR, so the image never leaves your phone or computer |
| Learns once | Collects opt-in **👎 feedback** that can be fed straight back into training |
| Shows a probability | Lets you **share a ready-made warning** with family, with dangerous links defanged (`hxxp://evil[.]top`) |

---

## 📸 Screenshots

### Landing page

| Hero section | Common scams & safety tips |
|---|---|
| <img src="docs/screenshots/landing-hero.jpg" alt="Landing page hero" /> | <img src="docs/screenshots/landing-scams.jpg" alt="Common scams section" /> |

### Scanner app

| Full report: risk, scam type and advice | Red flags with evidence (links, sender, wording) |
|---|---|
| <img src="docs/screenshots/scanner-report.jpg" alt="Scanner report for a phishing email" /> | <img src="docs/screenshots/scanner-signals.jpg" alt="Red flags found in a phishing email" /> |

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
| 🚦 | **Four clear risk levels** | *Looks safe*, *Be careful*, *Looks like spam* or *Likely a scam*, with a 0–100% risk score |
| 🏷️ | **Scam type** | 14 types, including parcel fee, bank/KYC, phishing, task job, investment/crypto, tech support, government/tax, "Hi Mum", gift card, romance and sextortion |
| 🧭 | **What to do next** | Step-by-step advice for that scam type, plus where to report it (India 1930 / cybercrime.gov.in, US FTC, UK 7726) |
| 🔗 | **Link inspector** | Every link with its real domain, a safe/caution/danger rating and the reasons; official brand links are recognized as safe |
| ✉️ | **Email file check** | Open a `.eml` file to check the sender, Reply-To, SPF/DKIM/DMARC results and attachments |
| 🖼️ | **Screenshot reading** | Paste, drop or pick a screenshot; the text is read on your device with Tesseract.js |
| 🕵️ | **Disguise detection** | Sees through `FR33`, `𝐅𝐑𝐄𝐄`, `F R E E`, hidden characters and look-alike letters |
| 🌍 | **7 languages** | English, Hindi, Hinglish, Spanish, French, German, Portuguese, with a note when the language is less well covered |
| 🖍️ | **Highlighted message** | Red-flag phrases, risky links and spam words are marked inside your message |
| 📤 | **Share a warning** | One tap to send a clear warning to family, with links made unclickable |
| 👎 | **Feedback** | Tell SpamFinder when it got it wrong; corrections can be used to retrain |
| 🎚️ | **Adjustable strictness** | One slider: *catch more spam* ↔ *fewer false alarms* |
| 📁 | **Check many messages** | Upload a CSV or TXT, see the riskiest first with their scam type, download the results |
| 🕘 | **Recent checks** | Stored only in your own browser |
| 🌌 | **3D scanner** | An animated Three.js core that reacts to the result |
| 🌐 | **Live link check (optional)** | Turn on *Also check links online* to look links up in live phishing lists (OpenPhish, plus Google Safe Browsing and PhishTank when keys are set). Off by default |
| 🧩 | **Browser extension** | Check a message from the toolbar, by right-clicking selected text, or with one click on the email you have open in Gmail or Outlook (Chrome, Edge, Brave) |
| 📬 | **Gmail and Outlook add-ons** | A SpamFinder panel inside Gmail (web and mobile) and Outlook (web, desktop and mobile) |
| 🔒 | **Private** | Messages are checked and forgotten; nothing is stored unless you send feedback |

### For developers

| | Feature | What it does |
|---|---|---|
| 🔌 | **REST API** | `/api/analyze` (full report, `online_check` for live link lists), `/api/batch`, `/api/feedback`, `/api/predict` (model only), `/api/metrics`, `/api/reputation`; docs at `/docs` |
| 💻 | **CLI** | `python predict.py "message"` or `--email file.eml`, with readable or JSON output |
| 🔁 | **Reproducible training** | `python train.py [--feedback feedback/feedback.jsonl]` retrains, compares and evaluates the full system |
| 🧪 | **Tests** | 85 `pytest` tests: normalization, links, look-alikes, languages, email parsing, scam types, API |
| 🐳 | **Docker** | Lean image with pinned dependencies, ready for Render, Railway, Fly.io or any Docker host |
| 📈 | **Streamlit app** | Alternative UI with the full report and a model dashboard |

---

## 🧠 How it works

```
                       ┌──────────────── ML model ────────────────┐
 Text / email / ──► Normalize ──► word + char TF-IDF ──► Random Forest ──► spam probability ─┐
 screenshot (OCR)   (undo tricks)  (links → "urllink",                                       │
       │                            money → "moneyamt")                                      ├─► risk score ─► level + scam type
       │                                                                                     │                 + advice + evidence
       └──► Parse email ──► Link inspector ──► Sender checks ──► Red-flag rules ──► rule score ┘
           (headers, HTML,   (look-alikes,      (spoofing,        (14 rule groups,
            attachments)      IPs, TLDs…)        SPF/DKIM…)        7 languages)
```

1. **Input.** Raw emails are detected and parsed with Python's `email` package: headers, the text and HTML body,
   the real target of every HTML link, attachments and `Authentication-Results`. Screenshots are turned into text in
   the browser.
2. **Normalize** (`text_normalize.py`). Removes hidden characters, folds fancy Unicode letters (NFKC), swaps
   Cyrillic/Greek look-alikes inside Latin words, and joins `F R E E` or fixes `FR33` only when the result is a known
   spam word, so `4pm`, `mp3` and `U S A` stay untouched. Every trick it undoes is reported.
3. **Model** (`train.py`, `spam_utils.py`). Word 1–2-grams (stemmed) and character 3–5-grams, on text where links,
   emails, phone numbers and amounts are replaced with placeholder tokens. The model returns a spam probability.
4. **Checks** (`scam_signals.py`, `analyzer.py`). Each red flag has a weight, combined as
   `rules = 1 − Π(1 − wᵢ)`. Signs of a genuine message (an official link, "never share this code", passed SPF/DKIM)
   give a small credit.
5. **Combine.** `risk = (1 − (1 − p·lang) · (1 − rules)) · (1 − credit)`, where `lang` lowers the model's say for
   languages it has seen less. Then:
   - **Likely a scam** if risk ≥ 0.75
   - **Looks like spam** if risk ≥ the threshold (0.5 by default)
   - **Be careful** if risk ≥ 60% of the threshold
   - **Looks safe** otherwise
6. **Explain.** The strongest red flags (with evidence), every link's report, the sender report, the scam type with
   its advice, and the spam words are returned and highlighted.

---

## 📊 Model performance

The SMS data is split 80/20 (stratified). The modern data is split by template, so the test set has no near-copies
of training messages. Everything below is measured on **1,117 test messages the system had never seen**:
1,034 SMS and 83 modern.

**Full system (model + checks), as deployed**

| Test set | Accuracy | Precision | Recall | F1 | Genuine messages wrongly flagged |
|---|---:|---:|---:|---:|---:|
| All | **99.3%** | **100%** | **95.4%** | **97.6%** | **0 of 944** |
| Classic SMS spam | 99.2% | 100% | 93.9% | 96.9% | 0 of 903 |
| Modern scams | 100% | 100% | 100% | 100% | 0 of 41 |

**Second model: a small multilingual transformer**

Alongside the classic model, SpamFinder runs a fine-tuned **multilingual DistilBERT**. Its vocabulary is cut down to
the words the data uses, and it's stored as an 8-bit ONNX file (64.5 MB) that runs on a plain CPU. The two scores are
blended, with the blend weight chosen on validation data. Models alone, on the same 1,117 test messages:

| Model | Accuracy | Precision | Recall | F1 | Unseen modern scams: recall |
|---|---:|---:|---:|---:|---:|
| Classic model | 98.8% | 99.4% | 93.1% | 96.1% | 97.6% |
| Transformer | 98.6% | 92.4% | **98.8%** | 95.5% | **100%** |
| **Blend (deployed)** | **99.0%** | **99.4%** | **94.2%** | **96.7%** | 97.6% |

The transformer catches more spam on its own but also flags more genuine messages, so the blend leans on the classic
model (90/10) and adds the transformer's extra recall. If the transformer can't load, for example on a server with too
little memory, SpamFinder falls back to the classic model automatically. Retrain with `python train_transformer.py`
(needs `torch` and `transformers`; about 20 minutes on a laptop CPU).

**Model comparison (ML model alone)**

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| 🏆 **Random Forest** *(deployed)* | **98.8%** | **99.4%** | **93.1%** | **96.1%** |
| Extra Trees | 98.4% | 97.6% | 91.9% | 94.6% |
| Logistic Regression | 98.0% | 91.7% | 96.0% | 93.8% |
| Linear SVM | 97.9% | 90.3% | 97.1% | 93.6% |
| Complement Naive Bayes | 96.2% | 83.6% | 94.2% | 88.6% |

**Before vs after on modern scams.** The original word-only model (v1) reached an F1 of only **82%** on modern
scams (recall 77%). The new system catches **all of them** on the held-out modern test set, while still never
flagging a genuine message.

> The modern test set is small (83 messages), so treat 100% as "very good on these patterns", not as a promise.

---

## 🛠️ Tech stack

| Layer | Technologies |
|---|---|
| Machine learning | scikit-learn (word + char TF-IDF, Random Forest, Extra Trees, SVM, Naive Bayes, Logistic Regression), NumPy, pandas |
| NLP | NLTK (tokenizer, stop words, Porter stemmer), Unicode normalization, rule engine with multilingual patterns |
| Email & links | Python `email` + `html.parser`, custom URL / domain analysis (look-alikes, Levenshtein distance) |
| OCR | Tesseract.js (runs in the browser) |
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
├── analyzer.py            # Full analysis: model + links + sender + rules → risk, level, scam type, advice
├── scam_signals.py        # Link inspector, brand look-alikes, language detection, red-flag rules, scam types
├── email_tools.py         # Raw email (.eml) parsing: headers, HTML links, attachments, SPF/DKIM/DMARC
├── text_normalize.py      # Undoes leetspeak, fancy letters, spacing, hidden and look-alike characters
├── feedback.py            # Stores opt-in "this was wrong" feedback (JSON lines)
├── spam_utils.py          # Preprocessing + SpamDetector (classic model, blended with the transformer)
├── transformer_model.py   # Runs the small multilingual transformer (ONNX, CPU only)
├── url_reputation.py      # Optional live link check: OpenPhish, Google Safe Browsing, PhishTank
├── train.py               # Trains and compares 5 models, evaluates the full system
├── train_transformer.py   # Fine-tunes, shrinks and exports the transformer to models/transformer/
├── predict.py             # Command-line checker
├── app.py                 # Streamlit app (alternative UI)
├── data/
│   ├── make_modern_dataset.py  # Generates modern scam / genuine messages from templates
│   └── modern_messages.csv     #   └ its output (480 messages)
├── web/
│   ├── index.html, landing.css, landing.js   # Landing page with live demo
│   ├── app/               # Scanner: index.html, style.css, app.js (OCR, email files, report), scene.js (3D)
│   └── outlook/           # Task pane page for the Outlook add-in
├── models/transformer/    # model.onnx (int8), tokenizer.json, info.json
├── extension/             # Browser extension (Chrome, Edge, Brave), Manifest V3
├── addons/                # Gmail add-on (Apps Script) and Outlook add-in manifest
├── tests/                 # 85 pytest tests + sample emails in tests/fixtures/
├── docs/screenshots/      # Images used in this README
├── spam.csv               # SMS Spam Collection dataset
├── model.pkl, vectorizer.pkl, metrics.json, spam_terms.json   # Created by train.py (pickles are gzip-compressed)
├── Dockerfile, render.yaml                                    # Deployment
└── requirements.txt, requirements-deploy.txt                  # Dependencies (dev / production)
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

It trains all five models on `spam.csv` + `data/modern_messages.csv`,
prints a comparison table, evaluates the full system, and saves the best model with `metrics.json` and
`spam_terms.json`.

- **Add more modern examples:** edit the templates in `data/make_modern_dataset.py`, then run
  `python data/make_modern_dataset.py` before training.
- **Learn from user feedback:** 👎 corrections are saved to `feedback/feedback.jsonl` (or the path in
  `SPAMFINDER_FEEDBACK`). Review them, then run `python train.py --feedback feedback/feedback.jsonl`.

---

## 📖 Usage

### Web app

1. Open the scanner at `/app/`.
2. Paste a message, click an example, use **Screenshot** (or paste or drop an image), or open an **Email file** (.eml).
3. Optionally adjust **How strict should it be?**
4. Click **Check message** to see the risk level, the scam type with advice, the red flags with evidence, every link,
   the sender check and the highlighted message. Use **Share warning** to warn others, or 👎 if it got it wrong.
5. Use **Many messages** to upload a CSV (you pick the text column) or a TXT file (one message per line),
   then download the results as a CSV.

> **Tip:** to get a `.eml` file, use *Download message* / *Show original* in Gmail, or drag an email out of Outlook or
> Apple Mail. You can also paste the whole raw email into the box.

### REST API

**Full analysis**

```bash
curl -X POST https://spamfinder-jeko.onrender.com/api/analyze \
     -H "Content-Type: application/json" \
     -d '{"text": "Your PayPal account is limited. Restore access at https://paypa1-secure.com/login"}'
```

```jsonc
{
  "level": "danger",
  "level_label": "Likely a scam",
  "risk_score": 0.88,
  "spam_probability": 0.57,      // ML model alone
  "rule_score": 0.71,            // links, sender and red-flag rules
  "scam_type": {"id": "phishing", "label": "Account phishing", "about": "..."},
  "language": {"code": "en", "name": "English", "model_weight": 1.0},
  "signals": [{"id": "dangerous_link", "title": "Contains a dangerous link", "weight": 0.55,
               "evidence": ["hxxps://paypa1-secure[.]com/login"], "...": "..."}],
  "links": [{"display": "hxxps://paypa1-secure[.]com/login", "domain": "paypa1-secure.com", "level": "danger",
             "reasons": ["Looks like PayPal's website but isn't (paypa1-secure.com)", "..."]}],
  "advice": {"summary": "...", "steps": ["..."], "report": [{"label": "...", "url": "..."}]},
  "obfuscation": [], "email": null, "spam_words": ["access", "account", "restore", "limited", "paypal"]
}
```

The `text` field also accepts a complete raw email (headers and body, up to 2 MB). The report then includes an
`email` section and sender checks.

**All endpoints**

| Method | Endpoint | Body | Returns |
|---|---|---|---|
| `GET` | `/api/health` | – | `{"status": "ok"}` |
| `POST` | `/api/analyze` | `{"text": str, "threshold": float = 0.5}` | The full report (see above) |
| `POST` | `/api/batch` | `{"texts": [str], "threshold": float = 0.5}` (max 5,000) | `{"count", "spam", "results": [...]}`, each with level, risk, scam type and the top reasons |
| `POST` | `/api/feedback` | `{"text", "predicted_level", "correct_label": "spam" \| "ham", "note"}` | `{"saved": true, "total": n}` |
| `POST` | `/api/predict` | `{"text": str, "threshold": float = 0.5}` | ML model only: `label`, `spam_probability`, `spam_words` |
| `GET` | `/api/metrics` | – | Model comparison, full-system scores and top spam terms |

An empty message, an invalid threshold or a non-email text over 20,000 characters returns `422 Unprocessable Entity`.

**Python example**

```python
import requests

report = requests.post(
    "https://spamfinder-jeko.onrender.com/api/analyze",
    json={"text": "Hi Mum, this is my new number. Can you send me £250 today?"},
).json()
print(report["level_label"], "·", report["scam_type"]["label"])  # Looks like spam · Family-emergency ('Hi Mum') scam
```

### Command line

```bash
python predict.py "USPS: your parcel is on hold, pay the \$1.99 fee at https://usps-redeliver.top"
python predict.py --email suspicious.eml           # check a saved email
python predict.py --file messages.txt --json        # one message per line, full JSON reports
echo "see you at 5" | python predict.py -           # read from stdin
```

```
⛔ Likely a scam    82.8%  Hi Mum, this is my new number. Send me £300 urgently please
   type: Family-emergency ('Hi Mum') scam
   - Claims to be family or a friend on a new number
   - Asks you to pay a fee or send money
✅ Looks safe        1.3%  see you at 5
```

### Streamlit app

```bash
streamlit run app.py
```

Then open http://localhost:8501. It offers single checks, batch upload, a model dashboard and session history.

---

## 🧩 Browser extension and mail add-ons

All three use the live SpamFinder API, and read a message only when you press **Check**.

| | Where it works | Install |
|---|---|---|
| **Browser extension** ([`extension/`](extension/README.md)) | Chrome, Edge, Brave: toolbar popup, right-click on selected text, and a *Check this email* button in Gmail and Outlook on the web | `chrome://extensions` → Developer mode → **Load unpacked** → pick `extension/` |
| **Gmail add-on** ([`addons/gmail/`](addons/README.md#gmail-add-on-google-apps-script)) | Gmail on the web, Android and iOS | Paste into a new Apps Script project → **Deploy → Test deployments → Install** |
| **Outlook add-in** ([`addons/outlook/`](addons/README.md#outlook-add-in)) | Outlook on the web, new and classic Outlook, Outlook mobile | [aka.ms/olksideload](https://aka.ms/olksideload) → **Add from file** → `addons/outlook/manifest.xml` |

The extension asks for as little as possible (`contextMenus`, `storage`, the SpamFinder API, and Gmail/Outlook pages for the button). The Gmail add-on can read only the email you have open, and the Outlook add-in asks only for `ReadItem`. Publishing to the Chrome Web Store, Google Workspace Marketplace or Microsoft AppSource is done from your own developer accounts; the READMEs list what each store asks for.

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

**Optional settings (environment variables):**

| Variable | Default | What it does |
|---|---|---|
| `GOOGLE_SAFE_BROWSING_KEY` | not set | Adds Google Safe Browsing to the live link check ([get a key](https://developers.google.com/safe-browsing/v4/get-started)) |
| `PHISHTANK_APP_KEY` | not set | Adds PhishTank to the live link check |
| `SPAMFINDER_OPENPHISH` | `1` | `0` turns off the keyless OpenPhish feed (downloaded every 6 hours and matched on the server) |
| `SPAMFINDER_TRANSFORMER` | `1` | `0` turns off the transformer and uses only the classic model |
| `SPAMFINDER_TRANSFORMER_THREADS` | `2` (`1` in Docker) | CPU threads for the transformer |

The live link check runs only for messages where the person turned it on. Only the links are looked up, never the
message. With no keys set, nothing leaves the server: links are matched against OpenPhish's list there.

---

## 🧪 Testing

```bash
pytest
```

The 85 tests cover:

- de-obfuscation, including making sure normal text such as `4pm` and `mp3` is left alone
- URL analysis and brand look-alikes
- language detection and multilingual rules
- `.eml` parsing, including SPF/DKIM/DMARC, attachments and disguised HTML links
- end-to-end scam detection and scam types, and that genuine messages (OTPs, bank alerts, official links) stay safe
- every API endpoint, including feedback and validation errors
- the live link check (with fake providers, so no network is needed), the transformer blend and its fallback
- the extension and add-on manifests: minimal permissions, no remote code, and that the server serves the Outlook pane

---

## ⚠️ Limitations

**What the earlier version got wrong, and how this one fixes it:**

| Earlier limitation | Now |
|---|---|
| Trained only on 2012-era SMS English | Adds 480 modern scam and genuine messages (emails, parcel/KYC/crypto/job scams, 6 more languages); model chosen on both old and modern F1 |
| Words only: no links, senders or attachments | Link inspector, `.eml` sender and authentication checks, and risky-attachment detection |
| Easily fooled by `FR33` or fancy letters | Normalization undoes the trick and flags it |
| English only | 7 languages, with honest reliability notes |
| A bare label | Risk level, scam type, evidence, advice and where to report it |
| Learned once | Opt-in feedback loop for retraining |

**What remains true:**

- **A second opinion, not a guarantee.** New scam scripts appear every week. If a message asks for money,
  passwords or one-time codes, be careful whatever the verdict says.
- **The modern test set is small** (83 messages, generated from templates). Real-world accuracy on new scam styles
  will be lower than the 100% measured there.
- **Other languages** (e.g. Tamil, Arabic, Chinese) are only covered by link and number checks, and the result says so.
- **Links are not visited.** SpamFinder judges a link by its address and, if you turn it on, by live phishing
  lists. It never opens the link, so a brand-new scam on an innocent-looking domain that no list knows yet can pass.
- **Gmail and Outlook change their pages.** If the extension's button can't find the open email, select the text and
  right-click instead, or use the Gmail / Outlook add-on.
- **Screenshots** are read in English. A blurry image can hide words.
- **Sender checks need the full email.** A pasted email body without headers can't be checked for spoofing.

---

## 🛣️ Roadmap

- [x] Link and sender analysis alongside the text
- [x] Multilingual support (7 languages)
- [x] User feedback to improve the model over time
- [x] Screenshot (OCR) and email-file input
- [x] Optional live URL reputation (OpenPhish, Google Safe Browsing, PhishTank) behind a privacy toggle
- [x] Transformer model (multilingual DistilBERT, 8-bit ONNX) blended with the classic model
- [x] Browser extension and Gmail / Outlook add-ons
- [ ] More languages (Tamil, Bengali, Arabic) and OCR in those scripts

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
