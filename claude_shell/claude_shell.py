"""
claude_shell.py — Sankofa Tools
Claude Shell v0.5 (skeleton toward v1.0)

Build log:
  v0.1 — M2: functions, basic API call, terminal loop
  v0.2 — M3+M4: conversation history (list of dicts), .env loading, session log
  v0.3 — M5: error handling around client.messages.create(), (text, error) contract
  v0.4 — M6: ClaudeShell class — ask(), ask_with_search(), log_turn()
  v0.5 — M7 skeleton: ask_stream(), export_json(), parse_args() are stubs to fill in.
         The file runs as-is; nothing new is wired into run() until you swap it in.
  v1.0 — streaming + configurable system prompt + JSON export + README
"""

import argparse
import json
import os
from datetime import datetime

import anthropic
from dotenv import load_dotenv  # pip install python-dotenv

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
)

SESSION_LOG = "session_log.txt"
MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")


def get_client():
    """Return an authenticated Anthropic client."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not found. Check your .env file.")
    return anthropic.Anthropic(api_key=api_key)


class ClaudeShell:
    def __init__(self, system_prompt=None, log_path=SESSION_LOG):
        self.client = get_client()
        self.history = []
        self.system_prompt = system_prompt
        self.log_path = log_path

    def _build_kwargs(self):
        kwargs = {
            "model": MODEL,
            "max_tokens": 4096,
            "messages": self.history,
        }
        if self.system_prompt:
            kwargs["system"] = self.system_prompt
        return kwargs

    def ask(self, user_input):
        """
        Send a plain conversational turn. Appends to self.history.

        Returns:
            (response_text, error_message) tuple.
            On success: (text, None). On API failure: (None, error string).
        """
        self.history.append({"role": "user", "content": user_input})
        kwargs = self._build_kwargs()
        try:
            response = self.client.messages.create(**kwargs)
        except anthropic.APIError as e:
            self.history.pop()
            return None, str(e)
        if response.stop_reason == "max_tokens":
            self.history.pop()
            return None, "Response cut off: hit max_tokens before finishing."
        response_text = "".join(b.text for b in response.content if b.type == "text")
        self.history.append({"role": "assistant", "content": response_text})
        return response_text, None

    def ask_with_search(self, query):
        """
        Send a turn with the web_search tool enabled. Appends to self.history
        like ask() does. Used by snkf_protocol/run_protocol.py.

        Returns:
            (summary_text, citations, error_message) tuple.
        """
        self.history.append({"role": "user", "content": query})

        kwargs = {
            "model": MODEL,
            "max_tokens": 1024,
            "messages": self.history,
            "tools": [{"type": "web_search_20250305", "name": "web_search"}],
        }
        if self.system_prompt:
            kwargs["system"] = self.system_prompt

        try:
            response = self.client.messages.create(**kwargs)
        except anthropic.APIError as e:
            self.history.pop()
            return None, [], str(e)

        if response.stop_reason == "max_tokens":
            self.history.pop()
            return None, [], "Response cut off: hit max_tokens before finishing."
        text_parts = []
        citations = []
        seen_urls = set()

        for block in response.content:
            block_type = getattr(block, "type", None)
            if block_type == "text":
                text_parts.append(block.text)
                for c in getattr(block, "citations", None) or []:
                    url = getattr(c, "url", None)
                    if url and url not in seen_urls:
                        seen_urls.add(url)
                        citations.append(
                            {
                                "title": getattr(c, "title", url),
                                "url": url,
                            }
                        )
            elif block_type == "web_search_tool_result":
                for result in getattr(block, "content", None) or []:
                    url = getattr(result, "url", None)
                    if url and url not in seen_urls:
                        seen_urls.add(url)
                        citations.append(
                            {
                                "title": getattr(result, "title", url),
                                "url": url,
                            }
                        )

        summary_text = "".join(text_parts)
        self.history.append({"role": "assistant", "content": summary_text})
        return summary_text, citations, None

    def log_turn(self, user_input, response_text=None, error=None):
        """Append one turn to the session log. Best-effort: never crashes the shell."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(self.log_path, "a") as f:
                if error:
                    f.write(f"[{timestamp}] ERROR: {error}\n")
                else:
                    f.write(f"[{timestamp}] You: {user_input}\n")
                    f.write(f"[{timestamp}] Claude: {response_text}\n")
        except OSError as e:
            print(f"[Warning: could not write to session log — {e}]")

    def ask_stream(self, user_input):
        """
        Send user_input to Claude and stream the reply as it arrives. Returns the full text, and None, or None and an error message if the API call fails, and rolls back the user turn.
        """
        self.history.append({"role": "user", "content": user_input})
        kwargs = self._build_kwargs()
        chunks = []
        try:
            with self.client.messages.stream(**kwargs) as stream:
                for text in stream.text_stream:
                    print(text, end="", flush=True)
                    chunks.append(text)
                final = stream.get_final_message()
        except anthropic.APIError as e:
            self.history.pop()  # roll back the user turn
            return None, str(e)
        if final.stop_reason == "max_tokens":
            self.history.pop()
            return None, "Response cut off: hit max_tokens before finishing."
        full_text = "".join(chunks)
        print()
        self.history.append({"role": "assistant", "content": full_text})
        return full_text, None

    def export_json(self, path):
        """
        Write the session to a JSON file. Returns True if it saves, False if not.
        """

        data = {
            "exported": datetime.now().isoformat(),
            "model": MODEL,
            "system_prompt": self.system_prompt,
            "messages": self.history,
        }
        try:
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
        except OSError as e:
            print(f"[Warning: could not export session — {e}]")
            return False
        return True


def parse_args():
    """
    Read the command-line flags, such as --system, and return them for run() to use.
    """
    parser = argparse.ArgumentParser(description="chat with Claude in the terminal")
    parser.add_argument("--system", default=None, help="system prompt text")
    parser.add_argument(
        "--export", default=None, help="path to save the session as JSON"
    )
    parser.add_argument(
        "--no-stream", action="store_true", help="print the reply all at once"
    )
    return parser.parse_args()


def print_response(text):
    """Format and print Claude's response (non-streaming path)."""
    print(f"\nClaude: {text}\n")


# ── Main loop ──


def run():
    print("── Claude Shell v0.5 ──────────────────────────")
    print("Type your message. 'quit' or Ctrl+C to exit.")
    print("───────────────────────────────────────────────\n")

    args = parse_args()
    shell = ClaudeShell(system_prompt=args.system)

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            print("Exiting.")
            break
        if args.no_stream:
            response, error = shell.ask(user_input)
            if not error:
                print_response(response)
        else:
            print("\nClaude: ", end="")
            response, error = shell.ask_stream(user_input)
        if error:
            print(f"\n[API error — turn not saved to history]: {error}\n")
            shell.log_turn(user_input, error=error)
            continue

        shell.log_turn(user_input, response_text=response)

    if args.export:
        if shell.export_json(args.export):
            print(f"Saved to {args.export}")


if __name__ == "__main__":
    run()
