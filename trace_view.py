"""Offline demonstration of both historical labeling schemes, with stricter input and size checks."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def transcript_records(hdir: Path):
    path = Path(hdir) / "transcript.jsonl"
    with path.open(encoding="utf-8") as log:
        for number, line in enumerate(log, 1):
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid transcript at line {number}") from exc
            if not isinstance(rec, dict) or not rec.get("type"):
                raise ValueError(f"Invalid transcript record at line {number}")
            yield rec
        if not log.tell():
            raise ValueError("Empty transcript")


def content_blocks(rec) -> list[dict]:
    """System records can have plain text in place of a message object."""
    msg = rec.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def fit_lines(header, lines, limit):
    """Preserve the attribution key and complete calls at both ends. Never clip silently."""
    prefix = "\n".join(header) + "\n" if header else ""
    content = "\n".join(lines) or "(no tool calls)"
    if len(prefix) + len(content) <= limit:
        return prefix + content
    marker = "[... middle of trace omitted ...]"
    budget = limit - len(prefix) - len(marker)
    if len(lines) < 3 or len(lines[0]) + len(lines[-1]) + 2 > budget:
        raise ValueError("Limit too small to keep the attribution key and both ends of the trace")
    left, right = 1, len(lines) - 1
    front, back = len(lines[0]) + 1, len(lines[-1]) + 1
    while left < right:
        take_front = front <= back
        size = 1 + len(lines[left if take_front else right - 1])
        if front + back + size > budget:
            break
        if take_front:
            front += size
            left += 1
        else:
            back += size
            right -= 1
    return prefix + "\n".join([*lines[:left], marker, *lines[right:]])


def call_gist(c: dict, results: dict, with_result: bool = True) -> str:
    """One call's line after its label: tool, the gist of its input, and the tail of its result."""
    name, inp = c.get("name", "?"), c.get("input") or {}
    if c.get("projected"):
        return name + (" -> [omitted]" if with_result else "")
    if name == "Bash":
        gist = str(inp.get("command", ""))[:300]
    elif "file_path" in inp:
        gist = str(inp["file_path"])
    elif name in ("Glob", "Grep"):
        gist = f"{inp.get('pattern', '')} {inp.get('path', '')}".strip()
    elif name in ("Task", "Agent"):
        gist = (
            f"{inp.get('subagent_type', '')} {inp.get('description', '')}: {str(inp.get('prompt', ''))[:150]}"
        )
    else:
        gist = json.dumps(inp)[:200]
    return f"{name}: {' '.join(gist.split())}" + (result_tail(c.get("id"), results) if with_result else "")


def result_tail(call_id, results: dict) -> str:
    err, out = results.get(call_id, (False, ""))
    out = " ".join(out.split())[-160:]
    return (" [ERROR]" if err else "") + (f" -> {out}" if out else "")


def worker_letter(n: int) -> str:
    """A, B, ..., Z, AA, AB, ..."""
    out = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def tool_calls(hdir: Path, limit: int = 60000, *, flat=False) -> str:
    return render(transcript_records(hdir), limit, flat=flat)


def render(records, limit=60000, *, flat=False) -> str:
    """Render calls in order, with optional worker labels.

    A parent_tool_use_id links a worker action to the call that launched it.
    Keep each worker’s numbering separate and indent nested workers.
    The flat view reproduces the original list for comparison.
    """
    results, events = {}, []  # events: ("call", block, parent) or ("result", tool-use id)
    for rec in records:
        for block in content_blocks(rec):
            if rec.get("type") == "assistant" and block.get("type") == "tool_use":
                events.append(("call", block, rec.get("parent_tool_use_id")))
            elif rec.get("type") == "user" and block.get("type") == "tool_result":
                text = block.get("content")
                if isinstance(text, list):
                    text = " ".join(str(x.get("text", "")) for x in text if isinstance(x, dict))
                results[block.get("tool_use_id")] = (bool(block.get("is_error")), str(text or ""))
                events.append(("result", block.get("tool_use_id"), None))
    calls = [(e[1], e[2]) for e in events if e[0] == "call"]
    parents = {parent for _, parent in calls if parent}
    header, lines = [], []
    if flat or not parents:
        lines = [f"{i}. {call_gist(c, results)}" for i, (c, _) in enumerate(calls, 1)]
    else:
        # A call that started a worker shows its result where the result arrives (when the worker is
        # done, for a worker in the foreground), not on the call's own line before the worker's calls.
        label: dict = {}  # tool-use id -> its label ("7", "A3")
        indent_of: dict = {}
        letter: dict = {}  # parent tool-use id -> worker letter
        counts: dict = {}  # worker letter -> calls so far
        shown: set = set()
        lead_no = 0
        for kind, item, parent in events:
            if kind == "result":
                if item in parents and item in label and item not in shown:
                    shown.add(item)
                    tail = result_tail(item, results)
                    lines.append(
                        f"{indent_of[item]}{label[item]} returned{tail.replace(' -> ', ': ', 1) or ''}"
                    )
                continue
            c = item
            if not parent:
                lead_no += 1
                lab, indent = str(lead_no), ""
            else:
                if parent not in letter:
                    letter[parent] = worker_letter(len(letter))
                    started = label.get(parent)
                    header.append(
                        f"- Worker {letter[parent]}: started by "
                        + (f"call {started}" if started else "a call not in this list")
                        + f"; its calls are {letter[parent]}1, {letter[parent]}2, ..."
                    )
                w = letter[parent]
                counts[w] = counts.get(w, 0) + 1
                lab, indent = f"{w}{counts[w]}", indent_of.get(parent, "") + "   "
            if c.get("id"):
                label[c["id"]], indent_of[c["id"]] = lab, indent
            lines.append(f"{indent}{lab}. {call_gist(c, results, with_result=c.get('id') not in parents)}")
        header = [
            "Calls numbered 1, 2, 3, ... are the developer's own. Lines marked with a letter (A1, A2, ...) are",
            "calls made by a worker, a helper agent the developer started, not by the developer itself. What a",
            "worker did is part of the developer's work, but a claim that the developer did or checked something",
            "itself is shown only by its own numbered calls.",
            *header,
            "",
        ]
    return fit_lines(header, lines, limit)


def projected_calls():
    """Rebuild call structure only. No file names, arguments, results or model text are stored."""
    events = json.loads((ROOT / "data/hono-events.json").read_text(encoding="utf-8"))
    records = []
    open_calls = {}
    seen = set()
    for event in events:
        if set(event) == {"returned"}:
            ident = event["returned"]
            if ident not in open_calls or ident in open_calls.values():
                raise ValueError("Unmatched or premature return")
            del open_calls[ident]
            block = {"type": "tool_result", "tool_use_id": ident, "content": "[omitted]"}
            records.append({"type": "user", "message": {"content": [block]}})
            continue
        if set(event) != {"call", "parent", "tool"} or event["tool"] not in {
            "Agent",
            "Edit",
            "Read",
            "Write",
            "Bash",
            "Grep",
            "Skill",
        }:
            raise ValueError("Invalid structural event")
        ident, parent = event["call"], event["parent"]
        if ident != len(seen) + 1 or (parent is not None and parent not in open_calls):
            raise ValueError("Invalid sequence number or worker parent")
        open_calls[ident] = parent
        seen.add(ident)
        block = {"type": "tool_use", "name": event["tool"], "id": ident, "projected": True}
        records.append({"type": "assistant", "parent_tool_use_id": parent, "message": {"content": [block]}})
    if open_calls or len(seen) != 32:
        raise ValueError("Incomplete Hono trace")
    return render(records, flat=True), render(records)


def demo():
    print("Example 1 · Who ran the tests? (fictional log)")
    print("\nFlat list")
    print(tool_calls(ROOT / "examples", flat=True))
    print("\nWorker labels")
    labeled = tool_calls(ROOT / "examples")
    print(labeled.split("\n\n")[-1])
    print("\nA2 is the worker’s second action. The lead inspected the changes with git diff.")

    before, after = projected_calls()
    print("\nExample 2 · Hono task 2, attempt 1 (recorded order, contents removed)")
    print("\nFlat list · selected calls")
    print("\n".join(line for line in before.splitlines() if line.startswith(("7.", "20.", "24."))))
    print("\nWorker labels · same calls and the worker’s return")
    for line in after.splitlines():
        if line.startswith(("7.", "   A13.", "7 returned", "8.")):
            print(line)
    print("\nCall 7 started worker A. Call 20 belonged to that worker, so it appears as A13.")


if __name__ == "__main__":
    demo()
