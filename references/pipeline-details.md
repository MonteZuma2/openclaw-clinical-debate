# Pipeline Details — Clinical Debate

## RLM Output Parsing

The RLM server returns JSON-RPC responses with escaped characters. The parsing strategy:

1. Find `### Answer` marker in the text field
2. Locate the first `{` after the marker
3. Use brace-counting to find the matching `}`
4. Extract substring and fix escapes: `\\n` → actual newline, `\\"` → actual quote

```python
def parse_rlm_output(text: str) -> dict:
    answer_idx = text.find("### Answer")
    json_start = text.find("{", answer_idx)
    
    # Brace-counting to find matching close brace
    brace_count = 0
    in_string = False
    escape_next = False
    
    for i in range(json_start, len(text)):
        if escape_next:
            escape_next = False
            continue
        if text[i] == '\\' and in_string:
            escape_next = True
            continue
        if text[i] == '"' and not escape_next:
            in_string = not in_string
            continue
        if in_string:
            continue
        if text[i] == '{':
            brace_count += 1
        elif text[i] == '}':
            brace_count -= 1
            if brace_count == 0:
                json_end = i + 1
                break
    
    json_str = text[json_start:json_end]
    fixed = json_str.replace('\\n', '\n').replace('\\"', '"')
    return json.loads(fixed)
```

## mcporter Argument Passing

The skill uses `--args` JSON approach rather than shell function-call syntax:

```python
args_dict = {"task": task_string, "context": context_string}
args_json = json.dumps(args_dict)

cmd = [
    "mcporter", "call", "rlm.rlm_execute",
    "--args", args_json,
    "--timeout", str(timeout * 1000)
]
```

This avoids mcporter's shell double-quote parsing issues that corrupt embedded JSON in task strings.

## Error Handling

| Error | Cause | Resolution |
|---|---|---|
| "Could not parse RLM output" | RLM didn't return valid JSON | Check model availability; simplify prompt |
| "Timed out" | RLM took too long | Increase timeout; reduce prompt complexity |
| Empty vault results | ChromaDB not indexed | Run ingest.py; check INDEX_DIRS |

## Running Without a Vault

If no vault is available, modify `run_mcporter` to accept an optional `extra_context` parameter that prepends web-searched content to the context string. This enables vault-less operation with web fallback.

## Testing

Test the pipeline end-to-end:

```bash
# Smoke test (1 round)
python3.11 scripts/research.py "dynamic equinus CP" --rounds 1 --top 2

# Full test (2 rounds)
python3.11 scripts/research.py "spasticity management CP" --rounds 2

# Verbose to see raw RLM output
python3.11 scripts/research.py "your question" --verbose
```