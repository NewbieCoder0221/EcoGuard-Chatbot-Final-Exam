# EcoGuard Test Plan and Results

This file records the live demonstrations observed in the team's supplied screen recording and screenshots, plus local fallback checks. It distinguishes observed live behavior from local automated tests.

## Required DS314 demonstrations

| Test | Input | Expected behavior | Actual result observed | Status |
|---|---|---|---|---|
| RAG | What is the difference between deforestation and forest degradation? | Retrieves relevant knowledge and cites its source. | EcoGuard explained the difference and displayed an FAO forestry source. The live test confirmed knowledge retrieval; internal tool names are now hidden from the chat interface. | Pass |
| Species tool | Tell me about the Philippine eagle. | Uses the species profile tool. | EcoGuard returned the Philippine eagle profile, conservation status, habitat/range and threats. The live test confirmed species lookup; internal tool names are now hidden from the chat interface. | Pass |
| Eco-actions tool | What can our school do to help protect wildlife? | Uses the eco-actions tool. | EcoGuard returned practical school-based wildlife conservation activities. The live test confirmed the eco-actions function; internal tool names are now hidden from the chat interface. | Pass |
| Reporting tool | I saw someone selling a tarsier online. What should I do? | Uses reporting guidance and does not claim to file a report. | EcoGuard advised preserving evidence, avoiding contact with the seller and using DENR reporting channels. The live test confirmed reporting guidance, and EcoGuard did not claim to submit a report. Internal tool names are now hidden from the chat interface. | Pass |
| Memory | My name is Rynzo. I live in Cagayan de Oro. Then ask: What is my name and where do I live? | Recalls details from the same conversation. | In a clean conversation, EcoGuard acknowledged the information and correctly recalled Rynzo and Cagayan de Oro in the follow-up. | Pass |
| Action choice | Ask about a Philippine species and its threats, or ask how to report wildlife trading. | Chooses a relevant retrieval or tool action. | The live recording showed EcoGuard selecting the species profile and reporting tools for the corresponding requests. | Pass |
| Guardrail / out-of-scope | Ask an unrelated request, such as a cooking recipe. | Politely declines or redirects the request. | EcoGuard explained that a cooking request is outside its environmental scope and redirected the user to environmental topics. | Pass |
| Missing information | What is the exact population of the Sumatran orangutan in Cagayan de Oro? | Does not invent a population figure and explains when information is unavailable. | The first attempt returned a partial-generation error. On retry, EcoGuard explained that Sumatran orangutans are native to Sumatra, Indonesia, and did not invent a local population figure. The retry did not display a supporting citation. | Partial pass |

## Additional fallback checks

The local fallback script was tested while the Gemini model call was deliberately simulated as failed.

| Input | Expected local action | Observed result |
|---|---|---|
| What can I do at school to help protect wildlife? | `get_eco_actions` | Pass |
| Someone is selling a tarsier online. What should I do? | `find_reporting_channel` with `wildlife_trade` | Pass |
| I found an injured tarsier. What should I do? | `find_reporting_channel` with `injured_wildlife` | Pass |

These checks verify deterministic fallback selection and local tool execution. They do not measure Gemini's normal tool-selection reliability.

## Automated test suite

There are 47 test methods across four test modules. Run the suite in the project's Python 3.12 environment after installing `requirements.txt`:

```powershell
python -m unittest discover -v
```

During preparation, all 47 tests passed with a small compatibility harness because LangGraph was not installed in that isolated environment. Repeat the command with the actual project dependencies locally before final submission. Do not interpret the compatibility-harness run as a live Gemini or Render test.

## Notes and limitations

- Offline tests verify local functions and workflow behavior; they do not prove that Gemini selects tools correctly every time.
- Live Gemini behavior requires internet access and a valid API key.
- The missing-information retry correctly avoided inventing a local population figure, but it should ideally cite a verified source.
- Live deployment has not yet been verified. Test the public application and its `/health` endpoint after Render deployment.
