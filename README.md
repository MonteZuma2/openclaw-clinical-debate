# Clinical Debate — OpenClaw Skill

A clinical research hypothesis debate engine that compares two treatment approaches through structured peer-review reasoning powered by an LLM.

## What It Does

1. Searches your local evidence vault (ChromaDB) for citations on both hypotheses
2. Runs a peer-review debate via RLM (structured LLM output)
3. Evolves hypotheses based on identified loss patterns (2+ rounds)
4. Returns winner + confidence, loss patterns, boundary conditions, and vault citations

## Installation

### Prerequisites

- Python 3.11+
- ChromaDB vector database with clinical literature indexed
- RLM MCP server (FastMCP stdio) with OpenRouter API key
- mcporter MCP client

### Setup

1. Copy `clinical-debate.skill` to your OpenClaw skills directory
2. Ensure `research.py` and `cite.py` are accessible (update `SCRIPTS_DIR` path in `research.py` if needed)
3. Index your vault: `python3.11 ~/.dizzy_rag/scripts/ingest.py`

## Usage

```bash
# Basic debate (1 round, 2 RLM calls, ~$0.08)
python3.11 scripts/research.py "spasticity CP" --rounds 1

# Full debate with evolution (2 rounds, 4 RLM calls, ~$0.16)
python3.11 scripts/research.py "dynamic equinus CP" --rounds 2

# Custom hypotheses
python3.11 scripts/research.py "your question" --hypotheses "Option A" "Option B"

# Raw JSON output
python3.11 scripts/research.py "your question" --raw
```

## Cost

- Vault search: **free**
- Per debate round: **2 RLM calls** (~$0.08 at current rates)
- 2-round run with evolution: **4 RLM calls** (~$0.16)

## Example Questions

```
"compare constraint therapy vs bilateral arm training for hemiplegia"
"is DMI better than traditional PT for developmental delay?"
"AFO vs no AFO for crouched gait in a 6-year-old with CP"
"serial casting vs botulinum toxin for dynamic equinus in spastic CP"
```

## Files

- `SKILL.md` — OpenClaw skill definition with usage instructions
- `scripts/research.py` — Main debate pipeline
- `scripts/cite.py` — Vault citation search engine
- `references/pipeline-details.md` — Technical documentation
- `clinical-debate.skill` — Packaged OpenClaw skill file

## License

MIT — share freely, modify as needed.