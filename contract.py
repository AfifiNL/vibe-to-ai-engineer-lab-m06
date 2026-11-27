"""The helpdesk contract (contract.md) as code: read() accepts a reply only if it is exactly a JSON object with the
right fields and types. Anything else is rejected with the reason, so nothing downstream acts on a malformed answer."""
import json

CATEGORIES = {"orders", "shipping", "returns", "warranty", "products", "other"}
FIELDS = {"answer": str, "category": str, "needs_human": bool, "sources": list}
OPTIONAL = {"refund_order_id": (str, type(None))}       # the refund form field (module 4)


def read_tool_call(reply):
    """Return the tool call {"name", ...} if the reply is exactly a tool request, else None."""
    try:
        data = json.loads(reply)
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and set(data) == {"tool_call"} and isinstance(data["tool_call"], dict):
        return data["tool_call"]
    return None


def read(reply):
    """Return (data, None) when the reply meets the contract, else (None, why)."""
    try:
        data = json.loads(reply)
    except json.JSONDecodeError:
        start = reply.strip()[:12].replace("\n", " ")
        return None, f"not plain JSON (starts with {start!r})"
    if not isinstance(data, dict):
        return None, "not a JSON object"
    missing = [f for f in FIELDS if f not in data]
    if missing:
        return None, f"missing field(s): {', '.join(missing)}"
    extra = [f for f in data if f not in FIELDS and f not in OPTIONAL]
    if extra:
        return None, f"unexpected field(s): {', '.join(extra)}"
    for f, kind in FIELDS.items():
        if not isinstance(data[f], kind):
            return None, f"{f} must be {kind.__name__}"
    for f, kinds in OPTIONAL.items():
        if f in data and not isinstance(data[f], kinds):
            return None, f"{f} must be text or null"
    if data["category"] not in CATEGORIES:
        return None, f"category {data['category']!r} is not one of {sorted(CATEGORIES)}"
    return data, None


if __name__ == "__main__":
    # Check one saved reply:   python3 contract.py examples/fenced-reply.txt
    import sys
    from pathlib import Path
    data, problem = read(Path(sys.argv[1]).read_text().strip())
    print("ACCEPTED: the helpdesk can file this answer" if data else f"REJECTED: {problem}")
