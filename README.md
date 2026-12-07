# enterprise-prompt-optimizer
Enterprise Prompt Governance &amp; Optimization Studio

## Run in GitHub Codespaces

Start the app with:

```bash
streamlit run app.py
```

In the **Ports** tab, make sure port `8501` is forwarded, then open its
forwarded address. For a browser outside your authorized GitHub account, the
port must be public; only do this if you intend to expose the app publicly.

### Model-Agnostic Compatibility
Runs out-of-the-box on Google Gemini's free tier for zero-cost testing, and uses Anthropic's XML tag schema (`<ROLE>`, `<DO_NOT_EXCLUSIONS>`) for seamless compatibility with **Claude Sonnet / Haiku**.
