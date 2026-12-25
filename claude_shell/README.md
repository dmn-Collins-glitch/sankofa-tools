# Claude Shell v1.0

Chat with Claude in the terminal.

I built this to learn Python from the ground up, through the language AI is built in, while building a real AI tool along the way.

## Setup

Set up the virtual environment from the main README, then create `claude_shell/.env` with your key:

```
ANTHROPIC_API_KEY=your-key-here
```

## Run

From the `sankofa-tools` folder:

```
python3 claude_shell/claude_shell.py
```

Type `quit` to exit.

## Flags

- `--system "Answer in plain text"` sets the system prompt.
- `--export session_history_today.json` saves the session as JSON when you quit.
- `--no-stream` prints the reply all at once.
- `--help` lists the flags.

Each turn is also added to `session_log.txt` in the folder you run it from.
