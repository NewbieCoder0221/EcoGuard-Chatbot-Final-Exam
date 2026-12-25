# EcoGuard — SDG 15: Life on Land

EcoGuard is a simple environmental education chatbot for students and communities in the Philippines. It helps users learn about forests, wildlife and biodiversity, find information in a small knowledge base, look up selected Philippine species, discover practical conservation actions and understand how to report environmental concerns.

## Project and group

- **Course:** DS314 — Introduction to Generative AI
- **SDG:** 15 — Life on Land
- **Group members:** Rynzo Raphael Ruiz and Johann Lloyd Megalbio
- **GitHub repository:** (https://github.com/NewbieCoder0221/EcoGuard-Chatbot-Final-Exam.git)
- **Render application:** (https://ecoguard-7jc7.onrender.com/)

### Contributions

| Member | Contribution |
|---|---|
| **Rynzo Raphael Ruiz** | Initialized the project, created the core files and project structure, developed one half of the original tool implementations, integrated the components and finalized the project. |
| **Johann Lloyd Megalbio** | Developed the other half of the original tool implementations, reviewed the project files, and corrected and fixed files that needed improvement. |

## 1. What it does
The overall contribution was divided equally. The simplified final version keeps three user-facing tools: species lookup, eco-action suggestions and reporting guidance. Knowledge retrieval is implemented separately as the RAG feature. The team reduced optional features to keep the final project manageable and aligned with the assignment.

## Main features

- **RAG:** Searches the Markdown knowledge base using BM25 keyword retrieval.
- **Three tools:** Philippine species profile, practical eco-actions and environmental reporting guidance.
- **Conversation memory:** Uses recent messages and facts shared during the current conversation.
- **Simple workflow:** The chatbot decides whether to answer directly, retrieve knowledge or call one of its tools.
- **Guardrails:** Handles unrelated requests, harmful wildlife requests and attempts to override its instructions.
- **Interface:** A lightweight web chat with EcoGuard branding and no suggested questions.

## Requirements

- Python 3.12
- A Gemini API key

## Install and run on Windows

Open PowerShell in the folder containing `main.py` and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your Gemini API key to `.env`:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.1-flash-lite
```

Start the chatbot:

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Open http://127.0.0.1:8000. The health endpoint is http://127.0.0.1:8000/health.

## Tests

Run the offline tests:

```powershell
python -m unittest discover -v
```

Run the live demonstration (requires a working Gemini API key and internet access):

```powershell
python demo_test.py
```

See `docs/test_results.md` for the live scenarios observed so far, their outcomes and the remaining testing notes. Repeat any scenario marked partial before the final presentation.

## Deploy on Render

The `render.yaml` file is not needed. Create the service through the Render website:

1. Push this project to GitHub.
2. In Render, choose **New → Web Service** and connect the GitHub repository.
3. Set the build command to `pip install -r requirements.txt`.
4. Set the start command to `uvicorn main:app --host 0.0.0.0 --port $PORT`.
5. Add `GEMINI_API_KEY` as a secret environment variable. Add `GEMINI_MODEL` with value `gemini-3.1-flash-lite`.
6. Deploy and test the public URL and `/health` endpoint.

Never upload `.env`, API keys or passwords to GitHub.

## Limitations

- The knowledge base is small and uses keyword retrieval, not vector embeddings.
- Species information may become outdated; check the cited source and assessment date.
- Reporting guidance does not submit a report or verify local office phone numbers.
- Conversation memory is temporary and is not shared across accounts or devices.
- EcoGuard does not provide veterinary or legal advice, identify species from images, or monitor wildlife live.

## Data and references

The knowledge base contains sourced summaries about SDG 15, forests, conservation and biodiversity. Species and reporting information is stored in the project's data files with source notes. Curated eco-actions are educational suggestions, not official measurements. See `docs/documentation_report.md` for the full project explanation and references.
