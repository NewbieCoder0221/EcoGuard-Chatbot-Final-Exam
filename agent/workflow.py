"""Guard the request, run a bounded decide → tool → decide loop, then return the reply."""

import json
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agent.controller import choose
from agent.guardrails import check
from agent.memory import extract_facts
from tools.registry import TOOLS

MAX_DECISIONS = 4
logger = logging.getLogger(__name__)


class State(TypedDict):
    query: str
    history: list[dict]
    remembered: dict
    observations: list[dict]
    decision: dict
    steps: int
    answer: str


def guard(state):
    refusal = check(state["query"])
    return {"answer": refusal or ""}


def after_guard(state):
    return "finish" if state["answer"] else "decide"


def decide(state):
    if state["steps"] >= MAX_DECISIONS:
        return {"answer": "I reached my step limit. Try asking for one thing at a time."}
    try:
        decision = choose(state)
    except Exception as error:
        # Log the error type only. Provider exception text can contain sensitive data.
        logger.warning("Model request failed (%s)", type(error).__name__)
        return {"answer": "The model could not respond. Try again shortly or check the server settings."}
    return {"decision": decision, "answer": decision.get("answer", ""), "steps": state["steps"] + 1}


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
        if result.get("status") != "ok":
            continue
        for entry in [result, result.get("species", {}), *result.get("passages", [])]:
            if "source" in entry:
                url = entry.get("url", "")
                sources[entry["source"]] = url if url.startswith("http") else ""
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
    })
    sources = source_list(result["observations"])
    return {
        "answer": result["answer"][:4000 - len(sources)] + sources,
        "tools": [item["tool"] for item in result["observations"]],
    }
