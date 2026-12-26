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
![Tests](https://img.shields.io/badge/tests-256%20passing-brightgreen)
![Accuracy](https://img.shields.io/badge/accuracy-97.5%25-success)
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
   (5,169 unique messages) plus **3,369 modern messages** from 806 templates in `data/make_modern_dataset.py`:
   parcel-fee, KYC, digital-arrest, FASTag, UPI, crypto, task-job, tech-support, CEO-fraud and "Hi Mum" scams, phishing emails, messages in Hindi, Hinglish,
   Spanish, French, German and Portuguese, and genuine messages that look alarming, such as OTPs, fraud alerts, refunds and fines.
   Also **3,000 scam texts reported by real users** and 3,479 real genuine texts (see [Real-world data](#real-world-data)).
2. **Normalizing:** undoes the tricks scammers use to slip past filters (`FR33`, `𝐅𝐑𝐄𝐄`, `F R E E`, hidden characters,
   Cyrillic look-alike letters).
3. **Modelling:** a classic n-gram model (chosen on validation from seven), a fine-tuned multilingual DistilBERT and an
   Extra Trees model, combined with the rule checks by a small learned combiner.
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
| 🧪 | **Tests** | 256 `pytest` tests: normalization, links, look-alikes, languages, email parsing, scam types, API |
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

The SMS data is split 80/20 (stratified). The modern data is split **by template**: every variant of a template is on
the same side, so the test set is made of scam and genuine *styles* the models never saw. The model, the blend weight
and the transformer's best epoch are all chosen on a separate validation set taken from the training side, never on
the test set. Everything below is measured on **1,501 test messages the system had never seen**: 1,034 SMS and 467
modern (280 scams, 187 genuine).

### On real-world messages

The most honest number here. None of these messages, nor reports that look like them, were used in training.

| Real messages | Tested | Before real-world training | Now |
|---|---:|---:|---:|
| **Scam texts reported by real users (random sample): caught** | 2,400 | 71.0% | **87.1%** |
| **Real genuine texts: wrongly flagged** | 1,709 | 9 | **6** |

| Scams caught, by type | Before | Now | | By language | Before | Now |
|---|---:|---:|---|---|---:|---:|
| Fake bank messages | 76.4% | 93.5% | | English | 73.0% | 84.6% |
| Fake government | 70.2% | 90.4% | | Spanish | 78.4% | 96.0% |
| Telecom / SIM | 69.5% | 87.2% | | Italian | 42.6% | 87.1% |
| Fake delivery | 61.6% | 84.4% | | French | 68.7% | 86.7% |
| "Hi Mum / Dad" | 61.2% | 84.2% | | Dutch | 51.1% | 92.5% |
| "Wrong number" openers | 8.7% | 25.3% | | German / Portuguese / Hindi | 56.1 / 74.7 / 47.3% | 88.2 / 86.0 / 78.0% |

The latest update targeted Hindi and "Hi Mum / Dad" scams: 70.7% → 78.0% and 73.0% → 84.2%. The total moved from 88.1%
to 87.1% with it. The locked reports have now been measured several times during development, so these figures may be
slightly optimistic, and the smaller groups (about 150 messages each) can move by several points by chance.

The reports are not checked by hand, and some are ordinary messages, so 100% is not possible. The researchers hid the
real links, so a neutral one was put in their place. The genuine texts are personal messages and everyday sentences;
genuine bank and delivery notices are measured by the written test set below.

### On the project's own test set

**Full system, as deployed** (three models + link, sender and red-flag checks, combined by a learned combiner)

| Test set | Accuracy | Precision | Recall | F1 | Genuine messages wrongly flagged | Spam missed |
|---|---:|---:|---:|---:|---:|---:|
| All | **97.5%** | **94.3%** | **96.6%** | **95.4%** | **24 of 1,090** | 14 of 411 |
| Classic SMS spam | 99.3% | 98.4% | 96.2% | 97.3% | 2 of 903 | 5 of 131 |
| Modern scams (unseen templates) | 93.4% | 92.5% | 96.8% | 94.6% | 22 of 187 | 9 of 280 |

The modern test set is deliberately hard. It includes scams with no link at all (digital arrest, pig-butchering,
"Hi Mum"), and genuine messages that look alarming: real fraud alerts, refunds, fines, EMI reminders and
receipts. Those genuine look-alikes cause most of the false alarms.

**How the verdict is made.** Three models score each message:

- the **classic model**: logistic regression on word and character n-grams
- a **multilingual transformer**: fine-tuned DistilBERT, with its vocabulary cut down to the words the data uses,
  stored as an 8-bit ONNX file (72.8 MB) that runs on a plain CPU
- an **Extra Trees** model, which is very precise and catches different mistakes

A small **learned combiner** (`combiner.py`) weighs the three scores against the link, sender and red-flag checks and
the language reliability. It is a logistic regression trained on the validation set. Its decision point is also
chosen there, on cross-validated scores, and may flag at most 8% of the genuine notices. If a model can't load, the combiner switches to a variant without it, and without any of them the app
uses the original hand-made formula.

**Models alone** (no checks, same 1,501 test messages):

| Model | Accuracy | Precision | Recall | F1 | Unseen modern scams: recall |
|---|---:|---:|---:|---:|---:|
| Classic model | 95.9% | 90.1% | 95.4% | 92.7% | 96.1% |
| Transformer | **96.8%** | **90.2%** | **99.0%** | **94.4%** | **100.0%** |

**What improved, step by step** (full system, same test set):

| Version | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Classic model + hand-made formula | 96.0% | 95.1% | 90.0% | 92.5% |
| + transformer | 96.3% | 94.7% | 91.7% | 93.2% |
| + Extra Trees, learned combiner, 451 more training-only messages | 96.7% | 95.0% | 92.7% | 93.8% |
| + 584 more training-only messages for the scam styles it missed | 98.0% | 95.5% | 97.3% | 96.4% |
| + real scam reports and real genuine texts | 97.7% | 94.5% | 97.1% | 95.8% |
| + Hindi and "Hi Mum / Dad" rules and 372 more training-only messages | 97.5% | 94.3% | 96.6% | 95.4% |

The last two steps score slightly lower here. They were made for real scams: the first raised the share caught from 71%
to 88%, the second made Hindi and "Hi Mum / Dad" scams much easier to catch.

**Classic model comparison** (test set; the model is chosen by its validation score)

| Model | Accuracy | Precision | Recall | F1 | Modern F1 |
|---|---:|---:|---:|---:|---:|
| 🏆 **Logistic Regression, balanced** *(chosen on validation)* | 95.9% | 90.1% | 95.4% | 92.7% | 91.0% |
| Logistic Regression, unweighted | 95.7% | 90.4% | 94.4% | 92.4% | 90.8% |
| Linear SVM, balanced | 96.0% | 90.3% | 95.6% | 92.9% | 91.2% |
| Linear SVM, unweighted | 96.0% | 90.3% | 95.6% | 92.9% | 91.3% |
| Extra Trees *(used inside the combiner)* | 94.9% | 87.8% | 94.4% | 91.0% | 88.7% |
| Random Forest | 94.4% | 86.3% | 94.6% | 90.3% | 87.8% |
| Complement Naive Bayes | 93.5% | 84.7% | 92.9% | 88.6% | 87.7% |

**How far to trust these numbers.** The modern messages, training and test, are written for this project rather than
collected from real inboxes, so they score higher than real-world scams do (see above). Training-only templates that copied or
retold a test message were removed: `data/check_overlap.py` catches similar wording, and same-story paraphrases were
removed by hand after reading both sides.

**Why the numbers went down in December 2026.** The first modern test set had only 83 messages and the system scored
100% on it. That said more about the test than the system. The modern data now has 1,744 messages from 386
templates that can go to the test set, plus 1,625 **training-only** messages from 420 more templates. Those
training-only templates are kept out of the test set, so the test set (467 modern messages from 104 unseen
templates) is the same one used for every row above.

### Real-world data

These files are **not in this repository**. To retrain with them, download them into `artifacts/real_world/`:

| File | Source | Used for |
|---|---|---|
| `final_dataset_output.csv` | [Smishing-Dataset-IMC25](https://github.com/reportsmishing/Smishing-Dataset-IMC25), CC BY 4.0. Agarwal, Papasavva, Suarez-Tangil and Vasek, *Fishing for Smishing*, ACM IMC 2025 | Scam texts reported by real users |
| `nus/en.zip` | [NUS SMS Corpus](https://github.com/kite1988/nus-sms-corpus). Chen and Kan, 2013 | Real personal English texts |
| `tatoeba/<lang>.tsv.bz2` | [Tatoeba](https://tatoeba.org) sentence exports, CC BY 2.0 FR | Everyday sentences in 7 languages |

`data/real_reports.py` keeps one message per scam campaign, leaves out reports that look genuine, drops everything that
resembles a locked test message (listed by hash in `data/real_test_hashes.txt`) and splits genuine texts by sender.
Without these files the training scripts still run, on the other data only.

**Retrain everything** (about an hour on a laptop CPU; the transformer needs `torch` and `transformers`):

```bash
python data/make_modern_dataset.py   # regenerate the modern messages
python data/real_reports.py         # optional: prepare the downloaded real-world data
python train.py                      # classic model
python train_transformer.py          # transformer
python train_combiner.py             # Extra Trees + learned combiner (fit on validation)
python evaluate_system.py            # measure the deployed system, update metrics.json
python evaluate_real.py              # measure it on real-world messages
```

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
├── sender_trust.py        # Recognises genuine company notices (sender + every link are the company's own)
├── known_companies.py     # Well-known companies and the domains only they control
├── url_reputation.py      # Optional live link check: OpenPhish, Google Safe Browsing, PhishTank
├── train.py               # Trains and compares 7 classic models (chosen on validation)
├── combiner.py            # Learned combiner: model scores + checks → risk
├── train_combiner.py      # Fits the combiner on validation data, trains the Extra Trees model
├── evaluate_system.py     # Measures the deployed system (both models + checks), writes metrics.json
├── evaluate_real.py       # Measures it on real scam reports and real genuine texts
├── train_transformer.py   # Fine-tunes, shrinks and exports the transformer to models/transformer/
├── predict.py             # Command-line checker
├── app.py                 # Streamlit app (alternative UI)
├── data/
│   ├── make_modern_dataset.py  # Generates modern scam / genuine messages from templates
│   ├── modern_templates_extra.py # More templates: new scam types, alarming-but-genuine messages
│   ├── modern_templates_train.py, _train2, _train3, _train4 # Training-only templates (never in the test set)
│   ├── real_reports.py         # Prepares the real-world data (downloaded separately)
│   ├── real_test_hashes.txt    # Locks the real-world test messages
│   ├── check_overlap.py        # Fails if a training-only template is a near copy of a test message
│   └── modern_messages.csv     #   └ its output (3,369 messages)
├── web/
│   ├── index.html, landing.css, landing.js   # Landing page with live demo
│   ├── app/               # Scanner: index.html, style.css, app.js (OCR, email files, report), scene.js (3D)
│   └── outlook/           # Task pane page for the Outlook add-in
├── models/                # transformer/ (model.onnx int8, tokenizer, info), extra_trees.pkl, combiner.json
├── extension/             # Browser extension (Chrome, Edge, Brave), Manifest V3
├── addons/                # Gmail add-on (Apps Script) and Outlook add-in manifest
├── tests/                 # 256 pytest tests + sample emails in tests/fixtures/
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
| `SPAMFINDER_EXTRA_MODEL` | `1` | `0` skips the Extra Trees model (saves about 50 MB of memory); the combiner then uses a variant without it |

The live link check runs only for messages where the person turned it on. Only the links are looked up, never the
message. With no keys set, nothing leaves the server: links are matched against OpenPhish's list there.

---

## 🧪 Testing

```bash
pytest
```

The 256 tests cover:

- de-obfuscation, including making sure normal text such as `4pm` and `mp3` is left alone
- URL analysis and brand look-alikes
- language detection and multilingual rules, including "Hi Mum" scams in 9 languages and Hindi scam phrases
- `.eml` parsing, including SPF/DKIM/DMARC, attachments and disguised HTML links
- end-to-end scam detection and scam types, and that genuine messages (OTPs, bank alerts, official links) stay safe
- every API endpoint, including feedback and validation errors
- the live link check (with fake providers, so no network is needed), the transformer blend and its fallback
- the learned combiner and its fallbacks, and that training-only templates never reach the test set
- the extension and add-on manifests: minimal permissions, no remote code, and that the server serves the Outlook pane

---

## ⚠️ Limitations

**What the earlier version got wrong, and how this one fixes it:**

| Earlier limitation | Now |
|---|---|
| Trained only on 2012-era SMS English | Adds 3,000 real scam reports and 3,369 modern scam and genuine messages (emails, parcel/KYC/crypto/job scams, 6 more languages); model chosen on both old and modern F1 |
| Words only: no links, senders or attachments | Link inspector, `.eml` sender and authentication checks, and risky-attachment detection |
| Easily fooled by `FR33` or fancy letters | Normalization undoes the trick and flags it |
| English only | 7 languages, with honest reliability notes |
| A bare label | Risk level, scam type, evidence, advice and where to report it |
| Learned once | Opt-in feedback loop for retraining |

**What remains true:**

- **A second opinion, not a guarantee.** New scam scripts appear every week. If a message asks for money,
  passwords or one-time codes, be careful whatever the verdict says.
- **About 1 in 8 real scam reports gets past it**, measured on 2,400 reports. "Wrong number" openers are mostly missed,
  because the first message looks just like a genuine one.
- **Other languages** (e.g. Tamil, Arabic, Chinese) are only covered by link and number checks, and the result says so.
- **Links are not visited.** SpamFinder judges a link by its address and, if you turn it on, by live phishing
  lists. It never opens the link, so a brand-new scam on an innocent-looking domain that no list knows yet can pass.
- **Gmail and Outlook change their pages.** If the extension's button can't find the open email, select the text and
  right-click instead, or use the Gmail / Outlook add-on.
- **Screenshots** are read in English. A blurry image can hide words.
- **Genuine billing and security notices** sound like scams. They are shown as safe only when the sender's address and
  every link belong to the same known company (`known_companies.py`). Other genuine notices can still be flagged.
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
