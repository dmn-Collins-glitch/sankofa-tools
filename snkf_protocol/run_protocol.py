"""
run_protocol.py — ANKO
SNKF Protocol Runner v0.3 (v2: the Sunday scan)

One pass on Sunday, before planning. Claude searches a few sources, each tied to
a live thread, and says whether anything from the past week changes that
thread's next action. You accept or override every suggestion before it counts.

Usage:
    python3 run_protocol.py                    # run the Sunday scan
    python3 run_protocol.py --threads PATH     # use a specific threads file

If a threads file is found (by default ~/dev/projects/anko-v2/anko-v2-threads.json),
each thread's current next action is shown and given to Claude, so it can judge
whether the news touches it. Without the file the scan still runs.

v0.1 — no API calls, pure CLI workflow
v0.2 — AI-assist layer: ClaudeShell.ask_with_search() fetches + summarizes
       each weekly checkpoint, suggests a signal, human reviews/overrides
v0.3 — v2: one Sunday scan tied to live threads; the output answers "does this
       change a next action?" The monthly review, minutes and the Dashboard
       log entry are gone (Sunday planning and the v2 plan do that job).
       A blank answer or a missing signal goes to you, never to "none".
"""

import sys
import os
import json
import datetime
import textwrap

# claude_shell.py lives in a sibling directory: sankofa-tools/claude_shell/
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "claude_shell"))
from claude_shell import ClaudeShell


# ── Config ────────────────────────────────────────────────

DEFAULT_THREADS_FILE = os.path.expanduser("~/dev/projects/anko-v2/anko-v2-threads.json")

# What a signal means in v2: it is about next actions, not about minutes or weeks.
SIGNAL_LEVELS = {
    "r": ("red",    "Changes a next action now"),
    "y": ("yellow", "Raise it at Sunday planning"),
    "g": ("green",  "Good to know, nothing changes"),
    "n": ("none",   "Nothing new"),
}
SIGNAL_PRIORITY = ["n", "g", "y", "r"]  # highest index wins

# Each source serves a live thread. "thread" must match a thread name in the
# threads file for its next action to show; otherwise the source still runs.
CHECKPOINTS = [
    {
        "thread": "AI + AWS spine",
        "label": "Anthropic API, SDK and models",
        "hint": "anthropic.com/news and the API release notes: model releases or retirements, "
                "SDK changes, tool changes (web search, streaming) that affect a Python CLI on the API",
    },
    {
        "thread": "AWS SAA",
        "label": "AWS AI/ML and SAA-C03",
        "hint": "aws.amazon.com/new (Bedrock, AI/ML) and any SAA-C03 exam or Skill Builder changes",
    },
    {
        "thread": "Security+ audit",
        "label": "CompTIA Security+",
        "hint": "CompTIA Security+ SY0-701/SY0-801 exam versions, retirement dates, objective changes, "
                "and Professor Messer course updates",
    },
    {
        "thread": None,
        "label": "Simon Willison's blog",
        "hint": "simonwillison.net: the one general source, for what's shifting in applied LLM work, "
                "evals and agents",
    },
]

SCAN_SYSTEM_PROMPT = (
    "You are running a weekly scan for a self-taught applied AI builder heading "
    "toward freelance work, with human-in-the-loop systems and evaluation "
    "engineering as the through-line. Each request names one source and, when "
    "known, one live thread and its current next action. Find genuinely new "
    "developments from roughly the past 7 days and skip anything older or "
    "generic. Summarize in 2-4 short sentences. Then say in one sentence "
    "whether any of it changes the thread's next action, and how. Do not "
    "invent urgency: most weeks most sources change nothing. Classify with "
    "r=changes a next action now, y=worth raising at Sunday planning, "
    "g=good to know but changes nothing, n=nothing new. End with exactly one "
    "line in this format: 'SIGNAL: <code>' using one of r, y, g, n."
)


# ── Threads file ──────────────────────────────────────────

def load_threads(path):
    """
    Return {thread name: next action} from the hub's threads file, or {} if
    the file is missing or unreadable. The file is private and stays on the
    Mac; this only reads it.
    """
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    threads = data.get("v15_hub", data).get("threads", [])
    return {t.get("name"): t.get("next", "") for t in threads if t.get("name")}


def build_query(checkpoint, next_action):
    """Turn a checkpoint (and its thread's next action, if known) into a search request."""
    lines = [f"Source: {checkpoint['label']}. {checkpoint['hint']}."]
    if checkpoint["thread"]:
        lines.append(f"Thread: {checkpoint['thread']}.")
        if next_action:
            lines.append(f"Its current next action: {next_action}")
    lines.append("Focus on the most recent developments from the last week.")
    return "\n".join(lines)


def parse_signal(text):
    """
    Extract the trailing 'SIGNAL: <code>' line the AI is instructed to
    include. Tolerant of markdown emphasis (**SIGNAL: g**) and full words
    (SIGNAL: green): takes the first character of whatever follows the
    colon. Returns (code, display_text) with the signal line stripped out
    of display_text so it isn't shown twice. code is None when there is no
    usable signal line, so the caller asks you instead of guessing.
    """
    code = None
    cleaned_lines = []
    for line in text.strip().split("\n"):
        stripped = line.strip().strip("*").strip()
        if stripped.upper().startswith("SIGNAL:"):
            raw = stripped.split(":", 1)[1].strip().lower()
            if raw and raw[0] in SIGNAL_LEVELS:
                code = raw[0]
            continue  # drop this line from what gets displayed
        cleaned_lines.append(line)
    return code, "\n".join(cleaned_lines).strip()


# ── Utilities ─────────────────────────────────────────────

def hr(char="─", width=50):
    print(char * width)

def today():
    return datetime.date.today().strftime("%Y-%m-%d")

def prompt(label):
    """Prompt for input. Returns stripped string or empty string."""
    try:
        return input(f"  {label}: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\n\nAborted.")
        sys.exit(0)

def ask_signal():
    """Ask for a signal level, return its code."""
    print()
    print("  Signal:")
    for code, (label, desc) in SIGNAL_LEVELS.items():
        print(f"    [{code}] {label:8s} {desc}")
    while True:
        choice = prompt("Your signal (r/y/g/n)").lower()
        if choice in SIGNAL_LEVELS:
            return choice
        print("  Enter r, y, g or n.")


# ── Sunday scan ───────────────────────────────────────────

def run_scan(threads_path):
    threads = load_threads(threads_path)

    hr("═")
    print("  SNKF PROTOCOL — Sunday scan (v0.3)")
    print(f"  {today()}")
    if threads:
        print(f"  Threads: {threads_path}")
    else:
        print("  No threads file found; next actions won't be shown.")
    hr("═")

    shell = ClaudeShell(system_prompt=SCAN_SYSTEM_PROMPT)
    results = []

    for i, cp in enumerate(CHECKPOINTS, 1):
        next_action = threads.get(cp["thread"], "") if cp["thread"] else ""
        print()
        hr()
        print(f"  [{i}/{len(CHECKPOINTS)}] {cp['label']}")
        if cp["thread"]:
            print(f"  Thread: {cp['thread']}")
            if next_action:
                print(f"  Next:   {next_action}")
        hr()
        print("  Searching...")

        summary, citations, error = shell.ask_with_search(build_query(cp, next_action))
        if not error and not (summary or "").strip():
            # A blank answer is not a judgment. Send it to manual entry
            # instead of letting it pass as "nothing new".
            error = f"empty answer ({len(citations)} source(s) came back, but no text)"

        if error:
            # Degrade gracefully: manual entry for just this source.
            print(f"  [Search failed: {error}]")
            note = prompt("Falling back to manual entry. What did you find? (Enter to skip)")
            if not note:
                continue
            results.append({"cp": cp, "note": note, "code": ask_signal(), "sources": []})
            continue

        code, display_text = parse_signal(summary)
        print()
        print(textwrap.indent(display_text, "  "))
        if citations:
            print()
            print("  Sources:")
            for c in citations[:5]:
                print(f"    - {c['title']}: {c['url']}")

        if code is None:
            print()
            print("  Claude gave no signal, so it's your call.")
            final_code = ask_signal()
        else:
            label, desc = SIGNAL_LEVELS[code]
            print()
            print(f"  Claude suggests: {label.upper()} ({desc})")
            override = prompt("Enter to accept, or type r/y/g/n to override").lower()
            final_code = override if override in SIGNAL_LEVELS else code

        extra = prompt("Your note (Enter to skip)")
        note = display_text if not extra else f"{display_text}\nYour note: {extra}"
        results.append({"cp": cp, "note": note, "code": final_code, "sources": citations[:5]})

    _print_planning_notes(results)


def _print_planning_notes(results):
    """Print what Sunday planning needs: what changes a next action, then the rest."""
    def by(codes):
        return [r for r in results if r["code"] in codes]

    print()
    hr("═")
    print(f"  FOR SUNDAY PLANNING — {today()}")
    hr("═")

    act = by({"r"})
    raise_ = by({"y"})
    if not act and not raise_:
        print("  Nothing changes a next action this week.")
    for title, group in (("Changes a next action", act), ("Raise at planning", raise_)):
        if group:
            print(f"  {title}:")
            for r in group:
                where = r["cp"]["thread"] or r["cp"]["label"]
                print(f"    • {where}:")
                print(textwrap.indent(r["note"], "      "))
                for c in r["sources"]:
                    print(f"        {c['url']}")
            print()

    quiet = by({"g", "n"})
    if quiet:
        print("  Nothing to act on: " + ", ".join(r["cp"]["label"] for r in quiet))
    hr("═")
    print()


# ── Entry point ───────────────────────────────────────────

def main():
    args = sys.argv[1:]
    if "--review" in args:
        print("  The monthly review was retired in v0.3. Sunday planning reads the v2 plan instead.")
        sys.exit(0)

    threads_path = DEFAULT_THREADS_FILE
    if "--threads" in args:
        i = args.index("--threads")
        if i + 1 >= len(args):
            print("  --threads needs a path.")
            sys.exit(1)
        threads_path = os.path.expanduser(args[i + 1])

    run_scan(threads_path)


if __name__ == "__main__":
    main()
