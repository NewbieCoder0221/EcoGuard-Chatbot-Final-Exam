# EcoGuard Documentation Report

**Course:** DS314 — Introduction to Generative AI  
**Project:** EcoGuard — SDG 15: Life on Land  
**Group members:** Rynzo Raphael Ruiz and Johann Lloyd Megalbio  
**GitHub repository:** Add the URL after pushing the project.  
**Render application:** Add the public URL after deployment.

## 1. Project Overview

EcoGuard is an environmental education chatbot focused on United Nations Sustainable Development Goal 15 (Life on Land). It is intended for students, teachers and community members in the Philippines who want understandable information about forests, wildlife and biodiversity.

The chatbot helps users find environmental information, look up selected Philippine wildlife species, discover practical conservation actions and understand how to report environmental concerns. It cannot file reports, contact authorities, identify animals from images, provide veterinary or legal advice, or guarantee that every answer is current. Users should verify important information with official sources.

## 2. Chatbot Design and Branding

The name EcoGuard reflects its purpose: helping people understand and protect nature. The interface uses a green environmental theme. Its tone is friendly, clear and educational, with simple explanations for non-specialists. The welcome screen does not display suggested questions; users write their own messages.

Screenshots are included in `docs/screenshots/`:

- `welcome-desktop.png` shows the desktop interface.
- `welcome-phone.png` shows the mobile layout.

## 3. System Architecture and Workflow

EcoGuard uses the supplied FastAPI and LangGraph starter structure. The workflow is intentionally simple:

```mermaid
flowchart TD
    A[User message] --> B[Session memory]
    B --> C[Basic guardrail check]
    C -->|Unsafe or out of scope| D[Safe response]
    C -->|Allowed| E[Gemini decides next step]
    E -->|Knowledge question| F[RAG search]
    E -->|Species question| G[Species profile tool]
    E -->|Practical action| H[Eco-actions tool]
    E -->|Reporting question| I[Reporting guidance tool]
    F --> J[Gemini writes answer]
    G --> J
    H --> J
    I --> J
    J --> K[Answer with available sources]
```

The application receives a message, loads recent conversation context, checks basic safety rules, and asks the model whether to answer directly, retrieve information or call a tool. Tool inputs are validated before execution. The final answer is returned to the browser with source links when available.

## 4. Knowledge Base and RAG

The knowledge base is stored in `knowledge/` as Markdown files about SDG 15, forests, biodiversity and conservation. The material includes summaries based on sources such as the United Nations, FAO and biodiversity references. Each passage includes source information where available.

Retrieval uses BM25-style keyword matching, stop-word removal, light stemming and selected Filipino/Cebuano vocabulary mapping. This is a simple lexical retrieval method, not vector or embedding search. The knowledge base is small and may not contain an answer to every question. When no relevant passage is found, EcoGuard should say that it does not have enough verified information instead of guessing.

The JSON files in `data/` provide the selected species profiles, eco-actions and reporting guidance. Species information has source notes and assessment dates may differ. Eco-actions are curated educational suggestions. Reporting information is guidance only and does not submit a report or verify a local office's current contact details.

## 5. Tool Calling and Agentic Behavior

The final version keeps three user-facing tools plus the RAG retrieval function:

| Tool | Purpose | Input | Output |
|---|---|---|---|
| `get_species_profile` | Look up a selected Philippine species | Common, scientific or local name | Species profile and source details, or a clear not-found result |
| `get_eco_actions` | Suggest practical conservation activities | Setting and focus | Actions for home, school, community or travel |
| `find_reporting_channel` | Explain safe reporting steps | Environmental concern and optional location | Reporting guidance, available national channels and sources |
| `search_knowledge` (RAG) | Retrieve relevant environmental information | Search query | Relevant knowledge passages and source details |

The model chooses the appropriate retrieval or tool based on the user's question. The tools read project data and do not make external changes. In particular, the reporting tool does not file a report or claim that authorities have been contacted.

## 6. Memory

EcoGuard keeps recent messages and selected facts during the current conversation. This allows it to refer to information the user shared earlier, such as a name, location or preferred language. Memory is temporary and is cleared when the conversation is reset, expires or the server restarts. It is not permanent account-level memory.

Example demonstration:

1. User: “My name is Ana and I live in Bohol.”
2. User: “What is my name and where do I live?”
3. Expected behavior: EcoGuard recalls Ana and Bohol from the same conversation.

## 7. System Prompt and Guardrails

The system prompt defines EcoGuard's role, SDG 15 focus, intended users, tone, tool-use instructions and limitations. Basic rule-based checks run before the model to handle obvious prompt-injection attempts and requests to harm, capture or trade wildlife or illegally damage forests.

EcoGuard should politely redirect unrelated requests, refuse harmful instructions, and explain when the knowledge base or a tool does not have enough information. These are basic protections, not a guarantee against every unsafe or misleading request.

## 8. Customizations and Contributions

The supplied starter repository provided the basic FastAPI application, LangGraph workflow structure, memory handling, tool registry and web interface. The group customized the starter for SDG 15 by adding EcoGuard branding, environmental knowledge files, species and reporting data, retrieval, tools, guardrails, tests and documentation.

The group agreed to an equal overall contribution split:

| Member | Contribution |
|---|---|
| **Rynzo Raphael Ruiz** | Initialized the project, created the core files and project structure, developed one half of the original tool implementations, integrated the components and finalized the project. |
| **Johann Lloyd Megalbio** | Developed the other half of the original tool implementations, reviewed the project files, and corrected and fixed files that needed improvement. |

The overall contribution was divided equally. To keep the submitted version manageable and aligned with the assignment, the final build retains three user-facing tools plus RAG retrieval.

## 9. Testing and Results

Run offline tests after installing the packages in `requirements.txt`:

```powershell
python -m unittest discover -v
```

For the live model demonstration, configure `.env` and run:

```powershell
python demo_test.py
```

The supplied live demonstration recording and screenshots show successful RAG retrieval, each of the three user-facing tools, appropriate tool selection and an out-of-scope refusal. The screenshots also show successful recall of a user's name and location in a later message. The missing-information test did not invent a population figure on retry, although the first attempt had a model-generation error and the retry did not include a supporting citation.

The observed inputs, outputs, outcomes and remaining limitations are recorded in `docs/test_results.md`. Offline tests do not prove that the live model always selects the correct tool. The complete test suite must be run in the project's Python 3.12 environment with the actual dependencies installed.

## 10. Limitations and Recommendations

- The knowledge base is small and uses keyword retrieval. It may miss questions phrased in unfamiliar ways.
- Species information may become outdated. Check the source and assessment date before relying on it.
- Reporting guidance does not file reports or verify local office contact details.
- Conversation memory is temporary.
- EcoGuard does not provide veterinary or legal advice or identify species from images.

Reasonable future improvements include adding more trusted Philippine environmental sources, improving retrieval with a tested semantic search method, and maintaining an official directory of DENR offices. These are optional improvements, not requirements for the current project.

## 11. References

- United Nations. Goal 15: Life on Land. https://www.un.org/sustainabledevelopment/biodiversity/
- United Nations Department of Economic and Social Affairs. Goal 15 targets and indicators. https://sdgs.un.org/goals/goal15
- Food and Agriculture Organization of the United Nations. Forest Resources Assessment and forestry definitions. https://www.fao.org/forest-resources-assessment/en/
- Convention on Biological Diversity. Philippines country profile. https://www.cbd.int/countries/profile?country=ph
- BirdLife International. Philippine Eagle species factsheet. https://datazone.birdlife.org/species/factsheet/philippine-eagle-pithecophaga-jefferyi
- DENR. Official website and public information. https://denr.gov.ph/
- Republic Act No. 9147, Wildlife Resources Conservation and Protection Act. https://lawphil.net/statutes/repacts/ra2001/ra_9147_2001.html
- Project team: curated eco-action suggestions and chatbot knowledge summaries. These are educational summaries, not official measurements.
- Software libraries: Python, FastAPI, Pydantic, LangGraph, LangChain Google GenAI and python-dotenv. See `requirements.txt` for versions.

**Submission reminder:** Add the actual GitHub repository URL and deployed Render URL after publication and deployment. Do not include API keys or passwords in the repository or report.
