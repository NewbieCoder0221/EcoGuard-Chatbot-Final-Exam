"""Store recent history plus a few user-shared facts for each browser conversation."""

import re
from dataclasses import dataclass, field
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

HISTORY_MESSAGES = 10
MAX_SESSIONS = 100
IDLE_SECONDS = 3600

# Facts are pinned so they survive after older messages leave the window.
END = r"(?=[.,!?;\n]|\s+(?:and|but|so|can|what|how|ug|og|at)\b|$)"
FACT_PATTERNS = {
    "name": rf"\b(?:my name is|please call me|ako si|ang ngalan nako(?: kay)?)\s+([^\W\d_][\w' -]{{1,59}}?){END}",
    "location": rf"\b(?:i live in|i am from|i'm from|taga[- ]|nakatira ako sa|nagpuyo ko sa)\s*([^\W\d_][\w' -]{{1,39}}?){END}",
    "role": r"\bi(?: am|'m) a(?:n)? (student|teacher|farmer|hiker|parent|barangay official)\b",
    "language": r"\b(?:answer|reply|respond|speak|tubag|sumagot)\b.{0,20}?\b(?:in|sa)\s+(english|cebuano|bisaya|tagalog|filipino)\b",
    "interest": rf"\b(?:i am interested in|i'm interested in|my favou?rite (?:animal|species) is)\s+(?:the\s+)?([^\W\d_][\w' -]{{1,39}}?){END}",
}


def extract_facts(text):
    """Return only facts the user stated in this message."""
    found = {}
    for key, pattern in FACT_PATTERNS.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            found[key] = match.group(1).strip()
    if re.search(r"\b(keep (it|your answers?|answers) short|short answers? (only|please))\b", text, re.IGNORECASE):
        found["answer_style"] = "short"
    return found


@dataclass
class Conversation:
    messages: list[dict] = field(default_factory=list)
    touched: float = field(default_factory=monotonic)
    lock: Lock = field(default_factory=Lock)
    facts: dict = field(default_factory=dict)
    recent_requests: list = field(default_factory=list)

    def remember(self, user, reply):
        self.messages.extend([
            {"role": "user", "content": user},
            {"role": "assistant", "content": reply[:1500]},
        ])
        # Keep the last few messages for follow-ups, plus the pinned facts.
        self.facts.update(extract_facts(user))
        del self.messages[:-HISTORY_MESSAGES]


sessions: dict[str, Conversation] = {}
sessions_lock = Lock()


def allow_request(conversation, *, limit=8, window=60):
    """Limit each session to protect the free-tier model quota."""
    now = monotonic()
    conversation.recent_requests[:] = [t for t in conversation.recent_requests if now - t < window]
    if len(conversation.recent_requests) >= limit:
        return False
    conversation.recent_requests.append(now)
    return True


def open_conversation(token, *, reset=False):
    with sessions_lock:
        now = monotonic()
        for expired in [key for key, chat in sessions.items() if now - chat.touched >= IDLE_SECONDS]:
            del sessions[expired]
        if reset:
            sessions.pop(token, None)
        elif token in sessions:
            sessions[token].touched = now
            return token, sessions[token]
        if len(sessions) >= MAX_SESSIONS:
            oldest = min(sessions, key=lambda key: sessions[key].touched)
            del sessions[oldest]
        token = token_urlsafe(32)
        sessions[token] = Conversation()
        return token, sessions[token]
