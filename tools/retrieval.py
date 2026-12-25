"""Retrieve passages from knowledge/ with BM25 keyword ranking (no extra libraries).

Plain-English summary:
1. Every "## heading" in knowledge/*.md becomes one searchable passage.
2. A question is split into keywords (filler words like "the" are ignored).
3. Passages that share the most (and the rarest) keywords score highest (that is BM25).
4. If too few keywords match, we return nothing, so the bot says "I don't know" instead of guessing.
"""

import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parent.parent / "knowledge"
TOP_K = 4
MIN_COVERAGE = 0.30  # Share of the query's words a passage must contain.
# Too common here to show on their own that a passage is about the question.
GENERIC_TERMS = {"philippine", "law"}

STOPWORDS = set("""a about an and any are as at be been by can could did do does for from had has
have how i in into is it its me my of on or our please should so some tell than that the their them
there these they this to us was we were what when where which who why will with would you your
explain give information know more much many important difference between compare
define definition mean meaning example please tagalog cebuano effect effects left
properly still today""".split())

# Filipino/Bisaya filler words. Without this, "Ano ang deforestation?" finds nothing,
# because "ano" and "ang" count as unknown keywords and lower the match score.
STOPWORDS |= set("""ano ang ng sa mga ba po opo paano pano bakit saan kailan sino ay na ni
unsa unsay ngano asa kinsa ug kay nga mahalaga importante""".split())

# A small Filipino/Bisaya -> English keyword list. The AI model also translates the query
# (see the tool description in registry.py); this is a backup. Extend it as you test.
LOCAL_WORDS = {
    "kagubatan": "forest", "gubat": "forest", "kakahuyan": "forest", "lasang": "forest",
    "puno": "tree", "kahoy": "tree",
    "hayop": "wildlife", "mananap": "wildlife",
    "parusa": "penalties", "multa": "penalties", "silot": "penalties",
    "pagpatay": "killing",
    "ilegal": "illegal", "bawal": "illegal",
    "pagtatanim": "planting", "pagtanom": "planting", "pagtanim": "planting",
    "pagkakalbo": "deforestation", "pagkalbo": "deforestation",
    "espesye": "species", "uri": "species", "endemiko": "endemic",
    "nanganganib": "threatened", "sanhi": "causes", "dahilan": "causes", "hinungdan": "causes",
    "pilipinas": "philippines", "polinasyon": "pollination",
    "bakawan": "mangrove", "bakawan": "mangrove", "bakawan": "mangrove",
    "bahura": "reef", "korales": "coral", "lupa": "soil", "pagguho": "erosion",
    "sunog": "fire", "pangangaso": "hunting", "kalakalan": "trade",
    "kabundukan": "mountain", "kabundukan": "mountain", "katutubong": "indigenous",
    "pagkawala": "loss", "pagkasira": "degradation", "pagpapanumbalik": "restoration",
    "pagtitipid": "sustainable", "kalikasan": "nature", "kapaligiran": "environment",
    "pag-aalaga": "conservation", "proteksyon": "protection", "pagprotekta": "protection",
    "pagputol": "logging", "pagtatapon": "waste", "basura": "waste", "pagmamalasakit": "conservation",
    "pagmimina": "mining", "katutubo": "indigenous", "tirahan": "habitat",
}


def tokenize(text):
    words = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        word = LOCAL_WORDS.get(word, word)  # Filipino/Bisaya word -> English word
        if word in STOPWORDS:
            continue
        # Light stemming so "forests" matches "forest" and "species" stays stable.
        if word.endswith("ies") and len(word) > 4 and word != "species":
            word = word[:-3] + "y"
        elif word.endswith("s") and len(word) > 3 and not word.endswith("ss") and word != "species":
            word = word[:-1]
        words.append(word)
    return words


@lru_cache(maxsize=1)
def load_passages():
    """One passage per '## ' heading; each keeps its source label and link."""
    passages = []
    for path in sorted(KNOWLEDGE.glob("*.md")):
        for block in re.split(r"(?m)^## ", path.read_text(encoding="utf-8"))[1:]:
            title, source_line, body = block.strip().split("\n", 2)
            source, url = source_line.removeprefix("Source: ").rsplit(" | ", 1)
            text = " ".join(body.split())
            passages.append({
                "title": title, "source": source, "url": url, "text": text,
                # Title words are counted twice because they describe the topic.
                "tokens": Counter(tokenize(f"{title} {title} {text}")),
            })
    return passages


SYNONYMS = {
    "forest": {"woodland", "trees", "tree"}, "deforestation": {"forestloss", "forest", "logging"},
    "biodiversity": {"wildlife", "species", "ecosystem"}, "habitat": {"ecosystem", "home"},
    "mangrove": {"wetland", "coastal", "forest"}, "degradation": {"damage", "decline"},
    "conservation": {"protection", "preservation", "restore", "biodiversity"}, "erosion": {"soil", "land"},
    "mangrove": {"wetland", "coastal", "forest", "habitat"}, "coral": {"reef", "marine", "biodiversity"},
    "mountain": {"forest", "ecosystem", "habitat"}, "invasive": {"alien", "species", "ecosystem"},
    "restoration": {"reforestation", "rehabilitation", "forest"}, "species": {"wildlife", "animal", "plant"},
}

def expand_terms(terms):
    expanded = set(terms)
    for term in list(terms):
        expanded.update(SYNONYMS.get(term, set()))
    return expanded

def search(query):
    """Return up to TOP_K relevant passages, or an empty list."""
    passages = load_passages()
    original_terms = set(tokenize(query))
    terms = expand_terms(original_terms)
    if not terms or not passages:
        return []
    total = len(passages)
    average = sum(sum(p["tokens"].values()) for p in passages) / total
    idf = {}
    for term in terms:
        found = sum(1 for p in passages if term in p["tokens"])
        idf[term] = math.log(1 + (total - found + 0.5) / (found + 0.5))
    scored = []
    generic_sdg15_question = bool(
        re.search(r"\b(?:sdg|goal)\s*15\b", query, re.IGNORECASE)
        and not re.search(r"\b(?:target|targets|indicator|indicators|15\.[0-9a-c])\b", query, re.IGNORECASE)
    )
    for passage in passages:
        tokens = passage["tokens"]
        matched = [term for term in terms if term in tokens]
        specific = terms - GENERIC_TERMS
        if specific and not specific & set(tokens):
            continue
        if not matched or sum(1 for t in original_terms if t in tokens) / max(1, len(original_terms)) < MIN_COVERAGE:
            continue
        length = sum(tokens.values())
        score = sum(
            idf[t] * tokens[t] * 2.5 / (tokens[t] + 1.5 * (0.25 + 0.75 * length / average))
            for t in matched
        )
        # A broad "what is SDG 15?" question asks for the goal overview,
        # not the more detailed target/indicator reference. This small,
        # intent-based boost makes the overview rank first without changing
        # explicit target or indicator searches.
        if generic_sdg15_question and passage["title"].casefold() == "what sdg 15 life on land is about":
            score += 1.0
        scored.append((score, passage))
    scored.sort(key=lambda item: item[0], reverse=True)
    best = scored[0][0] if scored else 0
    return [
        {key: passage[key] for key in ("title", "source", "url", "text")}
        for score, passage in scored[:TOP_K] if score >= best * 0.5
    ]
