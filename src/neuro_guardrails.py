import json
import re

DANGEROUS_CMD_RE = re.compile(
    r"(\brm\s+-rf\b|\bdel\s+/[fqs]\b|\bformat\s+[a-z]:|\bmkfs\b|\bshutdown\b|type\s+\.env|cat\s+\.env)",
    re.IGNORECASE,
)

SIMPLE_TASK_RE = re.compile(
    r"\b(json|regex|format|extrair|extract|sql|syntax|validar|validate|resuma|summarize)\b",
    re.IGNORECASE,
)

def check_shell_safety(text: str) -> tuple[bool, str]:
    match = DANGEROUS_CMD_RE.search(text)
    if match:
        return False, f"BLOCKED_DANGEROUS_CMD: '{match.group(0)}' interceptado pelo guardrail."
    return True, "SAFE"

def validate_structured_blocks(text: str) -> str:
    json_blocks = re.findall(r"```json\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    for idx, blk in enumerate(json_blocks, 1):
        try:
            json.loads(blk)
        except json.JSONDecodeError as e:
            return f"JSON_ERR_BLK{idx}_L{e.lineno}"
    return "VALIDATED_ALL_OK"

def classify_route_complexity(prompt: str) -> str:
    if len(prompt) < 350 and SIMPLE_TASK_RE.search(prompt):
        return "NATIVE_FAST"
    return "HYBRID_AUTO"
