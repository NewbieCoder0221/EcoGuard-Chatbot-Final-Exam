"""Declare each callable tool once. Its schema also validates incoming arguments.

Plain English: this is the menu of tools shown to the AI model. Each entry has a short
description (so the model knows WHEN to use it) and strict input rules (so bad inputs
are rejected before the tool runs).
"""

from dataclasses import dataclass
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict, Field

from tools.eco_tools import (
    find_reporting_channel,
    get_eco_actions,
    get_sdg15_target,
    get_species_profile,
    search_knowledge,
)


def _clean(schema):
    """Drop JSON-schema keys that Gemini does not support (it prints warnings for them)."""
    if isinstance(schema, dict):
        return {k: _clean(v) for k, v in schema.items()
                if k not in ("additionalProperties", "title") or not isinstance(v, (bool, str))}
    if isinstance(schema, list):
        return [_clean(v) for v in schema]
    return schema


@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    run: Callable

    def declaration(self, name):
        return {
            "name": name,
            "description": self.description,
            "parameters": _clean(self.inputs.model_json_schema()),
        }


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class KnowledgeInput(Inputs):
    query: str = Field(min_length=2, max_length=300, description="Short ENGLISH search query. If the user wrote in Tagalog or Bisaya, translate the key words to English first.")


class SpeciesInput(Inputs):
    name: str = Field(min_length=2, max_length=80, description="Species name in English, Latin or a local name, e.g. 'Philippine eagle' or 'haribon'.")


class SdgInput(Inputs):
    target: str = Field(default="all", max_length=20, description="'15.1' to '15.9', '15.a' to '15.c', or 'all'.")


class ActionsInput(Inputs):
    setting: Literal["home", "school", "community", "travel"] = Field(description="Where the user will act.")
    focus: Literal["forest", "wildlife", "waste", "general"] = Field(default="general", description="Topic.")


class ReportInput(Inputs):
    concern: Literal["illegal_logging", "wildlife_trade", "injured_wildlife", "forest_fire", "other"] = Field(
        description="Kind of environmental concern.")


TOOLS: dict[str, Tool] = {
    "search_knowledge": Tool(
        "Search EcoGuard's knowledge base on forests, deforestation, reforestation, biodiversity, "
        "conservation laws and SDG 15.", KnowledgeInput, search_knowledge),
    "get_species_profile": Tool(
        "Look up the conservation status, range and threats of one Philippine animal species.",
        SpeciesInput, get_species_profile),
    "get_sdg15_target": Tool(
        "Look up the official SDG 15 (Life on Land) targets.", SdgInput, get_sdg15_target),
    "get_eco_actions": Tool(
        "List practical actions to protect nature at home, school, in the community or while travelling.",
        ActionsInput, get_eco_actions),
    "find_reporting_channel": Tool(
        "Find which authority to contact and what to do about illegal logging, wildlife trade, "
        "injured wildlife or a forest fire. It does not file a report.", ReportInput, find_reporting_channel),
}
