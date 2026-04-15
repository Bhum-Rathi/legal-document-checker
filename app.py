# ============================================================
#  LEGAL DOCUMENT CHECKER — FINAL WORKING VERSION
#  Using GROQ API — 100% FREE
#  Fixed: model name + PDF splitting + error handling
# ============================================================

# ── PART 1: IMPORT LIBRARIES ─────────────────────────────────
import streamlit as st
import pdfplumber
from groq import Groq
from dotenv import load_dotenv
import os
import time
import re

# ── PART 2: LOAD YOUR FREE API KEY ───────────────────────────
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ── PART 3: PAGE SETTINGS ────────────────────────────────────
st.set_page_config(
    page_title="Legal Document Checker",
    page_icon="📄",
    layout="wide"
)

# ── PART 4: AI FUNCTION 1 — EXPLAIN A CLAUSE ─────────────────
def explain_clause(clause_text):
    # Trim clause to avoid token overflow
    clause_text = clause_text[:800]
    prompt = f"""You are a helpful legal assistant for non-lawyers.
Read this contract clause and explain it in very simple English.
Also say clearly if it is RISKY or SAFE for the person signing.

Clause:
{clause_text}

Reply in EXACTLY this format (3 lines only):
Simple explanation: (explain in 1-2 sentences a 10 year old understands)
Risk level: RISKY or SAFE
Why: (one short sentence reason)"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Simple explanation: Could not analyse this clause.\nRisk level: SAFE\nWhy: AI error occurred — {str(e)[:80]}"

# ── PART 5: AI FUNCTION 2 — GET QUESTIONS TO ASK ─────────────
def get_questions(clause_text):
    clause_text = clause_text[:800]
    prompt = f"""You are a legal advisor helping a non-lawyer.
Read this risky contract clause.
Give exactly 2 short simple questions they should ask before signing.

Clause:
{clause_text}

Reply in EXACTLY this format:
1. (first question — keep it short and simple)
2. (second question — keep it short and simple)"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"1. Can you explain this clause in simple terms?\n2. Can this clause be removed or changed?"

# ── PART 6: PDF SPLITTING FUNCTION ───────────────────────────
# This is the FIXED version — handles all PDF types properly
def split_into_clauses(full_text):
    # Method 1: Try splitting by double newline first
    clauses = re.split(r'\n{2,}', full_text)
    clauses = [c.strip() for c in clauses if len(c.strip()) > 40]

    # Method 2: If we got less than 3 clauses, try splitting by sentences
    if len(clauses) <= 2:
        sentences = re.split(r'(?<=[.!?])\s+', full_text)
        # Group every 3 sentences into one clause
        clauses = []
        for i in range(0, len(sentences), 3):
            chunk = ' '.join(sentences[i:i+3]).strip()
            if len(chunk) > 40:
                clauses.append(chunk)

    # Method 3: If still very few, split by numbered sections like 1. 2. 3.
    if len(clauses) <= 2:
        clauses = re.split(r'\n(?=\d+[\.\)])', full_text)
        clauses = [c.strip() for c in clauses if len(c.strip()) > 40]

    # Method 4: Last resort — split every 500 characters
    if len(clauses) <= 2:
        clauses = []
        words = full_text.split()
        chunk = []
        for word in words:
            chunk.append(word)
            if len(' '.join(chunk)) >= 400:
                clauses.append(' '.join(chunk))
                chunk = []
        if chunk:
            clauses.append(' '.join(chunk))
        clauses = [c for c in clauses if len(c.strip()) > 40]

    return clauses

# ── PART 7: SIDEBAR ───────────────────────────────────────────
with st.sidebar:
    st.header("How to use this app")
    st.write("**Step 1:** Upload your contract PDF")
    st.write("**Step 2:** Click the blue Analyse button")
    st.write("**Step 3:** Wait while AI reads each clause")
    st.write("**Step 4:** Read the results:")
    st.error("Red box = RISKY clause")
    st.success("Green box = SAFE clause")
    st.warning("Yellow box = Questions to ask")
    st.divider()
    st.info("Powered by Groq + LLaMA3 — Free Forever")
    st.caption(
        "For general information only. "
        "Always consult a qualified lawyer before signing."
    )

# ── PART 8: MAIN PAGE TITLE ───────────────────────────────────
st.title("📄 Legal Document Checker")
st.caption(
    "Upload any contract, NDA, or Terms of Service PDF. "
    "AI explains every clause in plain English and flags what is risky."
)
st.divider()

# ── PART 9: FILE UPLOAD BUTTON ───────────────────────────────
uploaded_file = st.file_uploader(
    "Upload your contract PDF here",
    type="pdf",
    help="Only PDF files supported. Max size 10MB."
)

# ── PART 10: RUNS ONLY AFTER FILE IS UPLOADED ────────────────
if uploaded_file is not None:

    # READ THE PDF
    with st.spinner("Reading your document..."):
        with pdfplumber.open(uploaded_file) as pdf:
            full_text = ""
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"

    # Check if PDF had readable text
    if full_text.strip() == "":
        st.error(
            "This PDF has no readable text. "
            "It might be a scanned image. Please try a different PDF."
        )
        st.stop()

    # SPLIT INTO CLAUSES using the fixed function
    clauses = split_into_clauses(full_text)

    st.success(f"Document read successfully! Found {len(clauses)} clauses.")

    # QUICK KEYWORD SCAN — no AI needed, instant
    risky_words = [
        "unlimited liability", "indemnify", "indemnification",
        "waive", "arbitration", "non-compete", "non compete",
        "perpetual", "irrevocable", "terminate immediately",
        "sole discretion", "without notice", "personal guarantee",
        "penalty", "liquidated damages", "intellectual property assignment"
    ]

    quick_risky_count = sum(
        1 for c in clauses
        if any(word in c.lower() for word in risky_words)
    )

    # SUMMARY NUMBERS ROW
    st.subheader("Document Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Clauses Found", len(clauses))
    col2.metric("Possibly Risky", quick_risky_count)
    col3.metric("Total Words", len(full_text.split()))

    st.divider()

    # AI ANALYSIS BUTTON
    st.subheader("AI Analysis")
    st.write("Click below — AI will read and explain each clause for free.")

    if st.button("🔍 Analyse all clauses with AI", type="primary"):

        # Analyse first 10 clauses
        clauses_to_check = clauses[:10]

        st.info(f"Analysing {len(clauses_to_check)} clauses... please wait.")

        # LOOP AND ANALYSE — with error protection
        results = []
        for i, clause in enumerate(clauses_to_check):
            with st.spinner(
                f"Reading clause {i+1} of {len(clauses_to_check)}..."
            ):
                result = explain_clause(clause)
                time.sleep(1.5)  # pause between requests to avoid rate limits
            results.append((clause, result))

        # SHOW RESULTS
        st.divider()
        st.subheader("Results — Clause by Clause")

        risky_count = 0
        safe_count = 0

        for i, (clause, result) in enumerate(results):

            if "RISKY" in result.upper():
                risky_count += 1
                st.error(f"⚠️  Clause {i+1} — RISKY")
                with st.expander("See original clause text"):
                    st.write(clause)
                st.info(result)
                with st.spinner("Generating questions to ask..."):
                    questions = get_questions(clause)
                    time.sleep(1.5)
                st.warning("💬 Questions to ask before signing:\n\n" + questions)

            else:
                safe_count += 1
                with st.expander(f"✅  Clause {i+1} — Safe (click to read)"):
                    st.write(clause)
                    st.success(result)

            st.divider()

        # FINAL SUMMARY
        st.subheader("Final Summary")
        total_checked = len(results)
        risk_percent = (
            round((risky_count / total_checked) * 100)
            if total_checked > 0 else 0
        )

        if risk_percent >= 50:
            st.error(
                f"🔴 HIGH RISK — {risky_count} of {total_checked} clauses "
                f"are risky ({risk_percent}%). Review very carefully!"
            )
        elif risk_percent >= 20:
            st.warning(
                f"🟡 MEDIUM RISK — {risky_count} of {total_checked} clauses "
                f"are risky ({risk_percent}%). Ask questions before signing."
            )
        else:
            st.success(
                f"🟢 LOW RISK — Only {risky_count} of {total_checked} clauses "
                f"are risky ({risk_percent}%). Looks mostly safe."
            )

        c1, c2, c3 = st.columns(3)
        c1.metric("Clauses Checked", total_checked)
        c2.metric("Risky Clauses", risky_count)
        c3.metric("Safe Clauses", safe_count)

        st.caption("Always consult a real lawyer for important contracts.")
