"""Guard the request, run a bounded decide → tool → decide loop, then return the reply."""

import json
import logging
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agent.controller import choose
from agent.guardrails import check
from agent.memory import extract_facts
from tools.registry import TOOLS

MAX_DECISIONS = 6  # five tool rounds plus one final synthesis decision
logger = logging.getLogger(__name__)


class State(TypedDict):
    query: str
    history: list[dict]
    remembered: dict
    observations: list[dict]
    decision: dict
    steps: int
    answer: str
    status: str
    error_type: str


def guard(state):
    refusal = check(state["query"])
    return {"answer": refusal or "", "status": "blocked" if refusal else "success"}


def after_guard(state):
    return "finish" if state["answer"] else "decide"


def _provider_error_label(error):
    """Return a short provider error label without logging credentials or request data."""
    status = getattr(error, "status_code", None)
    if status is None:
        status = getattr(error, "code", None)
    if status is None:
        response = getattr(error, "response", None)
        status = getattr(response, "status_code", None)
    try:
        status = int(status)
    except (TypeError, ValueError):
        status = None
    label = type(error).__name__
    return f"{label} (HTTP {status})" if status and 100 <= status <= 599 else label


def deterministic_fallback_decision(query):
    """Choose a narrow local fallback for clear school-action/reporting requests."""
    text = re.sub(r"[^\w\s-]", " ", query.casefold())
    text = re.sub(r"\s+", " ", text).strip()

    school_words = ("school", "eskwelahan", "paaralan", "eskwela")
    wildlife_words = (
        "wildlife", "animal", "animals", "bird", "birds", "species", "biodiversity",
        "hayop", "mananap", "tarsier", "agila", "pawikan", "eagle", "turtle",
    )
    action_words = (
        "what can i do", "what should we do", "activities", "how can we help",
        "how can i help", "how to help", "protect", "school project",
        "unsa", "unsay", "unsaon", "buhaton", "makatabang", "paano",
        "ano ang pwede", "ano ang maaari", "gawin", "protek", "matulungan",
    )
    if (
        any(word in text for word in school_words)
        and any(word in text for word in wildlife_words)
        and any(word in text for word in action_words)
    ):
        return {"tool": "get_eco_actions", "args": {"setting": "school", "focus": "wildlife"}}

    report_signal = any(word in text for word in (
        "what should i do", "what do i do", "what can i do", "how do i report",
        "where can i report", "report this", "someone selling", "selling a", "selling an",
        "for sale", "wildlife trade", "poaching", "i found", "found an injured",
        "may nakita", "nakakita ko", "nakita nako", "nakit-an nako", "nagbebenta",
        "nagbaligya", "isumbong", "i-report", "ireport", "reportar",
        "unsa akong buhaton", "unsay akong buhaton", "unsaon pag report",
        "unsaon pagreport", "paano isumbong", "paano i report",
        "ano ang dapat kong gawin", "ano ang gagawin", "anong gagawin",
    ))

    wildlife_signal = any(word in text for word in (
        "tarsier", "eagle", "agila", "pangolin", "turtle", "pawikan", "tortoise",
        "wildlife", "animal", "bird", "hayop", "mananap", "baligya",
    ))

    # Check specific incidents before the general wildlife-trade rule. Otherwise,
    # an injured animal plus "what should I do?" can be mislabeled as illegal trade.
    injured_signal = any(word in text for word in (
        "injured", "wounded", "hurt", "sick", "injury", "hayop na sugatan",
        "sugatan na hayop", "nasugatan", "nasugatang", "nasamdan", "nasamdan nga hayop",
        "nasugatan na hayop", "nasamdan nga tarsier", "nasugatan na tarsier",
        "may sugat", "naay samad", "naay samad ang",
    ))
    logging_signal = any(word in text for word in (
        "illegal logging", "cutting trees illegally", "illegal tree cutting",
        "pagputol ng puno", "pagputol og kahoy", "nangputol og kahoy",
        "nagpuputol ng puno",
    ))
    fire_signal = any(word in text for word in (
        "forest fire", "wildfire", "forest is burning", "sunog sa gubat",
        "sunog sa lasang", "nasunog ang gubat", "nasunog ang lasang",
    ))

    trade_signal = any(word in text for word in (
        "someone selling", "selling", "being sold", "for sale", "seller",
        "wildlife trade", "trafficking", "poaching", "illegal trade",
        "nagbebenta", "nagbaligya", "baligya", "binebenta", "ibinebenta",
        "ipinagbibili", "pagbebenta",
    ))

    if report_signal and wildlife_signal and injured_signal:
        return {"tool": "find_reporting_channel", "args": {"concern": "injured_wildlife"}}
    if report_signal and logging_signal:
        return {"tool": "find_reporting_channel", "args": {"concern": "illegal_logging"}}
    if report_signal and fire_signal:
        return {"tool": "find_reporting_channel", "args": {"concern": "forest_fire"}}
    if report_signal and wildlife_signal and trade_signal:
        return {"tool": "find_reporting_channel", "args": {"concern": "wildlife_trade"}}

    return None


def _fallback_tool_answer(observations):
    """Render the two narrow fallback tool results without requiring another model call."""
    if not observations:
        return "The model could not respond. Try again shortly or check the server settings."
    item = observations[-1]
    name, result = item.get("tool", ""), item.get("result", {})
    if result.get("status") != "ok":
        return ("I could not retrieve a result from EcoGuard's local guide. "
                "Please try again later. No successful tool result is available for this request.")
    if name == "get_eco_actions":
        actions = result.get("actions", [])
        if not actions:
            return "I could not find matching school-based actions in the current guide."
        return "Gemini was temporarily unavailable, so I used EcoGuard's local school-action guide.\n\n" + \
            "Practical ways to help protect wildlife at school:\n" + \
            "\n".join(f"- {action}" for action in actions) + \
            "\n\nChoose actions that are safe and coordinate activities with school staff."
    if name == "find_reporting_channel":
        steps = result.get("steps", [])
        contacts = result.get("contacts", [])
        parts = ["Gemini was temporarily unavailable, so I used EcoGuard's local reporting guide.",
                 "\nRecommended next steps:"]
        parts.extend(f"- {step}" for step in steps)
        if contacts:
            parts.append("\nReporting channels (verify current details before use):")
            parts.extend(f"- {contact}" for contact in contacts)
        note = result.get("location_note") or result.get("reminder")
        if note:
            parts.append("\n" + note)
        reminder = result.get("reminder")
        if reminder and reminder != note:
            parts.append(reminder)
        return "\n".join(parts)
    return "The selected local tool returned information, but the model was unavailable to summarize it."


def decide(state):
    if state["steps"] >= MAX_DECISIONS:
        return {"answer": "I could not complete the request within the step limit. Try asking for one thing at a time."}
    # Once a local fallback has run, do not call Gemini again merely to summarize it.
    if state.get("status") == "recovered" and state["observations"]:
        fallback_result = state["observations"][-1].get("result", {})
        if fallback_result.get("status") == "ok":
            return {"answer": _fallback_tool_answer(state["observations"]), "status": "recovered"}
        return {
            "answer": _fallback_tool_answer(state["observations"]),
            "status": "partial",
            "error_type": state.get("error_type") or "local_tool_failed",
        }
    try:
        decision = choose(state)
    except Exception as error:
        error_label = _provider_error_label(error)
        logger.warning("Model request failed: %s", error_label)
        fallback = deterministic_fallback_decision(state["query"]) if not state["observations"] else None
        if fallback:
            return {"decision": fallback, "steps": state["steps"] + 1,
                    "status": "recovered", "error_type": error_label}
        if state["observations"]:
            return {"answer": "EcoGuard retrieved information, but Gemini could not finish summarizing it. Please try again.",
                    "status": "partial", "error_type": error_label}
        return {"answer": "The model could not respond. Try again shortly or check the server settings.",
                "status": "model_error", "error_type": error_label}
    next_steps = state["steps"] + 1
    # With MAX_DECISIONS=6, allow at most five tool executions and reserve
    # the sixth model decision for a final natural-language answer.
    if next_steps >= MAX_DECISIONS and decision.get("tool"):
        return {
            "decision": decision,
            "answer": "I reached the step limit (tool-use limit). Try asking for one thing at a time.",
            "steps": next_steps,
        }
    return {"decision": decision, "answer": decision.get("answer", ""), "steps": next_steps}


def execute_tool(state):
    decision = state["decision"]
    name = decision["tool"]
    tool = TOOLS.get(name)
    if tool is None:
        result = {"status": "error", "detail": "This tool is not available."}
    else:
        try:
            args = tool.inputs.model_validate(decision["args"])
            result = tool.run(**args.model_dump())
            if len(json.dumps(result, ensure_ascii=False)) > 6000:
                result = {"status": "error", "detail": "The tool result is too large. Narrow the request."}
        except ValidationError:
            result = {"status": "error", "detail": "Tool inputs are missing or invalid."}
        except Exception as error:
            logger.warning("Tool %s failed (%s)", name, type(error).__name__)
            result = {"status": "error", "detail": "The tool failed. Try a different request."}
    return {"observations": state["observations"] + [{"tool": name, "result": result}]}


def next_step(state):
    return "finish" if state["answer"] else "tool"


builder = StateGraph(State)
builder.add_node("guard", guard)
builder.add_node("decide", decide)
builder.add_node("tool", execute_tool)
builder.add_edge(START, "guard")
builder.add_conditional_edges("guard", after_guard, {"finish": END, "decide": "decide"})
builder.add_conditional_edges("decide", next_step, {"finish": END, "tool": "tool"})
builder.add_edge("tool", "decide")
graph = builder.compile()


def source_list(observations):
    """Build citations in Python from tool results, so the model cannot invent them."""
    sources = {}
    for item in observations:
        result = item["result"]
        if result.get("status") not in ("ok", "guidance_only"):
            continue
        entries = [result, result.get("species", {}), *result.get("passages", [])]
        for source in result.get("sources", []):
            if isinstance(source, dict) and source.get("title"):
                sources[source["title"]] = source.get("url", "") if source.get("url", "").startswith("http") else ""
        for entry in entries:
            if "source" in entry:
                url = entry.get("url", "")
                sources[entry["source"]] = url if url.startswith("http") else ""
            elif entry.get("url", "").startswith("http") and entry.get("title"):
                sources[entry["title"]] = entry["url"]
    lines = [f"- {name}" + (f": {url}" if url else "") for name, url in list(sources.items())[:3]]
    return "\n\nSources:\n" + "\n".join(lines) if lines else ""


def reply(query, history, remembered=None):
    result = graph.invoke({
        "query": query,
        "history": history,
        # Include facts stated in this very message as well.
        "remembered": {**(remembered or {}), **extract_facts(query)},
        "observations": [],
        "decision": {},
        "steps": 0,
        "answer": "",
        "status": "success",
        "error_type": "",
    })
    sources = source_list(result["observations"])
    return {
        "answer": result["answer"][:4000 - len(sources)] + sources,
        "tools": [item["tool"] for item in result["observations"]],
        "status": result.get("status", "success"),
        "error_type": result.get("error_type", ""),
    }
