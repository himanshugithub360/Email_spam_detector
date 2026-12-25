"""Streamlit web app for the Email / SMS spam detector.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import html
import re

import pandas as pd
import streamlit as st

from analyzer import Analyzer
from spam_utils import DEFAULT_THRESHOLD, SpamDetector, load_metrics

st.set_page_config(page_title="Spam Email Finder", page_icon="📧", layout="wide")

EXAMPLES = {
    "🎁 Prize scam": "Congratulations! You've been selected to win a FREE iPhone 15. "
                    "Click the link and claim your prize now before it expires!",
    "🏦 Account alert": "URGENT: Your bank account has been suspended. Call 0800 123 456 "
                       "immediately to verify your details.",
    "👋 Friendly": "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place.",
    "💼 Work": "Hi team, please find attached the slides for Monday's review meeting. Comments welcome.",
}


@st.cache_resource(show_spinner="Loading model…")
def get_detector() -> SpamDetector:
    return SpamDetector()


@st.cache_resource
def get_analyzer() -> Analyzer:
    return Analyzer(get_detector())


def highlight(text: str, words: list[str]) -> str:
    """Return HTML with the given words highlighted."""
    escaped = html.escape(text)
    if not words:
        return escaped
    pattern = re.compile(r"\b(" + "|".join(re.escape(html.escape(w)) for w in words) + r")\b", re.IGNORECASE)
    return pattern.sub(
        r'<mark style="background:#ffb3b3;border-radius:3px;padding:0 2px">\1</mark>', escaped
    )


try:
    detector = get_detector()
except FileNotFoundError:
    st.error("Model files not found. Train the model first with `python train.py`.")
    st.stop()
except Exception as exc:  # e.g. pickle created with an incompatible scikit-learn version
    st.error(f"Could not load the model ({exc}). Retrain it with `python train.py`.")
    st.stop()

metrics = load_metrics()

if "history" not in st.session_state:
    st.session_state.history = []
if "message" not in st.session_state:
    st.session_state.message = ""

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    threshold = st.slider(
        "Spam threshold",
        min_value=0.05, max_value=0.95, value=DEFAULT_THRESHOLD, step=0.05,
        help="A message is flagged as spam when its spam probability is at least this value. "
             "Lower = stricter filter, higher = fewer false alarms.",
    )
    if metrics:
        st.divider()
        st.subheader("🤖 Model")
        st.write(f"**{metrics['best_model']}**")
        best = metrics["best"]
        c1, c2 = st.columns(2)
        c1.metric("Accuracy", f"{best['accuracy']:.1%}")
        c2.metric("Precision", f"{best['precision']:.1%}")
        c1.metric("Recall", f"{best['recall']:.1%}")
        c2.metric("F1", f"{best['f1']:.1%}")

st.title("📧 Spam Email Finder")
st.caption("Check whether an email or SMS is spam, with a confidence score and the words that gave it away.")

tab_single, tab_batch, tab_model, tab_history = st.tabs(
    ["🔍 Check a message", "📁 Batch check", "📈 Model performance", "🕘 History"]
)

# ---------------------------------------------------------------- single message
with tab_single:
    st.write("Try an example:")
    cols = st.columns(len(EXAMPLES))
    for col, (name, text) in zip(cols, EXAMPLES.items()):
        if col.button(name, width="stretch"):
            st.session_state.message = text

    message = st.text_area("Enter the message", key="message", height=160,
                           placeholder="Paste an email or SMS here…")

    if st.button("Predict", type="primary"):
        if not message.strip():
            st.warning("Please enter a message first.")
        else:
            report = get_analyzer().analyze(message, threshold=threshold)
            st.session_state.history.insert(0, {"label": report["level_label"],
                                                "spam_probability": report["risk_score"], "text": report["text"]})

            headline = f"## {report['level_label']}\nRisk: **{report['risk_score']:.1%}**"
            if report["scam_type"]:
                headline += f" · {report['scam_type']['label']}"
            if report["level"] in ("danger", "spam"):
                st.error(headline)
            elif report["level"] == "caution":
                st.warning(headline)
            else:
                st.success(headline)
            st.progress(min(max(report["risk_score"], 0.0), 1.0))
            st.info(report["advice"]["summary"] + "".join(f"\n- {step}" for step in report["advice"]["steps"]))

            flags = [s for s in report["signals"] if s["weight"] > 0]
            if flags:
                st.markdown("**Why we think so**")
                for sig in flags:
                    st.markdown(f"- **{sig['title']}** – {sig['detail']}"
                                + (f"  \n  `{'`, `'.join(sig['evidence'][:3])}`" if sig["evidence"] else ""))
            bad_links = [lk for lk in report["links"] if lk["level"] != "safe"]
            if bad_links:
                st.markdown("**Risky links**")
                for lk in bad_links:
                    st.markdown(f"- `{lk['display']}`: " + "; ".join(lk["reasons"]))

            if report["spam_words"]:
                st.markdown("**Spam-indicator words found:** " + ", ".join(f"`{w}`" for w in report["spam_words"]))
                st.markdown(
                    f'<div style="padding:0.8rem;border:1px solid #ddd;border-radius:6px;line-height:1.6">'
                    f"{highlight(report['text'], report['spam_words'])}</div>",
                    unsafe_allow_html=True,
                )

# ---------------------------------------------------------------- batch
with tab_batch:
    st.write("Upload a **CSV** (pick the text column) or a **TXT** file (one message per line).")
    uploaded = st.file_uploader("Upload file", type=["csv", "txt"])
    if uploaded is not None:
        if uploaded.name.lower().endswith(".csv"):
            try:
                df = pd.read_csv(uploaded)
            except UnicodeDecodeError:
                uploaded.seek(0)
                df = pd.read_csv(uploaded, encoding="latin-1")
            text_cols = [c for c in df.columns if df[c].dtype == object] or list(df.columns)
            column = st.selectbox("Text column", text_cols)
            texts = df[column].fillna("").astype(str).tolist()
        else:
            raw = uploaded.read().decode("utf-8", errors="replace")
            texts = [line.strip() for line in raw.splitlines() if line.strip()]
            df = pd.DataFrame({"message": texts})

        st.write(f"{len(texts)} messages loaded.")
        if st.button("Classify all", type="primary") and texts:
            with st.spinner("Classifying…"):
                results = detector.predict_many(texts, threshold=threshold)
            out = df.copy()
            out["prediction"] = [r.label for r in results]
            out["spam_probability"] = [round(r.spam_probability, 4) for r in results]
            out["spam_words"] = [", ".join(r.spam_words) for r in results]

            n_spam = int(sum(r.is_spam for r in results))
            c1, c2, c3 = st.columns(3)
            c1.metric("Messages", len(results))
            c2.metric("Spam", n_spam)
            c3.metric("Spam rate", f"{n_spam / len(results):.1%}")
            st.dataframe(out, width="stretch")
            st.download_button(
                "⬇️ Download results (CSV)",
                out.to_csv(index=False).encode("utf-8"),
                file_name="spam_predictions.csv",
                mime="text/csv",
            )

# ---------------------------------------------------------------- model performance
with tab_model:
    if not metrics:
        st.info("No metrics yet — run `python train.py` to train and evaluate the models.")
    else:
        st.write(
            f"Trained on **{metrics['n_messages']:,}** unique messages "
            f"({metrics['n_spam']:,} spam) · test split {metrics['test_size']:.0%} · "
            f"features: {metrics.get('features', metrics.get('max_features', 'TF-IDF'))} · "
            f"trained {metrics['trained_at']}"
        )
        if "system" in metrics:
            sysm = metrics["system"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Full system accuracy", f"{sysm['accuracy']:.1%}")
            c2.metric("Precision", f"{sysm['precision']:.1%}")
            c3.metric("Recall", f"{sysm['recall']:.1%}")
            c4.metric("F1", f"{sysm['f1']:.1%}")
            st.caption("Full system = ML model + link, sender and red-flag checks. The table below is the ML model alone.")
        table = (
            pd.DataFrame(metrics["models"]).T[["accuracy", "precision", "recall", "f1"]]
            .astype(float).sort_values("f1", ascending=False)
        )
        st.subheader("Model comparison")
        st.dataframe(table.style.format("{:.2%}").highlight_max(axis=0, props="background-color:#c8f7c5;color:#111;font-weight:600"),
                     width="stretch")
        st.bar_chart(table, stack=False)

        st.subheader(f"Confusion matrix — {metrics['best_model']}")
        cm = metrics["models"][metrics["best_model"]]["confusion_matrix"]
        st.table(pd.DataFrame(cm, index=["Actual: Not Spam", "Actual: Spam"],
                              columns=["Predicted: Not Spam", "Predicted: Spam"]))

        if detector.spam_terms:
            st.subheader("Top spam-indicator words (stemmed)")
            top = pd.Series(detector.spam_terms).head(25)
            st.bar_chart(top)

# ---------------------------------------------------------------- history
with tab_history:
    history = st.session_state.history
    if not history:
        st.info("Predictions you make in this session will show up here.")
    else:
        hist_df = pd.DataFrame(history)[["label", "spam_probability", "text"]]
        st.dataframe(hist_df, width="stretch")
        c1, c2 = st.columns(2)
        c1.download_button("⬇️ Download history", hist_df.to_csv(index=False).encode("utf-8"),
                           file_name="spam_history.csv", mime="text/csv")
        if c2.button("🗑️ Clear history"):
            st.session_state.history = []
            st.rerun()
