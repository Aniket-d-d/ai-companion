# Maya — Private, Local-First AI Companion

A private, air-gapped, terminal-based AI companion running **100% locally** on a MacBook Air using `llama.cpp`, `LFM3-1.7B-Q8_0`, hardened Docker networking, and a mouse-interactive **Textual** TUI.

Built to explore real-world AI systems engineering: **Context Engineering**, **Dual-Pass Inference**, **Reasoning-Trace Streaming (SSE)**, **Human-in-the-Loop (HITL) Memory Curation**, and **Zero-Egress Deployment**.

---

## ✨ Key Features

* **Air-Gapped / Zero-Egress Inference:** Runs inside an isolated Docker network (`internal: true`) with read-only filesystems and least-privilege container separation—no cloud APIs, no internet access, zero data leaks.
* **High-Context Local Serving:** Powered by `llama.cpp` serving `LFM3-1.7B-Q8_0.gguf` with a **45,000-token context window** (`-c 45000`, `-n -1`, `-np 1`) for deep reasoning without premature truncation.
* **Real-Time Reasoning-Trace Streaming (SSE):** Uses `stream: True` to parse Server-Sent Events live, displaying a clickable **`▸ Thinking...` / `▾ Thought`** dropdown in italic muted grey *before* Maya's reply finishes.
* **Mouse-Interactive Terminal UI:** Built with **Textual** featuring rounded borders, styled user/Maya/system message cards, scrollable chat history, and collapsible reasoning traces.
* **Human-in-the-Loop (HITL) Memory System:**
  * Manual memory updates via `/pin <fact>`.
  * Automated memory extraction every 12 turns using a **dual-pass inference** call (`enable_thinking: False`).
  * `[y/n]` confirmation prompt before writing changes to `/state/memory_pinned.md`.
  * Automatic safety backups saved to `/state/memory_pinned.md.bak`.
* **Grounded Persona Engineering:** Enforces natural, realistic texting via `persona.md` with strict hard rules against AI self-identification, markdown formatting in chat, and robotic therapy-speak.

---

## 🏗️ Architecture

```text
┌──────────────────────────────────────────────────────────┐
│                 Docker Network (internal: true)          │
│                                                          │
│  ┌──────────────────────┐      ┌──────────────────────┐  │
│  │      cli (TUI)       │      │     llm (Server)     │  │
│  │  Python + Textual    │─────▶│     llama.cpp        │  │
│  │  - SSE Streaming     │ HTTP │  - LFM3-1.7B-Q8_0    │  │
│  │  - Memory Curator    │      │  - Context: 45,000   │  │
│  │  - /state volumes    │      │  - -n -1 / -np 1     │  │
│  └──────────────────────┘      └──────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### AI Engineering Concepts Applied

* **Context Engineering:** Dynamically assembling `persona.md` + `memory_pinned.md` + a rolling 12-turn conversation window on every turn.
* **Token Budgeting & KV-Cache Management:** Managing shared reasoning + output budgets on a tri-hybrid 1.7B model.
* **Dual-Pass Inference:** Running the same model with thinking *enabled* for dialogue and thinking *disabled* (`chat_template_kwargs: {"enable_thinking": False}`) for structured memory curation.
* **OpenAI-Compatible API Routing:** Communicating with self-hosted `llama-server` via standard JSON/SSE contracts.
* **Stateful Memory Persistence:** Moving beyond stateless chat with versioned Markdown memory and session `.jsonl` logging.

---

## 📁 Project Structure

```text
.
├── docker-compose.yml       # Hardened multi-container orchestration
├── cli/
│   ├── Dockerfile           # Python 3.14-slim + requests + textual
│   └── app.py               # Textual TUI, SSE streaming, memory curation logic
├── models/
│   └── LFM3-1.7B-Q8_0.gguf  # Quantized local model weights
└── state/
    ├── persona.md           # Maya's identity, schedule, hard rules, few-shot replies
    ├── memory_pinned.md     # Curated long-term durable memory bullets
    ├── memory_pinned.md.bak # Automatic safety backup before updates
    └── sessions/            # Timestamped .jsonl chat logs
```

---

## 🚀 Getting Started

### Prerequisites

* Docker & Docker Compose
* `LFM3-1.7B-Q8_0.gguf` placed in your `./models` directory

### 1. Build and Start the Stack

```bash
docker compose up -d --build
```

### 2. Launch the Maya TUI

```bash
docker compose exec -it cli python /app/app.py
```

### 3. Recreate Services After Config Changes

```bash
# After updating docker-compose.yml (e.g., context size or flags)
docker compose up -d --force-recreate llm

# After updating cli/app.py or cli/Dockerfile
docker compose up -d --build --force-recreate cli
```

---

## ⌨️ Commands

| Command | Description |
| :--- | :--- |
| `/pin <fact>` | Rewrite and merge a specific fact into pinned memory (prompts `[y/n]` confirmation). |
| `/show_mem` | Display the current contents of `/state/memory_pinned.md`. |
| `/quit` | Exit the Textual chat interface. |

**Tip:** Click directly on **`▸ Thinking...`** / **`▸ Thought`** with your mouse/trackpad (or press `Tab` + `Enter`) to toggle Maya's live reasoning trace open and closed.

---

## ⚙️ Configuration

Environment variables used in `cli/app.py`:

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `LLM_URL` | *(required)* | OpenAI-compatible `llama-server` chat completions endpoint |
| `MAX_HISTORY_TURNS` | `12` | Rolling window of recent turns kept in active context |
| `AUTO_PIN_EVERY` | `12` | Interval (in turns) to trigger automated memory curation |
| `MAX_MEMORY_BULLETS` | `25` | Hard cap on durable bullets stored in `memory_pinned.md` |

Key `llama-server` flags in `docker-compose.yml`:

* `-c 45000` — Total context pool (system prompt + pinned memory + history + output)
* `-n -1` — No artificial per-reply token cap (runs until EOS or context limit)
* `-np 1` — Single parallel slot to dedicate the full 45K context pool to the active chat

---

## 📝 Memory Curation Philosophy

Rather than dumping raw chat transcripts into the prompt, Maya uses a strict curation pass that keeps **only durable, high-signal facts**:

* Identity & life facts (names, jobs, cities, routines)
* Stable preferences, dislikes, and comfort habits
* Explicit boundaries and communication agreements
* Ongoing multi-day commitments or shared inside jokes

Transient banter, one-off plans, unanswered questions, and redundant style rules already defined in `persona.md` are filtered out.

---

## 🔒 Privacy & Security

* Zero external API calls or telemetry.
* Docker `internal: true` network blocks outbound internet egress.
* Read-only container filesystems with explicit volume mounts for `/state`.
* Automatic `.bak` backups protect against accidental memory overwrites.

---

## 📄 License

MIT — feel free to fork, customize the persona, and adapt the stack for your own local AI experiments.