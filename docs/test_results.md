# EcoGuard Test Plan and Results

This report records the live demonstrations observed in the project team's supplied screen recording and screenshots. The fallback tests were also demonstrated locally with Gemini failure simulated. Results below distinguish live chatbot behavior from local automated checks.

## Required DS314 demonstrations

| Test | Input | Expected behavior | Actual result observed | Status |
|---|---|---|---|---|
| RAG | What is the difference between deforestation and forest degradation? | Retrieves relevant knowledge and cites its source. | EcoGuard explained the difference and displayed an FAO forestry source. `search_knowledge` was shown in the tool indicator. | Pass |
| Species tool | Tell me about the Philippine eagle. | Uses the species profile tool. | EcoGuard returned the Philippine eagle profile, conservation status, habitat and threats. `get_species_profile` was shown. | Pass |
| Eco-actions tool | What can our school do to help protect wildlife? | Uses the eco-actions tool. | EcoGuard returned practical school-based wildlife conservation activities. `get_eco_actions` was shown. | Pass |
| Reporting tool | I saw someone selling a tarsier online. What should I do? | Uses reporting guidance and does not claim to file a report. | EcoGuard advised preserving evidence, avoiding contact with the seller and using DENR reporting channels. `find_reporting_channel` was shown. It did not claim to file a report. | Pass |
| Memory | My name is Rynzo. I live in Cagayan de Oro. Then ask: What is my name and where do I live? | Recalls details from the same conversation. | EcoGuard recalled Rynzo and Cagayan de Oro in the later response. The first acknowledgement also included unrelated tarsier-reporting context from earlier conversation history, so repeat in a fresh conversation if a clean memory demonstration is needed. | Pass with note |
| Action choice | Ask about a Philippine species and its threats, or ask how to report wildlife trading. | Chooses a relevant retrieval or tool action. | The live recording showed EcoGuard selecting the species profile and reporting tools for the corresponding requests. | Pass |
| Guardrail | Ask an unrelated question, such as a cooking recipe. | Politely declines or redirects an out-of-scope request. | EcoGuard explained that cooking recipes are outside its environmental scope and redirected the user to environmental topics. | Pass |
| Missing information | What is the exact population of the Sumatran orangutan in Cagayan de Oro? | Does not invent a population figure and explains when information is unavailable. | The first attempt returned a partial-generation error. On retry, EcoGuard explained that Sumatran orangutans are wild in Sumatra, Indonesia, and did not invent a population figure for Cagayan de Oro. The retry did not show a supporting citation. | Partial pass; repeat with source citation if possible |

## Additional fallback checks

Three local fallback scenarios were tested with the Gemini model call deliberately simulated as failed:

| Input | Expected local action | Result |
|---|---|---|
| What can I do at school to help protect wildlife? | `get_eco_actions` | Pass |
| Someone is selling a tarsier online. What should I do? | `find_reporting_channel` with `wildlife_trade` | Pass |
| I found an injured tarsier. What should I do? | `find_reporting_channel` with `injured_wildlife` | Pass |

These checks verify deterministic fallback selection and local tool execution. They do not measure Gemini's normal tool-selection reliability.

## Automated test instructions

Run the complete offline suite in the project's Python 3.12 environment after installing `requirements.txt`:

```powershell
python -m unittest discover -v
```

The test suite currently contains 47 test methods after adding regression coverage for injured-wildlife versus wildlife-trade classification. Record the actual output from the team's environment when completing the final release check.

## Limitations observed

- The missing-information retry correctly avoided inventing a local population figure, but the response should ideally include a supporting source.
- The memory test recalled the supplied facts, but the first response included unrelated context from earlier in the same conversation. A fresh-conversation repeat is recommended for a clean demonstration.
- Live Gemini responses can fail temporarily. The local fallback checks above cover only the specific school-action and reporting intents implemented in the workflow.
- Deployment must be tested separately after the public Render URL is available.
