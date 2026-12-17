"""
EvalKit v0: grade Claude Shell turns by hand.

Reads the session log that claude_shell.py's log_turn() writes, shows each
turn one at a time, and asks three pass/fail questions plus an optional note.
Each judgment is appended to judgments.jsonl as one JSON line.

    python evalkit.py grade <log file>     grade turns not graded yet
    python evalkit.py summary              pass rate per criterion, and notes
"""

import json
import os
import re
import sys
from datetime import datetime

# Saved next to this script, so it lands in the same place wherever you run it from.
JUDGMENTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "judgments.jsonl")

CRITERIA = {
    "answered": "Did it address what I actually asked?",
    "correct": "Is everything in it right, as far as I know or can check?",
    "right_size": "Is the length and format right for a terminal?",
}

# One logged line: [2026-12-15 03:55:20] You: some text
LINE = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\] (You|Claude|ERROR): ?(.*)$")


def parse_log(path):
    """Return (turns, error_count). A turn is a You line followed by a Claude line."""
    entries = []
    with open(path) as f:
        for raw in f:
            line = raw.rstrip("\n")
            match = LINE.match(line)
            if match:
                timestamp, speaker, text = match.groups()
                entries.append({"ts": timestamp, "speaker": speaker, "text": text})
            elif entries:
                # No timestamp: the reply above runs onto more than one line.
                entries[-1]["text"] += "\n" + line

    turns, errors = [], 0
    for i, entry in enumerate(entries):
        if entry["speaker"] == "ERROR":
            errors += 1
        elif entry["speaker"] == "You" and i + 1 < len(entries) and entries[i + 1]["speaker"] == "Claude":
            turns.append({"id": entry["ts"], "question": entry["text"], "answer": entries[i + 1]["text"]})
    return turns, errors


def load_judgments():
    """Return every judgment saved so far (an empty list if there are none)."""
    if not os.path.exists(JUDGMENTS):
        return []
    with open(JUDGMENTS) as f:
        return [json.loads(line) for line in f if line.strip()]


def ask_yes_no(question):
    """Keep asking until the answer is y, n or q. Returns True, False or None (quit)."""
    while True:
        answer = input(f"  {question} [y/n, q to stop] ").strip().lower()
        if answer in ("y", "n", "q"):
            return None if answer == "q" else answer == "y"


def grade(log_path):
    turns, errors = parse_log(log_path)
    done = {j["id"] for j in load_judgments()}
    todo = [t for t in turns if t["id"] not in done]
    print(f"{len(turns)} turns in the log, {len(todo)} not graded yet, {errors} errors (counted, not graded).")

    for number, turn in enumerate(todo, start=1):
        print(f"\n── {number} of {len(todo)} · {turn['id']} ──")
        print(f"You: {turn['question']}\n")
        print(f"Claude: {turn['answer']}\n")

        judgment = {"id": turn["id"]}
        for key, question in CRITERIA.items():
            result = ask_yes_no(question)
            if result is None:
                print("Stopped. Graded turns are saved; this one is not.")
                return
            judgment[key] = result
        judgment["note"] = input("  Note (Enter to skip): ").strip()
        judgment["graded_at"] = datetime.now().isoformat(timespec="seconds")

        # Save after every turn, so stopping halfway loses nothing.
        with open(JUDGMENTS, "a") as f:
            f.write(json.dumps(judgment) + "\n")
    print("\nAll turns graded.")


def summary():
    judgments = load_judgments()
    if not judgments:
        print("No judgments yet. Run: python evalkit.py grade <log file>")
        return
    print(f"{len(judgments)} turns graded.\n")
    for key, question in CRITERIA.items():
        passed = sum(1 for j in judgments if j[key])
        print(f"  {key:<11} {passed}/{len(judgments)} pass   ({question})")
    notes = [j for j in judgments if j["note"]]
    if notes:
        print("\nNotes:")
        for j in notes:
            print(f"  {j['id']}  {j['note']}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "grade":
        grade(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == "summary":
        summary()
    else:
        print(__doc__)
