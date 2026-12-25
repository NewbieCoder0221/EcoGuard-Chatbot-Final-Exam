"""EcoGuard's read-only tools. Each returns a small JSON-compatible result.

Plain English: these are the three EcoGuard tools plus the knowledge retrieval function. They only READ our own data
files (data/*.json) and knowledge/ passages. They never change anything or file a report.
Results include a status such as "ok", "no_match", "not_found" or "guidance_only" so the
AI can tell the user honestly when it has no confirmed answer instead of making one up.
"""

import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from tools.retrieval import GENERIC_TERMS, search, tokenize

DATA = Path(__file__).resolve().parent.parent / "data"


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def search_knowledge(query):
    passages = search(query)
    if not passages:
        return {"status": "no_match", "detail": "The knowledge base has no relevant passage for this."}
    return {"status": "ok", "passages": passages}


def _name_words(text):
    """Lowercase words without punctuation, leading articles or a plural "s"."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    while words and words[0] in ("a", "an", "the"):
        words = words[1:]
    if words and len(words[-1]) > 3 and words[-1].endswith("s") and not words[-1].endswith(("ss", "us", "is")):
        words[-1] = words[-1][:-1]
    return words


def _similar(a, b):
    return SequenceMatcher(None, a, b).ratio()


def get_species_profile(name):
    """Match a whole common name, scientific name or alias, allowing small typos.

    A partial match is not enough: "Sunda pangolin" is a different animal from
    "Philippine pangolin", even though both end in "pangolin".
    """
    wanted = _name_words(name)
    species = _load("species.json")
    best_score, best_item = 0, None
    for item in species:
        profile = {k: v for k, v in item.items() if k != "aliases"}
        for known in [item["common_name"], item["scientific_name"], *item.get("aliases", [])]:
            words = _name_words(known)
            if words == wanted:
                return {"status": "ok", "species": profile}
            # Typos only: same number of words, and every word must be close.
            if len(words) == len(wanted) and all(_similar(a, b) >= 0.75 for a, b in zip(wanted, words)):
                score = _similar(" ".join(wanted), " ".join(words))
                if score > best_score:
                    best_score, best_item = score, profile
    if best_item and best_score >= 0.85:
        return {"status": "ok", "match_note": "Closest name match; confirm this is the species you meant.",
                "species": best_item}
    return {"status": "not_found", "detail": "No reliable profile match in EcoGuard's dataset.",
            "available": [item["common_name"] for item in species]}


def get_eco_actions(setting, focus="general"):
    data = _load("eco_actions.json")
    actions = [a["action"] for a in data["actions"]
               if a["setting"] == setting and (focus == "general" or a["focus"] == focus)]
    if not actions:  # e.g. a setting + topic pair we have no tips for
        return {"status": "no_match", "detail": f"No saved actions for {setting} + {focus}. Try focus='general'."}
    return {"status": "ok", "setting": setting, "focus": focus, "actions": actions, "source": data["source"]}


def find_reporting_channel(concern, location=""):
    data = _load("reporting.json")
    if concern not in data["types"]:  # protects against a typo or a missing "other" entry in the JSON
        return {"status": "not_found", "detail": "No reporting guide for that concern.",
                "available": list(data["types"])}
    entry = dict(data["types"][concern])
    # Remove any region-specific number from the generic contact list. Never imply it serves all regions.
    entry["contacts"] = [c for c in entry.get("contacts", []) if "Central Visayas" not in c and "(032)" not in c]
    return {"status": "ok", "concern": concern, **entry,
            "reminder": data["reminder"], "source": data["source"], "url": data["url"],
            "sources": data.get("sources", []),
            "location_note": (f"User location supplied: {location}. Confirm the responsible CENRO/PENRO or DENR regional office using the official directory; no local number has been verified by this dataset." if location else "Ask for the user's city/province before suggesting a regional office. National channels only are listed."),
            "local_contact_verified": False}


