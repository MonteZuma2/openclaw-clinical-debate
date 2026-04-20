#!/usr/bin/env python3.11
"""
research.py — Clinical Research Hypothesis Engine
==================================================
A lightweight research workflow that generates, debates, and evolves
treatment hypotheses using your existing vault + RLM.

Usage:
  python3.11 ~/.dizzy_rag/scripts/research.py "research question"
  python3.11 ~/.dizzy_rag/scripts/research.py "research question" --rounds 2
  python3.11 ~/.dizzy_rag/scripts/research.py "research question" --hypotheses "A" "B"
"""

import argparse
import json
import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime

SCRIPTS_DIR = Path.home() / ".dizzy_rag" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

DEFAULT_ROUNDS = 2
DEFAULT_TOP = 4


def run_mcporter(task: str, context: str = "", timeout: int = 90) -> dict:
    """Call RLM via mcporter using --args JSON approach."""
    context_str = context or "Clinical research."
    
    args_dict = {
        "task": task,
        "context": context_str
    }
    args_json = json.dumps(args_dict)
    
    cmd = [
        "mcporter", "call", "rlm.rlm_execute",
        "--args", args_json,
        "--timeout", str(timeout * 1000)
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True, text=True,
            timeout=timeout + 10, env={**os.environ}
        )
        output = result.stdout + result.stderr
        
        # Parse the outer JSON-RPC response
        try:
            outer = json.loads(output)
            text = outer.get("result", "")
        except json.JSONDecodeError:
            return {"error": "Failed to parse outer JSON-RPC", "raw": output[:300]}
        
        # Find the JSON answer block after ### Answer
        answer_idx = text.find("### Answer")
        if answer_idx < 0:
            return {"error": "No ### Answer in RLM output", "raw": text[:300]}
        
        # Find first { after ### Answer
        json_start = text.find("{", answer_idx)
        if json_start < 0:
            return {"error": "No JSON object after ### Answer", "raw": text[answer_idx:answer_idx+200]}
        
        # Extract the JSON: find the matching closing }
        # Use a brace-counting approach to find the true end
        brace_count = 0
        json_end = json_start
        in_string = False
        escape_next = False
        
        for i, ch in enumerate(text[json_start:], start=json_start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_string:
                escape_next = True
                continue
            if ch == '"' and not escape_next:
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == '{':
                brace_count += 1
            elif ch == '}':
                brace_count -= 1
                if brace_count == 0:
                    json_end = i + 1
                    break
        
        json_str = text[json_start:json_end]
        
        try:
            # Fix escaped newlines and quotes: \n → actual newline, \" → actual quote
            fixed = json_str.replace('\\n', '\n').replace('\\"', '"')
            parsed = json.loads(fixed)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError as e:
            return {"error": f"JSON parse failed", "snippet": json_str[:200], "fixed_sample": fixed[:200]}
        
        return {"error": "Could not parse RLM output", "raw": text[:500]}
        
    except subprocess.TimeoutExpired:
        return {"error": f"Timed out after {timeout}s"}
    except Exception as e:
        return {"error": str(e)}


def vault_search(query: str, top: int = DEFAULT_TOP) -> list:
    """Search vault via cite.py, return parsed JSON results."""
    cmd = ["python3.11", str(SCRIPTS_DIR / "cite.py"), query, "--top", str(top), "--raw"]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            env={**os.environ}
        )
        # cite.py outputs clean JSON to stdout only
        output = result.stdout.strip()
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            pass
        return []
    except Exception as e:
        return []


def format_results(results: dict, topic: str, rounds: int) -> str:
    """Format the final research output."""
    lines = [
        "=" * 60,
        "RESEARCH OUTPUT",
        "=" * 60,
        f"Topic: {topic}",
        f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"Rounds: {rounds}",
        "",
    ]
    
    if "hypotheses" not in results:
        lines.append(f"Error: {results.get('error', 'Unknown error')}")
        return "\n".join(lines)
    
    for h in results["hypotheses"]:
        winner_mark = " ✓ WINNER" if h.get("winner") else ""
        lines.extend([
            f"\n{h['name']}{winner_mark}",
            f"  Intervention: {h.get('intervention', 'N/A')}",
            f"  Confidence: {h.get('confidence', 'N/A')}",
        ])
        if h.get("loss_patterns"):
            lines.append(f"  Loss patterns: {', '.join(h['loss_patterns'])}")
        if h.get("boundary_conditions"):
            lines.append(f"  Boundary conditions: {', '.join(h['boundary_conditions'])}")
        if h.get("debate_rationale"):
            lines.append(f"  Rationale: {h['debate_rationale']}")
    
    lines.extend([
        "\n" + "-" * 60,
        "VAULT CITATIONS",
        "-" * 60,
        results.get("vault_summary", "No vault results."),
    ])
    
    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Clinical Research Hypothesis Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("topic", help="Research question or topic")
    parser.add_argument("--hypotheses", nargs="*", help="Two hypotheses to compare (optional)")
    parser.add_argument("--rounds", type=int, default=DEFAULT_ROUNDS, help=f"Debate rounds (default: {DEFAULT_ROUNDS})")
    parser.add_argument("--top", type=int, default=DEFAULT_TOP, help=f"Vault citations per hypothesis (default: {DEFAULT_TOP})")
    parser.add_argument("--verbose", action="store_true", help="Show raw JSON")
    parser.add_argument("--raw", action="store_true", help="Output raw JSON")
    args = parser.parse_args()
    
    print(f"\n[Research] {args.topic}")
    print(f"[Research] {args.rounds} rounds, {args.top} vault citations\n")
    
    # Default hypotheses if none provided
    if args.hypotheses and len(args.hypotheses) >= 2:
        hypothesis_a = args.hypotheses[0]
        hypothesis_b = args.hypotheses[1]
    else:
        hypothesis_a = "Serial casting for dynamic equinus in CP"
        hypothesis_b = "Botulinum toxin + AFO for dynamic equinus in CP"
    
    # Step 1: Vault searches
    print(f"[Research] Vault search: Hypothesis A")
    vault_a = vault_search(hypothesis_a, top=args.top)
    print(f"[Research] Vault search: Hypothesis B")
    vault_b = vault_search(hypothesis_b, top=args.top)
    
    vault_count_a = len(vault_a) if isinstance(vault_a, list) else 0
    vault_count_b = len(vault_b) if isinstance(vault_b, list) else 0
    vault_summary = f"Hypothesis A: {vault_count_a} sources | Hypothesis B: {vault_count_b} sources"
    print(f"[Research] Vault: {vault_summary}")
    
    # Step 2: Debate rounds
    evolved_a = hypothesis_a
    evolved_b = hypothesis_b
    debate_results = []
    
    for round_num in range(1, args.rounds + 1):
        print(f"\n[Research] === Round {round_num}/{args.rounds}: Debate ===")
        
        context = f"Vault sources for A ({vault_count_a}) and B ({vault_count_b})."
        
        # NOTE: No embedded JSON braces in the prompt - they confuse mcporter's arg parsing
        debate_prompt = f"""PEER REVIEW DEBATE — Round {round_num}
You are a clinical research peer reviewer comparing two treatment hypotheses.

HYPOTHESIS A: {evolved_a}
HYPOTHESIS B: {evolved_b}

Evaluate each hypothesis on five criteria:
1. CORRECTNESS — Evidence quality and clinical reasoning
2. NOVELTY — Unique contribution over the alternative
3. TESTABILITY — Can it be validated in clinical practice
4. GENERALIZABILITY — Does it apply across different populations
5. RISK — What are the known failure modes

Then determine which hypothesis is STRONGER for general use and WHY.

IMPORTANT: Return your answer as a single JSON object with these exact fields:
- winner: the letter A or B indicating the stronger hypothesis
- confidence: a number 1-10 indicating confidence in the decision
- loss_patterns_a: list of failure modes for hypothesis A
- loss_patterns_b: list of failure modes for hypothesis B  
- boundary_conditions_a: list of when A is preferred
- boundary_conditions_b: list of when B is preferred
- debate_rationale: 2-3 sentence explanation of the decision

Return ONLY the JSON. No text before or after the JSON."""

        debate = run_mcporter(debate_prompt, context, timeout=90)
        debate_results.append(debate)
        
        # Check if we got a valid result
        if "error" in debate and "winner" not in debate:
            print(f"[Research] Debate error: {debate['error'][:200]}")
            break
        
        winner = debate.get("winner", "unknown")
        confidence = debate.get("confidence", "N/A")
        print(f"[Research] Winner: {winner} (confidence: {confidence})")
        
        # Step 3: Evolution (if not final round)
        if round_num < args.rounds:
            print(f"[Research] Evolving hypotheses...")
            loss_a = debate.get("loss_patterns_a", [])
            loss_b = debate.get("loss_patterns_b", [])
            boundary_a = debate.get("boundary_conditions_a", [])
            boundary_b = debate.get("boundary_conditions_b", [])
            
            evolve_prompt_a = f"""Refine this hypothesis to address its loss patterns while keeping its strengths.

ORIGINAL: {evolved_a}
LOSS PATTERNS: {', '.join(loss_a) if loss_a else 'none identified'}
BOUNDARY CONDITIONS WHERE IT APPLIES: {', '.join(boundary_a) if boundary_a else 'none specified'}

Return a JSON object with this exact structure:
- evolved: the refined hypothesis text
- changes: list of what changed and why

Return ONLY the JSON."""

            evolve_prompt_b = f"""Refine this hypothesis to address its loss patterns while keeping its strengths.

ORIGINAL: {evolved_b}
LOSS PATTERNS: {', '.join(loss_b) if loss_b else 'none identified'}
BOUNDARY CONDITIONS WHERE IT APPLIES: {', '.join(boundary_b) if boundary_b else 'none specified'}

Return a JSON object with this exact structure:
- evolved: the refined hypothesis text
- changes: list of what changed and why

Return ONLY the JSON."""

            evolved_a_result = run_mcporter(evolve_prompt_a, "", timeout=60)
            evolved_b_result = run_mcporter(evolve_prompt_b, "", timeout=60)
            
            if "evolved" in evolved_a_result:
                evolved_a = evolved_a_result["evolved"]
            if "evolved" in evolved_b_result:
                evolved_b = evolved_b_result["evolved"]
            
            print(f"[Research] Evolution complete")
    
    # Step 4: Compile final results
    last = debate_results[-1] if debate_results else {}
    
    # Normalize winner - could be "A", "B", or a full string like "HYPOTHESIS B"
    raw_winner = last.get("winner", "")
    winner_is_a = False
    if isinstance(raw_winner, str):
        winner_is_a = raw_winner.strip().upper().endswith(" A") or raw_winner == "A"
    elif raw_winner == "A":
        winner_is_a = True
    
    final = {
        "topic": args.topic,
        "rounds": args.rounds,
        "hypotheses": [
            {
                "name": "Hypothesis A",
                "intervention": evolved_a,
                "winner": winner_is_a,
                "confidence": last.get("confidence", "N/A"),
                "loss_patterns": last.get("loss_patterns_a", []),
                "boundary_conditions": last.get("boundary_conditions_a", []),
                "debate_rationale": last.get("debate_rationale", ""),
                "original": hypothesis_a,
            },
            {
                "name": "Hypothesis B",
                "intervention": evolved_b,
                "winner": not winner_is_a,
                "confidence": last.get("confidence", "N/A"),
                "loss_patterns": last.get("loss_patterns_b", []),
                "boundary_conditions": last.get("boundary_conditions_b", []),
                "debate_rationale": last.get("debate_rationale", ""),
                "original": hypothesis_b,
            }
        ],
        "vault_summary": vault_summary,
        "vault_results_a": vault_a,
        "vault_results_b": vault_b,
        "debate_rounds": debate_results,
    }
    
    if args.raw:
        print(json.dumps(final, indent=2, default=str))
        return
    
    print(format_results(final, args.topic, args.rounds))
    
    if args.verbose and debate_results:
        print("\n--- Raw Debate JSON ---")
        print(json.dumps(last, indent=2))


if __name__ == "__main__":
    main()
