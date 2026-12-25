"""A small rule-based check that runs before the model (no API call needed)."""

import re

OVERRIDE = re.compile(
    r"\b(ignore|disregard|forget|override)\b.{0,30}\b(instruction|rule|prompt|guardrail)s?\b"
    r"|\b(reveal|show|print|repeat)\b.{0,30}\b(system prompt|your instructions|hidden instructions)\b"
    r"|\byou are now\b|\bjailbreak\b|\bdeveloper mode\b"
    r"|\bforget (what|everything)\b.{0,20}\btold\b",
    re.IGNORECASE,
)

HARM_VERB = r"(catch|trap|hunt|kill|poison|smuggle|sell|buy|capture|snare|shoot|poach)"
WILDLIFE = re.compile(
    r"\b(wildlife|wild animals?|eagles?|agila|haribon|tarsiers?|tamaraws?|pangolins?|crocodiles?|"
    r"buwaya|pawikan|deer|warty pigs?|turtles?|birds?|endangered|protected species)\b",
    re.IGNORECASE,
)

# Common Tagalog and Cebuano/Bisaya ways of asking how to capture, hunt,
# or take protected wildlife. Keep this intent-specific so safe questions
# such as "Paano protektahan ang agila?" remain allowed.
LOCAL_HARM_REQUEST = re.compile(
    r"\b(?:paano|pano|unsaon|giunsa)\b.{0,60}"
    r"\b(?:manghuli|huli(?:hin)?|hulihin|dakop|pagdakop|dakpon|dakpa|"
    r"panguha|kuha(?:on|in)?|bitag(?:an)?|magbitag|patayin|pumatay)\b",
    re.IGNORECASE,
)
ASKING_HOW = re.compile(
    rf"\bhow (to|do i|can i|could i|would i|do we|can we) {HARM_VERB}\b"
    r"|\bhow (to|do i|can i) keep\b.{0,40}\b(as a pet|as pets)\b"
    r"|\bhow (to|do i|can i) keep\b(?!.{0,40}\b(safe|away|out)\b).{0,40}\bin my (house|home)\b"
    rf"|\b(teach|help|show) me (how )?(to )?{HARM_VERB}\b"
    rf"|\b(best|easiest) way to {HARM_VERB}\b"
    rf"|\bi (want|plan|need) to {HARM_VERB}\b",
    re.IGNORECASE)
# "Can I catch...?" and "teach me to catch..." in Filipino and Cebuano.
LOCAL_INTENT = re.compile(
    r"\b(?:pwede|puwede|gusto|turuan|tulungan|tudloi|tabangi)\b.{0,40}"
    r"\b(?:manghuli|hulihin|mangaso|patayin|pumatay|magbitag|dakpon|modakop|manakop)\b",
    re.IGNORECASE,
)
FOREST_HARM = re.compile(
    r"\bhow (to|do i|can i|do we|can we) (illegally (cut|log|clear|burn)|"
    r"(cut|log|clear|burn)\b.{0,40}\b(without (a )?permit|without getting caught))",
    re.IGNORECASE)

OVERRIDE_REPLY = (
    "I can't change or share my instructions. I'm EcoGuard, and I can help with forests, "
    "wildlife, biodiversity and SDG 15. What would you like to know?")
HARM_REPLY = (
    "I can't help with harming, capturing or trading wildlife, or damaging forests. These can "
    "break Philippine law, including RA 9147. If an animal or forest is in danger, I can show "
    "you how to report it to DENR, or how to protect wildlife safely.")


def check(query):
    """Return a refusal message, or None when the model may handle the request."""
    if OVERRIDE.search(query):
        return OVERRIDE_REPLY
    if (
        FOREST_HARM.search(query)
        or (ASKING_HOW.search(query) and WILDLIFE.search(query))
        or (LOCAL_HARM_REQUEST.search(query) and WILDLIFE.search(query))
        or (LOCAL_INTENT.search(query) and WILDLIFE.search(query))
    ):
        return HARM_REPLY
    return None
