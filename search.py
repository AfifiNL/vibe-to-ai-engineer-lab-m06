"""Show which document sections the assistant would send for a question:   python search.py "My lamp arrived smashed."

Prints the keyword matches (BM25 scores) and, when the project has it, the sections the model picks by meaning.
"""
import sys

import retrieve

question = " ".join(sys.argv[1:]) or "Do you deliver to Switzerland?"
print(f"Question: {question}\n")
found = retrieve.search(question)
print("By keyword:")
for s in found:
    print(f"  {s['score']:>6}  {s['doc']:22} {s['title']}")
if not found:
    print("  (no section matches the question's words)")
if hasattr(retrieve, "pick"):
    print("\nBy meaning (the model reads the section titles):")
    for s in retrieve.pick(question):
        print(f"          {s['doc']:22} {s['title']}")
