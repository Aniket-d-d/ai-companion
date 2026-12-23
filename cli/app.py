import json
import os
import shutil
from datetime import datetime
from pathlib import Path
import requests

from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Collapsible, Footer, Header, Input, Static

LLM_URL = os.environ["LLM_URL"]
MAX_HISTORY_TURNS = int(os.environ.get("MAX_HISTORY_TURNS", "12"))
AUTO_PIN_EVERY = int(os.environ.get("AUTO_PIN_EVERY", "12"))
MAX_MEMORY_BULLETS = int(os.environ.get("MAX_MEMORY_BULLETS", "25"))

PERSONA_PATH = Path("/state/persona.md")
MEMORY_PATH = Path("/state/memory_pinned.md")
BACKUP_PATH = Path("/state/memory_pinned.md.bak")
SESSIONS_DIR = Path("/state/sessions")
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

session_file = SESSIONS_DIR / f"{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.jsonl"


def read_memory() -> str:
    if not MEMORY_PATH.exists():
        return ""
    return MEMORY_PATH.read_text(encoding="utf-8").strip()


def build_system_prompt() -> str:
    persona = PERSONA_PATH.read_text(encoding="utf-8").strip()
    memory = read_memory()
    return f"{persona}\n\n## Pinned Memory\n{memory}"


def append_log(role: str, content: str) -> None:
    record = {"ts": datetime.now().isoformat(timespec="seconds"), "role": role, "content": content}
    with session_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def stream_llm(
    messages: list[dict],
    temperature: float,
    max_tokens: int | None = None,
    disable_thinking: bool = False,
):
    payload = {
        "messages": messages,
        "temperature": temperature,
        "stream": True,
    }
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}

    with requests.post(LLM_URL, json=payload, stream=True, timeout=300) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines(decode_unicode=True):
            if not raw_line or not raw_line.startswith("data: "):
                continue
            data_str = raw_line[6:].strip()
            if data_str == "[DONE]":
                break
            chunk = json.loads(data_str)
            delta = chunk["choices"][0].get("delta", {})
            reasoning = delta.get("reasoning_content")
            content = delta.get("content")
            if reasoning:
                yield ("reasoning", reasoning)
            if content:
                yield ("content", content)


def call_llm(
    messages: list[dict],
    temperature: float,
    max_tokens: int | None = None,
    disable_thinking: bool = False,
) -> tuple[str, str]:
    content_parts = []
    reasoning_parts = []
    for kind, text in stream_llm(messages, temperature, max_tokens, disable_thinking):
        if kind == "reasoning":
            reasoning_parts.append(text)
        else:
            content_parts.append(text)
    return "".join(content_parts).strip(), "".join(reasoning_parts).strip()


def normalize_bullets(raw: str) -> list[str]:
    lines = []
    for line in raw.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        if cleaned.startswith(("- ", "* ")):
            cleaned = "- " + cleaned[2:].strip()
        elif cleaned.startswith(("-", "*")):
            cleaned = "- " + cleaned[1:].strip()
        else:
            continue
        if len(cleaned) > 2:
            lines.append(cleaned)
    return lines


class MayaChatApp(App):
    CSS = """
    Screen {
        background: #141418;
    }

    #chat-scroll {
        height: 1fr;
        border: round #5e5ce6;
        padding: 1 2;
        margin: 1 1 0 1;
        background: #1c1c22;
    }

    .msg-user {
        margin: 0 0 1 0;
        padding: 0 1;
        border-left: thick #30d158;
        color: #f2f2f7;
    }

    .msg-maya {
        margin: 0 0 1 0;
        padding: 0 1;
        border-left: thick #ff6b9d;
        color: #f2f2f7;
    }

    .msg-system {
        margin: 0 0 1 0;
        padding: 0 1;
        border: round #48484a;
        color: #aeaeb2;
    }

    Collapsible {
        margin: 0 0 0 1;
        padding: 0;
        border: none;
        background: transparent;
    }

    CollapsibleTitle {
        color: #8e8e93;
        text-style: italic;
        padding: 0 1;
    }

    .thinking-text {
        color: #8e8e93;
        text-style: italic;
        padding: 0 2 1 3;
    }

    #chat-input {
        margin: 1 1 1 1;
        border: round #5e5ce6;
        background: #1c1c22;
    }
    """

    TITLE = "Maya Companion"
    SUB_TITLE = "/pin <fact>  |  /show_mem  |  /quit"

    def __init__(self) -> None:
        super().__init__()
        self.history: list[dict] = []
        self.turn_count = 0
        self.pending_memory: str | None = None
        self.pending_reason: str = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield VerticalScroll(id="chat-scroll")
        yield Input(placeholder="Message Maya... (or /pin <fact>, /show_mem, /quit)", id="chat-input")
        yield Footer()

    def add_message(self, widget) -> None:
        scroll = self.query_one("#chat-scroll", VerticalScroll)
        scroll.mount(widget)
        scroll.scroll_end(animate=False)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        user_input = event.value.strip()
        event.input.value = ""
        if not user_input:
            return

        if self.pending_memory is not None:
            choice = user_input.lower()
            if choice in ("y", "yes"):
                if MEMORY_PATH.exists():
                    shutil.copy2(MEMORY_PATH, BACKUP_PATH)
                MEMORY_PATH.write_text(self.pending_memory, encoding="utf-8")
                self.add_message(
                    Static(f"[saved] Updated {MEMORY_PATH} (backup at {BACKUP_PATH}).", classes="msg-system")
                )
                self.pending_memory = None
                self.pending_reason = ""
            elif choice in ("n", "no"):
                self.add_message(
                    Static("[cancelled] memory_pinned.md was not modified.", classes="msg-system")
                )
                self.pending_memory = None
                self.pending_reason = ""
            else:
                self.add_message(Static("Please enter 'y' or 'n'.", classes="msg-system"))
            return

        if user_input == "/quit":
            self.exit()
            return

        if user_input == "/show_mem":
            content = read_memory() or "(empty)"
            self.add_message(
                Static(f"Current Pinned Memory ({MEMORY_PATH}):\n{content}", classes="msg-system")
            )
            return

        if user_input.startswith("/pin "):
            raw_fact = user_input[5:].strip()
            if raw_fact:
                self.add_message(Static(f"You: {user_input}", classes="msg-user"))
                self.run_pin(raw_fact)
            return

        self.add_message(Static(f"You: {user_input}", classes="msg-user"))
        self.history.append({"role": "user", "content": user_input})
        append_log("user", user_input)
        self.run_chat()

    def propose_memory(self, proposed_text: str, reason: str) -> None:
        bullets = normalize_bullets(proposed_text)
        if not bullets:
            self.add_message(
                Static(f"[memory skipped] {reason}: model output was not a valid bullet list.", classes="msg-system")
            )
            return

        bullets = bullets[:MAX_MEMORY_BULLETS]
        new_content = "\n".join(bullets) + "\n"
        current_content = read_memory() + ("\n" if read_memory() else "")

        if new_content == current_content:
            self.add_message(
                Static(f"[memory unchanged] {reason}: no new facts to save.", classes="msg-system")
            )
            return

        self.pending_memory = new_content
        self.pending_reason = reason
        self.add_message(
            Static(
                f"Proposed Pinned Memory ({reason}):\n{new_content.strip()}\n\n"
                "Save this update to memory_pinned.md? Type [y/n] below:",
                classes="msg-system",
            )
        )

    @work(thread=True)
    def run_chat(self) -> None:
        window = self.history[-(MAX_HISTORY_TURNS * 2):]
        scroll = self.query_one("#chat-scroll", VerticalScroll)

        thinking_box: Collapsible | None = None
        thinking_static: Static | None = None
        reply_static: Static | None = None
        reasoning_buf = ""
        reply_buf = ""
        switched_to_thought = False

        def ensure_thinking_widget() -> None:
            nonlocal thinking_box, thinking_static
            if thinking_box is None:
                thinking_static = Static("", classes="thinking-text")
                thinking_box = Collapsible(
                    thinking_static,
                    title="Thinking...",
                    collapsed=True,
                )
                scroll.mount(thinking_box)
                scroll.scroll_end(animate=False)

        def append_reasoning(text: str) -> None:
            ensure_thinking_widget()
            thinking_static.update(text)
            scroll.scroll_end(animate=False)

        def mark_thought() -> None:
            if thinking_box is not None:
                thinking_box.title = "Thought"

        def append_reply(text: str) -> None:
            nonlocal reply_static
            if reply_static is None:
                reply_static = Static("", classes="msg-maya")
                scroll.mount(reply_static)
            reply_static.update(f"Maya: {text}")
            scroll.scroll_end(animate=False)

        try:
            for kind, chunk in stream_llm(
                [{"role": "system", "content": build_system_prompt()}] + window,
                temperature=0.7,
                disable_thinking=False,
            ):
                if kind == "reasoning":
                    reasoning_buf += chunk
                    self.call_from_thread(append_reasoning, reasoning_buf)
                elif kind == "content":
                    if not switched_to_thought:
                        switched_to_thought = True
                        self.call_from_thread(mark_thought)
                    reply_buf += chunk
                    self.call_from_thread(append_reply, reply_buf)
        except Exception as e:
            self.call_from_thread(self.add_message, Static(f"[error] {e}", classes="msg-system"))
            self.history.pop()
            return

        if not switched_to_thought and thinking_box is not None:
            self.call_from_thread(mark_thought)

        final_reply = reply_buf.strip()
        if not final_reply:
            self.call_from_thread(append_reply, "(empty reply)")

        self.history.append({"role": "assistant", "content": final_reply})
        append_log("assistant", final_reply)
        self.turn_count += 1

        if AUTO_PIN_EVERY > 0 and self.turn_count % AUTO_PIN_EVERY == 0:
            self.run_auto_extract()

    @work(thread=True)
    def run_pin(self, raw_fact: str) -> None:
        current_memory = read_memory()
        system_msg = (
            "You are a strict memory curator for a relationship chat with Maya "
            "(a DevOps engineer in Nagpur, India; never refer to Maya as an AI or assistant). "
            "Update existing pinned memory using ONLY durable, high-signal facts from recent turns:\n"
            "- Identity & life facts (names, jobs, cities, schedules, routines, pets, family)\n"
            "- Stable preferences & dislikes (music, food, shows, comfort habits)\n"
            "- Explicit boundaries, sensitivities, or conflict/repair agreements\n"
            "- Ongoing multi-day commitments or inside jokes (NOT single-night movie picks or open questions)\n\n"
            "Drop: transient banter, one-off plans, hypotheticals, unanswered questions, "
            "redundant tone/formatting notes already in persona.md, and unverified office gossip "
            "unless clearly framed as a neutral note.\n"
            "Merge duplicates, overwrite outdated facts when corrected, and keep each bullet concise "
            "and matter-of-fact.\n"
            f"Output ONLY Markdown '- ' bullets (at most {MAX_MEMORY_BULLETS} bullets). "
            "No headers, no commentary, no parentheses explaining meta-rules.\n"
            "Example:\n"
            "- Partner name: Rohan\n"
            "- Shared inside joke: 'office tea' for work drama\n"
            "- Boundary: prefers direct check-ins over guessing when quiet\n"
            "If nothing new qualifies, repeat the existing bullets unchanged."
        )
        user_msg = (
            f"Existing pinned memory:\n{current_memory or '(empty)'}\n\n"
            f"Explicitly pinned fact (MUST include this, rewritten concisely):\n{raw_fact}"
        )
        try:
            proposed, _ = call_llm(
                [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.1,
                disable_thinking=True,
            )
            self.call_from_thread(self.propose_memory, proposed, "/pin rewrite")
        except Exception as e:
            self.call_from_thread(self.add_message, Static(f"[pin error] {e}", classes="msg-system"))

    def run_auto_extract(self) -> None:
        current_memory = read_memory()
        recent_window = self.history[-(AUTO_PIN_EVERY * 2):]
        transcript = "\n".join(f"{m['role']}: {m['content']}" for m in recent_window)
        system_msg = (
            "You are a strict memory curator for a relationship chat with Maya "
            "(a DevOps engineer in Nagpur, India; never refer to Maya as an AI or assistant). "
            "Update existing pinned memory using ONLY durable, high-signal facts from recent turns:\n"
            "- Identity & life facts (names, jobs, cities, schedules, routines, pets, family)\n"
            "- Stable preferences & dislikes (music, food, shows, comfort habits)\n"
            "- Explicit boundaries, sensitivities, or conflict/repair agreements\n"
            "- Ongoing multi-day commitments or inside jokes (NOT single-night movie picks or open questions)\n\n"
            "Drop: transient banter, one-off plans, hypotheticals, unanswered questions, "
            "redundant tone/formatting notes already in persona.md, and unverified office gossip "
            "unless clearly framed as a neutral note.\n"
            "Merge duplicates, overwrite outdated facts when corrected, and keep each bullet concise "
            "and matter-of-fact.\n"
            f"Output ONLY Markdown '- ' bullets (at most {MAX_MEMORY_BULLETS} bullets). "
            "No headers, no commentary, no parentheses explaining meta-rules.\n"
            "Example:\n"
            "- Partner name: Rohan\n"
            "- Shared inside joke: 'office tea' for work drama\n"
            "- Boundary: prefers direct check-ins over guessing when quiet\n"
            "If nothing new qualifies, repeat the existing bullets unchanged."
        )
        user_msg = (
            f"Existing pinned memory:\n{current_memory or '(empty)'}\n\n"
            f"Recent turns:\n{transcript}"
        )
        try:
            proposed, _ = call_llm(
                [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.1,
                disable_thinking=True,
            )
            self.call_from_thread(self.propose_memory, proposed, f"auto every {AUTO_PIN_EVERY} turns")
        except Exception as e:
            self.call_from_thread(self.add_message, Static(f"[auto-pin error] {e}", classes="msg-system"))


if __name__ == "__main__":
    MayaChatApp().run()
