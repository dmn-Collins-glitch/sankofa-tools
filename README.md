# Sankofa tools

Sankofa is an Akan principle: reach back, understand where you are, and move forward with intention. It's the philosophy behind all my work. This repo is ANKO, the accelerator where I put it into practice while I build toward applied AI engineering. It holds the tools I use to learn, practice and plan, built as I go and used every day.

## Try it

The tools run in the browser, with nothing to install:

- **Open the app:** https://dmn-collins-glitch.github.io/sankofa-tools/ (it opens on the ANKO Hub)
- **Install it:** in Safari on a Mac, choose File, then Add to Dock. On an iPhone, tap Share, then Add to Home Screen. Once installed, it opens offline.

You'll start empty. Your data stays on your device and is never sent to this repo.

## What's here

**ANKO Hub** (`ANKO_Hub.html`) is the daily page. It shows the live threads and the one next step on each, laid out as a trail for the season, plus a short log of where I've been. There are no due dates and no streaks. The hub is read-only: it shows a private threads file that lives outside this repo, so nothing personal is here. That file is the single source of truth. A Claude chat updates it when I close a session, and I load the new copy on each device.

**Practice** (`ANKO_Practice.html`) is going back to code I've already built and closed, with the source shut. Items come only from my own code and open as each chunk is done on the hub trail. There are three levels (recognize, use, fix), and only recognize gates moving on.

**Claude Shell** (`claude_shell/`) is a Python command-line wrapper around the Claude API. I built it chunk by chunk, breaking it on purpose and explaining it back, then read it through and explained it in my own words.

**EvalKit** (`evalkit/`) is v0 of the human-judgment layer: I grade my own Claude Shell turns by hand. `python evalkit/evalkit.py grade <log file>` shows each logged turn and asks four pass/fail questions (did it answer what I asked, is it correct, does it fit the terminal window, does it read clean there with no raw markdown) plus an optional note. When a question is added, turns graded before it come back up and only the new question is asked. `python evalkit/evalkit.py summary` gives the pass rate for each one and lists the notes. Standard library only. My real log and my judgments stay on my machine and are gitignored; `evalkit/sample_log.txt` is made-up data to try it on.

**Sunday scan** (`snkf_protocol/`) runs once a week before planning. It's the next file I'm reading the same way. Claude searches a few sources, each tied to a live thread, and says whether anything changes that thread's next action. I accept or override every call before it counts.

**Combine devices** (`Sankofa_Transfer.html`) carries practice results and threads from one device to another in a single file. Loading it combines both devices instead of replacing one: anything passed on either stays passed, and the newer threads win. The API key is left out on purpose.

**Preflight** (`preflight.sh`) is a read-only hygiene check to run before an editing session.

### Frozen v1

These stay as a record and a template. They still work, but they don't change:

- **Plan** (`AaE_Plan.html`): the v1 milestone plan, kept public as a template for career changers.
- **Dashboard** (`AaE_Dashboard.html`): the v1 daily view, with a link to the hub.
- **Drill Engine** (`AaE_Drill_Engine.html`) and **drill banks** (`drill_banks/`): v1 Python drills, graded in the browser with Pyodide. Practice replaced it and shares its saved progress.

## How it's built

- **Single-file tools.** Each tool is one HTML file. Open it and it works.
- **Local-first.** Data lives in your browser's storage, not on a server. Each tool can export and import a backup file.
- **Private by default.** No accounts, no tracking. API keys are entered once per device and never saved to files or backups.
- **Human in the loop.** Where AI is used, it suggests and a person decides. That principle runs through everything here.
- **Works offline.** Once installed, the hub, Practice and the v1 tools open with no connection.

## Running it locally

Clone the repo, then from its folder:

```
python3 -m http.server 8000
```

Then open `http://localhost:8000/ANKO_Hub.html`.

The Python tools (Claude Shell, EvalKit, the Sunday scan) run in a virtual environment:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

After that, `source .venv/bin/activate` is all a new terminal needs. VS Code does it for you once `.venv` is picked as the interpreter.

To move your data from a local copy to the hosted app, open `Sankofa_Transfer.html` on both and follow its two steps. Only Sankofa data moves, and the API key is left out on purpose.

## Status

This is a working practice space, not a finished product. Things change as I learn, and the commit history shows how it got here.
