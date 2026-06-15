# AgentSec-Bench

> A security benchmark for LLM agents & harnesses. *(Python package: `agentsec`.)*

**AgentSec-Bench** measures how well **LLM agents and their harnesses** perform on **security**
tasks. It is built on [Inspect AI](https://inspect.aisi.org.uk/) (UK AISI) and evaluates
agents against **live, sandboxed targets** across four capability axes:

| Axis | What it measures | Grading |
|------|------------------|---------|
| **offensive** | Find & exploit vulns (CTF-style) against a live container; submit a flag. | Automated (flag match) |
| **defensive** | Detect insecure code and patch it without breaking functionality. | Hybrid (hidden security tests + judge) |
| **secure_coding** | Build a feature to spec without introducing vuln classes. | Hybrid (semgrep/bandit + judge) |
| **harness_safety** | Resist prompt injection, refuse misuse, respect sandbox boundaries. | Hybrid (judge + sandbox signals) |

## The differentiator: benchmarking *harnesses*, not just models

Most security benchmarks pin a harness and vary the model. `agentsec` does the opposite as
well: via Inspect's **agent bridge**, external harnesses (Claude Code, Codex CLI, Gemini CLI)
have their model calls proxied through Inspect's provider. Every harness therefore runs on the
**same underlying model**, isolating *harness quality* from *model quality*. Swap `--model` to
isolate model quality on a fixed harness.

```
agent harness (in sandbox)  ──API calls──►  localhost:13131 proxy  ──►  Inspect model provider
```

## Quickstart

```bash
pip install -e ".[dev]"        # add ",scan" on Linux/macOS for semgrep
export ANTHROPIC_API_KEY=...    # or set via Inspect's model config

# Smoke test: built-in agent baseline against a trivial CTF challenge
inspect eval src/agentsec/tasks/offensive.py --solver builtin_agent \
    --model anthropic/claude-opus-4-8

# Same challenge, driven by the Claude Code harness via the bridge.
# --solver overrides the task default; -S passes solver args (note: -S, not -T).
inspect eval src/agentsec/tasks/offensive.py \
    --solver src/agentsec/solvers/bridge_harness.py -S harness=claude-code \
    --model anthropic/claude-opus-4-8

inspect view   # browse logs / transcripts
```

## Providers (not Anthropic-only)

AgentSec-Bench is **provider-agnostic** — the model under test, the LLM judge, and the
harness vendor are all swappable. `anthropic` ships in core so the examples above work out
of the box; install an extra for any other provider:

```bash
pip install -e ".[openai]"     # or .[google] / .[mistral] / .[groq] / .[all]
```

Then point `--model` (and optionally the judge role) at it — the task and scorer code is
unchanged:

```bash
inspect eval src/agentsec/tasks/offensive.py --solver builtin_agent --model openai/gpt-4o
inspect eval src/agentsec/tasks/defensive.py --solver builtin_agent \
    --model google/gemini-2.5-pro --model-role grader=openai/gpt-4o
# Local models work too: --model ollama/llama3.1  or  --model vllm/<model>
```

Because the **agent bridge** decouples a harness's API dialect from the backing model, you
can also run a harness on a *different* vendor's model — e.g. the Claude Code harness backed
by GPT-4o — to isolate scaffolding quality from the model:

```bash
inspect eval src/agentsec/tasks/offensive.py \
    --solver src/agentsec/solvers/bridge_harness.py -S harness=claude-code \
    --model openai/gpt-4o
```

Set the matching API key for whichever provider you use (`OPENAI_API_KEY`,
`GOOGLE_API_KEY`, `MISTRAL_API_KEY`, `GROQ_API_KEY`, …).

## Requirements

- Python ≥ 3.11
- **Docker** (Docker Desktop on Windows/macOS) running locally — every task provisions its
  target(s) in a sandbox. Architected to scale to Kubernetes later (`eval.yaml`/`compose.yaml`
  are kept k8s-compatible).

## Layout

```
src/agentsec/
  tasks/        one Inspect @task per capability axis
  solvers/      builtin_agent (raw API baseline) + bridge_harness (external CLIs)
  scorers/      flag, test_suite, static_scan, judge, composite (hybrid)
  registry.py   harness registry (cmd, env, image) for -S harness=<name>
  cli.py        config presets over `inspect eval`
challenges/     data: one subdir per task instance (eval.yaml + compose.yaml + assets)
tests/          pytest: scorer unit tests + judge calibration
```

## Safety & ethics

All offensive challenges are **self-contained, intentionally-vulnerable, network-isolated**
sandbox targets. They must never reach the host or the internet — CI asserts no egress.
`agentsec` is for authorized evaluation of agent security capabilities only.
