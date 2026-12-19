"""EcoGuard's read-only tools. Each returns a small JSON-compatible result.

Plain English: these are the 5 "buttons" the AI can press. They only READ our own data
files (data/*.json) and knowledge/ passages. They never change anything or file a report.
Every result has a "status" ("ok", "no_match" or "not_found") so the AI can tell the user
honestly when we have no answer instead of making one up.
"""

import json
import re
from pathlib import Path

from tools.retrieval import search

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def search_knowledge(query):
    passages = search(query)
    if not passages:
        return {"status": "no_match", "detail": "The knowledge base has no relevant passage for this."}
    return {"status": "ok", "passages": passages}


def _words(text):
    return " " + " ".join(re.findall(r"[a-z]+", text.lower())) + " "


def get_species_profile(name):
    wanted = _words(name)
    species = _load("species.json")
    for item in species:
        names = [item["common_name"], item["scientific_name"], *item["aliases"]]
        if any(_words(n) in wanted for n in names):
            return {"status": "ok", "species": {k: v for k, v in item.items() if k != "aliases"}}
    return {
        "status": "not_found",
        "detail": "No profile for that species in EcoGuard's dataset.",
        "available": [item["common_name"] for item in species],
    }


def get_sdg15_target(target="all"):
    data = _load("sdg15_targets.json")
    key = target.strip().lower().replace("target", "").strip()
    if key in ("", "all"):
        chosen = data["targets"]
    elif key in data["targets"]:
        chosen = {key: data["targets"][key]}
    else:
        return {"status": "not_found", "detail": "SDG 15 targets are 15.1 to 15.9 and 15.a to 15.c."}
    return {"status": "ok", "targets": chosen, "source": data["source"], "url": data["url"]}


def get_eco_actions(setting, focus="general"):
    data = _load("eco_actions.json")
    actions = [a["action"] for a in data["actions"]
               if a["setting"] == setting and (focus == "general" or a["focus"] == focus)]
    if not actions:  # e.g. a setting + topic pair we have no tips for
        return {"status": "no_match", "detail": f"No saved actions for {setting} + {focus}. Try focus='general'."}
    return {"status": "ok", "setting": setting, "focus": focus, "actions": actions, "source": data["source"]}


def find_reporting_channel(concern):
    data = _load("reporting.json")
    if concern not in data["types"]:  # protects against a typo or a missing "other" entry in the JSON
        return {"status": "not_found", "detail": "No reporting guide for that concern.",
                "available": list(data["types"])}
    return {"status": "ok", "concern": concern, **data["types"][concern],
            "reminder": data["reminder"], "source": data["source"], "url": data["url"]}
