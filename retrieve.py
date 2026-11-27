"""Find the parts of the shop documents that a question needs, instead of sending all of them.

The documents are cut into sections (every '## ' heading starts a new one). Each section is scored against the
question with BM25, the standard keyword-search formula: a section scores higher when it contains the question's
words, more so for rare words, and less so for very long sections. The best few sections are sent to the model.
Keyword search only finds words that are really there: "smashed" does not find a section that says "damaged".
"""
import math
import re
from pathlib import Path

DOCS = Path(__file__).parent / "docs"
STOP = set("a an and are as at be but by can do does for from have how i if in is it me my of on or our so that the "
           "this to was what when where which who why will with you your yours we us".split())
TOP = 3              # sections sent with each question
MIN_SCORE = 1.0      # below this, no section is a real match


def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def sections():
    out = []
    for p in sorted(DOCS.glob("*.md")):
        title, current, lines = "", None, []
        for line in p.read_text().splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                if current is not None:
                    out.append({"doc": p.name, "title": f"{title}: {current}", "text": "\n".join(lines).strip()})
                current, lines = line[3:].strip(), []
            elif current is not None:
                lines.append(line)
        if current is not None:
            out.append({"doc": p.name, "title": f"{title}: {current}", "text": "\n".join(lines).strip()})
        elif title:
            out.append({"doc": p.name, "title": title, "text": p.read_text()})
    return out


SECTIONS = sections()


def search(question, top=TOP):
    """Return the best-scoring sections for the question (BM25, k1 = 1.5, b = 0.75)."""
    docs = [words(s["title"] + " " + s["text"]) for s in SECTIONS]
    avg = sum(len(d) for d in docs) / len(docs)
    q = set(words(question))
    scores = []
    for s, d in zip(SECTIONS, docs):
        score = 0.0
        for w in q:
            n = sum(1 for x in docs if w in x)
            if not n:
                continue
            tf = d.count(w)
            idf = math.log(1 + (len(docs) - n + 0.5) / (n + 0.5))
            score += idf * tf * 2.5 / (tf + 1.5 * (0.25 + 0.75 * len(d) / avg))
        scores.append((score, s))
    scores.sort(key=lambda x: -x[0])
    return [dict(s, score=round(sc, 2)) for sc, s in scores[:top] if sc >= MIN_SCORE]


# ---------------------------------------------------------------------------------------------- search by meaning
# Keyword search cannot know that "smashed" means "damaged". Here the language model reads the list of section titles
# and picks the sections whose meaning fits the question. It costs one extra (small) model call per question.
# (A dedicated embedding model is the usual tool for this; this lab uses no extra model.)
PICK_SYSTEM = """You choose which sections of a shop's documents can answer a customer question.
Reply with a JSON list of up to 3 section numbers, most useful first, and nothing else. Reply [] if no section fits."""


def pick(question):
    import json
    import model
    # The 32 product cards are listed as one line: keyword search already finds a product by its name or code, and
    # listing every card would make this call cost more than the answer itself.
    listing = "\n".join(f"{i}. {s['doc']} | {s['title']}" for i, s in enumerate(SECTIONS) if s["doc"] != "08-catalogue.md")
    listing += "\n" + "C. 08-catalogue.md | Product catalogue: one card per lamp (found by keyword search)"
    reply = model.ask(PICK_SYSTEM, [{"role": "user", "content": f"Sections:\n{listing}\n\nQuestion: {question}"}])
    try:
        numbers = [n for n in json.loads(reply.strip()) if isinstance(n, int)][:3]
    except (ValueError, TypeError):
        return []
    return [dict(SECTIONS[n], score="picked") for n in numbers if 0 <= n < len(SECTIONS)]


def search_both(question):
    """Sections picked by meaning first, then keyword matches, without duplicates (at most 4)."""
    out, seen = [], set()
    for s in pick(question) + search(question):
        key = (s["doc"], s["title"])
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out[:4]
