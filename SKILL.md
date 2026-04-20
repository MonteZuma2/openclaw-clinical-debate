---
name: clinical-debate
description: >
  Clinical research hypothesis debate and comparison tool. Use when comparing
  two treatment approaches — runs a peer-review style debate with loss pattern
  analysis, boundary conditions, and winner confidence. Triggers: compare X vs Y,
  research topic, debate A vs B, which is better for condition. Requires ChromaDB
  vault and RLM MCP server.
---

# Clinical Debate

## Overview

The Clinical Debate skill runs a structured research debate workflow — comparing two treatment hypotheses through an LLM-powered peer-review process that identifies loss patterns, boundary conditions, and winner confidence.

**What it does:**
1. Searches your local evidence vault for citations on both hypotheses
2. Runs a peer-review debate via RLM (LLM with structured output)
3. Evolves hypotheses based on loss patterns (optional, 2+ rounds)
4. Returns winner + confidence, loss patterns, boundary conditions, and vault citations

**Cost:** ~$0.16–0.32 per run (2 rounds). Vault search is free.

---

## Quick Start

```bash
# Basic debate (1 round, 2 RLM calls)
python3.11 scripts/research.py "spasticity CP" --rounds 1

# Full debate with evolution (2 rounds, 4 RLM calls)
python3.11 scripts/research.py "dynamic equinus CP" --rounds 2

# Custom hypotheses
python3.11 scripts/research.py "your question" --hypotheses "Option A" "Option B"

# Verbose output
python3.11 scripts/research.py "your question" --verbose

# Raw JSON (for integration)
python3.11 scripts/research.py "your question" --raw
```

---

## Architecture

### Dependencies
- **Python 3.11+** — required runtime
- **ChromaDB vault** — vector search index with clinical literature
- **RLM server** — LLM MCP server (FastMCP stdio) with OpenRouter API key
- **mcporter** — MCP client for RLM server communication

### Pipeline Flow

```
User question → Vault search (cite.py) → Hypothesis construction
                                              ↓
                    RLM peer-review debate ← vault citations
                                              ↓
                         Winner + loss patterns + boundary conditions
                                              ↓
                    (optional) Evolution → 2nd debate round
```

### Scripts

| Script | Purpose |
|---|---|
| `research.py` | Main debate pipeline — orchestrates vault search + RLM calls |
| `cite.py` | Citation search engine for the ChromaDB vault |

---

## Argument Reference

| Argument | Description | Default |
|---|---|---|
| `topic` | Research question (positional) | required |
| `--hypotheses A B` | Two hypotheses to compare | Serial casting vs Botox + AFO |
| `--rounds N` | Debate + evolution rounds | 2 |
| `--top N` | Vault citations per hypothesis | 4 |
| `--raw` | Output raw JSON | false |
| `--verbose` | Show raw RLM output | false |

---

## Output Format

```
HYPOTHESIS A ✓ WINNER (confidence: 8/10)
  Intervention: [evolved or original hypothesis text]
  Loss patterns: [when this approach breaks down]
  Boundary conditions: [when to prefer this option]
  Rationale: [2-3 sentence explanation]

HYPOTHESIS B
  [same fields]

Vault citations: [count of sources used per hypothesis]
```

---

## When to Use

**Good fit:**
- Comparing two treatment approaches for a specific condition
- Evaluating a therapy program against better-supported alternatives
- Pre-eval preparation: stress-test your plan before seeing the patient
- Post-eval documentation: strengthen rationale for treatment decisions

**Not a good fit:**
- Quick citation lookups — use cite.py directly
- Diagnostic questions (too much uncertainty)
- General learning — vault search + reading is faster
- Situations where you already have a clear answer

---

## Example Questions

```
"compare constraint therapy vs bilateral arm training for hemiplegia"
"is DMI better than traditional PT for developmental delay?"
"AFO vs no AFO for crouched gait in a 6-year-old with CP"
"serial casting vs botulinum toxin for dynamic equinus in spastic CP"
"NDT vs task-specific training for cerebral palsy"
```

---

## Configuration

### Vault Setup (research.py constants)

```python
SCRIPTS_DIR = Path.home() / ".dizzy_rag" / "scripts"
DEFAULT_ROUNDS = 2
DEFAULT_TOP = 4
```

### RLM Server Connection

The skill expects:
- RLM MCP server at `~/.claude/mcp-servers/rlm/run_server.sh`
- OpenRouter API key at `~/.openclaw/credentials/openrouter.json`
- mcporter installed and in PATH

### Vault Search (cite.py)

The vault must be indexed with ChromaDB at `~/.dizzy_rag/chroma_db/`. Re-index after adding new sources:

```bash
python3.11 ~/.dizzy_rag/scripts/ingest.py
```

---

## Limitations

- **Vault-dependent quality** — debate quality depends on vault coverage. Thin vault = thin context.
- **LLM reasoning, not clinical judgment** — output is structured peer-review reasoning, not a clinical recommendation.
- **No web fallback** — currently only searches local vault. Web search integration is a planned enhancement.
- **Cost awareness** — each round is 2 RLM calls. Monitor usage if running frequently.

---

## References

See `references/pipeline-details.md` for deeper technical documentation on:
- JSON parsing strategy for RLM output
- mcporter argument passing details
- Error handling and fallbacks