# AI Quotation Assistant

Turns a client's server requirements (pasted text, PDF or Excel) into a reviewed annual VM hosting quotation. It is an independent AI extension of a quotation tool idea from my internship. All companies, rates and test data are invented.

## How it works

```mermaid
flowchart LR
    A[Text / PDF / Excel] --> B[Plain text]
    B --> C[LLM extraction]
    C --> D[Pydantic validation]
    D --> E[Human review]
    E --> F[Rule-based pricing]
```

- **Extraction:** Gemini (`gemini-3.5-flash-lite`), with Groq (`openai/gpt-oss-120b`) as fallback on API errors or invalid JSON.
- **No guessing:** unstated specs, and unnumbered plurals such as "app servers", stay blank for the reviewer.
- **Pricing:** plain Python picks the cheapest base VM plus add-ons, caps discounts at 25% and applies 18% GST.
- **Safety:** the extraction schema has no price or discount field, and the document is passed to the model as delimited data.

## Evaluation

A case counts as correct only if every server field and the bandwidth match.

| Set | Cases | Gemini | Groq |
|---|---|---|---|
| Development (used to tune the prompt) | 15 | 15/15 | 15/15 |
| Held out | 5 | 5/5 | 5/5 |

Average time per development case: 1.7 s (Gemini), 1.2 s (Groq).

The evaluation exposed a missing quantity rule in the prompt (11/15 before the fix) and an input that made the Groq extraction fail.

## Run it

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # add GEMINI_API_KEY and GROQ_API_KEY
streamlit run app.py
pytest
python -m evals.run_eval
python -m evals.run_eval --cases holdout.json
```

## Limitations

- The test sets are small and written for this project, not collected from real clients.
- Scanned PDFs are not supported.
- Injected text cannot set prices or discounts, but could still mislead other extracted fields, so review is required.
