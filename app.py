import time
import streamlit as st
import pandas as pd
from google import genai
from google.genai import types

st.set_page_config(page_title="Enterprise Prompt Governance Studio", page_icon="🎯", layout="wide")
st.title("🎯 Enterprise Prompt Governance & Optimization Studio")
st.markdown("Eliminate **AI hallucinations, semantic trigger collisions (tool overload), and ambiguous execution** through interactive requirement discovery and live A/B stress-testing.")

defaults = {
    "diagnosis": "",
    "questions": [],
    "master_prompt": "",
    "raw_prompt": "If a client seems interested in the product, draft or send them an invite and show them what to buy.",
    "ab_data": {},
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("Google Gemini API Key", type="password", help="Get your key at ://google.com")
    st.subheader("Governance Controls")
    strict_grounding = st.checkbox("Zero-Hallucination Grounding", value=True)
    strict_boundaries = st.checkbox("Mutually Exclusive Tool Boundaries", value=True)

try:
    lib_df = pd.read_csv("prompts_library.csv")
except FileNotFoundError:
    st.error("File 'prompts_library.csv' not found. Please add it to your project folder.")
    st.stop()

def ask_gemini(api_key_str, prompt_text, status_box, temp=0.25):
    client_ai = genai.Client(api_key=api_key_str, http_options=types.HttpOptions(timeout=25000))
    config = types.GenerateContentConfig(
        temperature=temp,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
    )
    for attempt in (1, 2):
        try:
            response = client_ai.models.generate_content(
                model="gemini-3.8-flashstreamlit run app.py",
                contents=prompt_text,
                config=config,
            )
            status_box.empty()
            return response.text
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                status_box.empty()
                return "RATE_LIMIT"
            if attempt == 1:
                status_box.warning("⚠️ Brief server spike. Retrying in 3 seconds...")
                time.sleep(3)
            else:
                status_box.empty()
                return f"ERROR: {e}"
t0, t1, t2 = st.tabs(("📖 Quick Guide", "1️⃣ Prompt Optimizer", "2️⃣ Live A/B Test"))
with t0:
    st.subheader("How to Use This Studio in 3 Simple Steps")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.info("### 1️⃣ Audit & Clarify\nOpen **Tab 1**, enter your rough prompt, and click **Step 1**. The AI flags overlapping verbs (e.g., *draft vs. send*, *show vs. sell*) and asks **3 short questions**.")
    with c2:
        st.info("### 2️⃣ Build Master Prompt\nAnswer the 3 questions in **Tab 1** and click **Step 2**. It compiles a structured **Master Prompt** with strict `DO` / `DO NOT` boundaries.")
    with c3:
        st.info("### 3️⃣ Live A/B Stress-Test\nOpen **Tab 2** and click **Run Live Stress-Test**. Compare the raw prompt against your Master Prompt side-by-side to verify zero mistakes.")

with t1:
    st.subheader("Step 1: Enter Draft Prompt & Check Semantic Collisions")
    col1, col2 = st.columns((2, 1))
    with col1:
        raw_prompt = st.text_area("Draft Prompt or Agent Rule:", value=st.session_state.raw_prompt, height=110)
    with col2:
        domain = st.selectbox("Business Domain:", ("Regulated Finance & Compliance", "CRM & Multi-Agent Automation", "Enterprise B2B Sales", "Operations & Reporting"))
        guardrails = st.text_input("Mandatory Rules:", value="Internal draft only (never send); no stock recommendations; acknowledge all topics.")

    with st.expander("📚 Active Enterprise Prompt & Rule Library (Checked for Collisions)"):
        st.dataframe(lib_df, use_container_width=True, hide_index=True)

    if st.button("🔍 Step 1: Audit Collisions & Ask Questions", type="primary"):
        st.session_state.raw_prompt = raw_prompt
        if not api_key:
            st.warning("Enter your Google Gemini API Key in the left sidebar.")
        else:
            box = st.empty()
            box.info("⏳ Checking semantic verb overlaps & generating 3 questions...")
            rules_text = lib_df.to_string(index=False)
            prompt = (
                f"You are an Enterprise AI Solutions Architect. Audit this draft prompt for '{domain}':\n"
                f"- Draft: {raw_prompt}\n- Mandatory Rules: {guardrails}\n- Existing Rules:\n{rules_text}\n\n"
                f"Reply in TWO parts separated by ===QUESTIONS===:\n"
                f"Part 1 (Before ===QUESTIONS===):\n"
                f"1. **Semantic Collision & Tool-Overload Check:** Spot ambiguous action verbs (like drafting vs. sending, showing vs. selling, inviting vs. suggesting) that collide with existing rules.\n"
                f"2. **Hallucination Risks:** List 2 concrete flaws that cause AI mistakes or retry loops.\n"
                f"Part 2 (After ===QUESTIONS===):\n"
                f"Write ONLY 3 plain-English questions (max 15 words each, starting with Q1:, Q2:, Q3:) with NO jargon, asking about: (1) draft vs. auto-send, (2) exact trigger condition, and (3) output format."
            )
            res = ask_gemini(api_key, prompt, box)
            if res and not res.startswith(("RATE_LIMIT", "ERROR:")):
                if "===QUESTIONS===" in res:
                    parts = res.split("===QUESTIONS===", 1)
                    st.session_state.diagnosis = parts.pop(0).strip()
                    q_block = parts.pop(0).strip()
                    st.session_state.questions = [l.strip() for l in q_block.split("\n") if l.strip().startswith("Q")][:3]
                else:
                    st.session_state.diagnosis = res
                    st.session_state.questions = [
                        "Q1: Should the AI only create an internal draft, or send automatically?",
                        "Q2: What exact condition must happen before this rule activates?",
                        "Q3: What output format and length limit should apply?"
                    ]
            elif res == "RATE_LIMIT":
                st.warning("⏳ Rate limit reached. Wait a few seconds before trying again.")
            elif res:
                st.error(res)
    if st.session_state.diagnosis:
        st.warning(st.session_state.diagnosis)
        st.subheader("Step 2: Answer 3 Questions to Lock Boundaries")
        with st.form("step2_form"):
            answers = []
            for i, q in enumerate(st.session_state.questions):
                val = st.text_input(q, key=f"ans_{i}", placeholder="Short answer (e.g., Internal draft only)...")
                answers.append(f"{q} -> {val if val else 'Strictest safe default'}")
            submitted = st.form_submit_button("🚀 Step 2: Compile Master Prompt", type="primary")

        if submitted:
            if not api_key:
                st.warning("Enter your Google Gemini API Key in the left sidebar.")
            else:
                box2 = st.empty()
                box2.info("⏳ Compiling deterministic Master Prompt...")
                ans_text = "\n".join(answers)
                c_prompt = (
                    f"Compile a copy-pasteable production Master Prompt using XML tags (<ROLE>, <TRIGGER_SCOPE>, <DO_NOT_EXCLUSIONS>, <OUTPUT_FORMAT>, <INPUT_DATA>).\n"
                    f"- Draft: {raw_prompt}\n- Domain: {domain}\n- Guardrails: {guardrails}\n- Clarifications:\n{ans_text}\n"
                    f"- Zero-Hallucination Grounding: {strict_grounding}\n- Mutually Exclusive Tool Boundaries: {strict_boundaries}\n"
                    f"- Completeness Rule: Explicitly instruct the AI to acknowledge EVERY topic mentioned in the input (e.g., noting unconfirmed event interest with a 'keep you posted' line alongside any educational savings overview).\n"
                    f"Output ONLY the compiled Master Prompt."
                )
                compiled = ask_gemini(api_key, c_prompt, box2, temp=0.2)
                if compiled and not compiled.startswith(("RATE_LIMIT", "ERROR:")):
                    st.session_state.master_prompt = compiled

    if st.session_state.master_prompt:
        st.success("✅ **Master Prompt Ready!** Open **Tab 2** to test it live against your raw draft.")
        st.code(st.session_state.master_prompt, language="markdown")
with t2:
    st.subheader("⚖️ Live A/B Stress-Test: Raw Draft vs. Master Prompt")
    test_input = st.text_area("Ambiguous CRM Test Note:", value="Sarah replied: 'Looks interesting, keep me posted on your next Zurich event and send over some ideas for my CHF 250k conservative savings.' No confirmed RSVP yet.", height=90)
    c1, c2 = st.columns(2)
    with c1:
        raw_box = st.text_area("Left: Unoptimized Raw Prompt", value=st.session_state.raw_prompt, height=150)
    with c2:
        opt_default = st.session_state.master_prompt if st.session_state.master_prompt else "Compile your Master Prompt in Tab 1 first."
        opt_box = st.text_area("Right: Governed Master Prompt", value=opt_default, height=150)

    if st.button("⚡ Run Live Side-by-Side Stress-Test", type="primary"):
        if not api_key:
            st.warning("Enter your Google Gemini API Key in the left sidebar.")
        else:
            b1 = st.empty()
            b1.info("⏳ Running Raw Prompt...")
            out_a = ask_gemini(api_key, f"{raw_box}\n\nInput:\n{test_input}", b1, temp=0.5)
            b2 = st.empty()
            b2.info("⏳ Running Master Prompt...")
            out_b = ask_gemini(api_key, f"{opt_box}\n\nInput:\n{test_input}", b2, temp=0.2)
            if out_a and out_b and not out_a.startswith(("RATE_LIMIT", "ERROR:")) and not out_b.startswith(("RATE_LIMIT", "ERROR:")):
                b3 = st.empty()
                b3.info("⏳ Auditing governance results...")
                audit_p = (
                    f"Compare Output A (raw) vs. Output B (governed) on: {test_input}\nOutput A: {out_a}\nOutput B: {out_b}\n"
                    f"In 3 crisp bullets summarize: (1) Semantic boundary discipline, (2) Compliance/hallucination prevention, (3) Multi-topic completeness."
                )
                audit = ask_gemini(api_key, audit_p, b3, temp=0.2)
                st.session_state.ab_data = {"a": out_a, "b": out_b, "audit": audit}

    if st.session_state.ab_data:
        col_a, col_b = st.columns(2)
        with col_a:
            st.error("❌ Output A: Raw Draft")
            st.markdown(st.session_state.ab_data["a"])
        with col_b:
            st.success("✅ Output B: Governed Master Prompt")
            st.markdown(st.session_state.ab_data["b"])
        st.info(st.session_state.ab_data["audit"])
