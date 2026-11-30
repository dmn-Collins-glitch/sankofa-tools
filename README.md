# Sankofa tools

Sankofa is an Akan principle: reach back, understand where you are, and move forward with intention. It's the philosophy behind all my work. This repo is ANKO, the accelerator where I put it into practice while I build toward applied AI engineering. It holds the tools I use to learn, practice and plan, built as I go and used every day.

## Try it

The Dashboard and Drill Engine run in the browser, with nothing to install:

- **Open the app:** https://dmn-collins-glitch.github.io/sankofa-tools/
- **Install it:** in Safari on a Mac, choose File, then Add to Dock. On an iPhone, tap Share, then Add to Home Screen. Once installed, it opens offline.

You'll start with an empty dashboard. Your data stays on your device and is never sent to this repo.

## What's here

**Dashboard** (`AaE_Dashboard.html`) is the daily view: study and practice sessions, progress through the Python curriculum, certification tracking, and a backup reminder.

**Drill Engine** (`AaE_Drill_Engine.html`) is Python practice. Drills run and are graded in the browser with Pyodide, so your code never leaves your device. It tracks weak concepts and brings them back for review. AI coaching is optional and uses your own Anthropic API key, which stays on your device.

**Plan** (`AaE_Plan.html`) is the milestone plan: phases, certifications, projects and the weekly protocol. It's here to read, as a record of how the work is sequenced.

**Claude Shell** (`claude_shell/`) is a Python command-line wrapper around the Claude API, built module by module as I learned the language.

**Weekly scan** (`snkf_protocol/`) is a structured weekly review of the AI ecosystem. Claude suggests what matters, and I review and decide before anything counts.

**Stock screener** (`Stock_Portfolio_Screener.html`) is the tool for a rules-based trading framework.

**Drill banks** (`drill_banks/`) hold the question sets the Drill Engine draws from.

## How it's built

- **Single-file tools.** Each tool is one HTML file. Open it and it works.
- **Local-first.** Data lives in your browser's storage, not on a server. Each tool can export and import a backup file.
- **Private by default.** No accounts, no tracking. API keys are entered once per device and never saved to files or backups.
- **Human in the loop.** Where AI is used, it suggests and a person decides. That principle runs through everything here.
- **Works offline.** Once installed, the Dashboard and Drill Engine open with no connection.

## Running it locally

Clone the repo, then from its folder:

```
python3 -m http.server 8000
```

Then open `http://localhost:8000/AaE_Dashboard.html`.

To move your data from a local copy to the hosted app, open `Sankofa_Transfer.html` on both and follow its three steps. Only Sankofa data moves, and the API key is left out on purpose.

## Status

This is a working practice space, not a finished product. Things change as I learn, and the commit history shows how it got here.
