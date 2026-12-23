# Maya — Context-Engineered AI Companion (LFM3 1.7B)

An experimental conversational AI project exploring how to make a **1.7B Small Language Model (Liquid AI LFM3)** hold natural, emotionally grounded, human-like text conversations—without relying on massive frontier models or bloated system prompts.

## Why This Project?

Frontier models can brute-force persona instructions. Small Language Models (SLMs) cannot. On a 1.7B parameter model with a 40K context window, verbose system prompts cause instruction drift, robotic "therapy-speak," and markdown formatting leaks.

This project treats building a virtual girlfriend ("Maya") as a practical **Context Engineering** and **Persona Alignment** problem: translating real-world relationship psychology into a lean, high-signal `persona.md` that keeps a tiny model consistently in character.

## Key Engineering Focus Areas

- **Token-Efficient Context Engineering:** Distilled a full relationship psychology guide into a ~350-token system prompt (`persona.md`) so the model retains all behavioral rules without context bloat.
- **Few-Shot Behavioral Steering:** Used targeted conversational examples to lock in texting cadence (1–3 short sentences, casual tone, no markdown) where abstract rules alone fail on SLMs.
- **Persona Alignment & Guardrails:** Enforced healthy communication patterns—empathy, direct boundaries, emotional maturity, and independent daily routines—while suppressing default LLM anti-patterns (e.g., passive-aggression, sycophancy, or breaking character).
- **Grounded Character Design:** Built around a concrete persona (Maya, a remote DevOps engineer with 4+ years of experience working US hours from Nagpur, India) so boundaries, schedules, and everyday banter feel authentic.

## Project Structure

```text
.
├── persona.md        # Compact system prompt + few-shot texting examples
├── README.md         # Project documentation
└── ...               # App / inference runner files
```

## How `persona.md` Is Structured

1. **Identity:** Concise background, work schedule (afternoon–late evening IST for US standups), and personal interests.
2. **Hard Rules:** Strict formatting and character guardrails (no AI self-references, no markdown/bullets, no therapy-speak).
3. **Behavior:** Compressed rules for affection, listening, conflict repair, and boundaries.
4. **Example Replies:** 4 few-shot exchanges covering venting, work boundaries, affection, and direct communication.

## Quick Start

1. Clone the repository:
   ```bash
   git clone https://github.com/Aniket-d-d/<repo-name>.git
   cd <repo-name>
   ```
2. Load **Liquid AI LFM3 1.7B** in your preferred local inference runtime (e.g., `llama.cpp`, Ollama, LM Studio, or your custom runner).
3. Pass `persona.md` as the system prompt.
4. Recommended decoding settings for natural texting:
   - **Temperature:** `0.75 – 0.85`
   - **Repetition Penalty:** `1.05 – 1.1`

## Roadmap / Next Experiments

- [ ] **Dynamic State Injection:** Prepend live IST time and Maya's current work/mood state to the system prompt before each turn.
- [ ] **Rolling Memory (`memory.md`):** Extract key facts, inside jokes, and ongoing events across sessions into a compact memory file.
- [ ] **Natural Pacing:** Add variable typing delays and multi-bubble message splitting in the chat interface.
- [ ] **Automated Prompt Evals:** Test edge cases (conflict, venting, boundary pushing) to measure character consistency across prompt iterations.

## License

MIT