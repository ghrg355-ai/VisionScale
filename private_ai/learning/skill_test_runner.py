"""Restricted text-only interpreter. Not a sandbox for arbitrary generated code."""
import time
import unicodedata

RUNNER_ID = "bounded_text_v1"
MAX_OPERATIONS = 8
MAX_CASES = 20
OPERATIONS = frozenset({"strip", "casefold", "normalize_nfc", "collapse_whitespace"})
MAX_INPUT = 4096
MAX_OUTPUT = 16384

def validate_artifact(artifact):
    if not isinstance(artifact, dict) or set(artifact) != {"operations", "cases"}:
        raise ValueError("Expected declarative operations and cases")
    ops, cases = artifact["operations"], artifact["cases"]
    if (not isinstance(ops, list) or not 1 <= len(ops) <= MAX_OPERATIONS
            or any(not isinstance(op, str) or op not in OPERATIONS for op in ops)):
        raise ValueError("Unsupported operation")
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise ValueError("Expected one to twenty test cases")
    for case in cases:
        if (not isinstance(case, dict) or set(case) != {"input", "expected"}
                or not isinstance(case["input"], str) or len(case["input"]) > MAX_INPUT
                or not isinstance(case["expected"], str) or len(case["expected"]) > MAX_OUTPUT):
            raise ValueError("Invalid test case")
    return {"operations": list(ops), "cases": [dict(c) for c in cases]}

def transform(operations, value):
    if (not isinstance(operations, list) or not 1 <= len(operations) <= MAX_OPERATIONS
            or any(not isinstance(op, str) or op not in OPERATIONS for op in operations)):
        raise ValueError("Unsupported operation")
    if not isinstance(value, str) or len(value) > MAX_INPUT:
        raise ValueError("Input limit exceeded")
    for op in operations:
        if op == "strip":
            value = value.strip()
        elif op == "casefold":
            value = value.casefold()
        elif op == "normalize_nfc":
            value = unicodedata.normalize("NFC", value)
        elif op == "collapse_whitespace":
            value = " ".join(value.split())
        if len(value) > MAX_OUTPUT:
            raise ValueError("Output limit exceeded")
    return value

def run_tests(artifact):
    artifact = validate_artifact(artifact)
    ops = artifact["operations"]
    results = []
    start = time.perf_counter_ns()
    for index, case in enumerate(artifact["cases"], 1):
        try:
            passed = transform(ops, case["input"]) == case["expected"]
        except ValueError:
            passed = False
        results.append({"case": index, "passed": passed})
    # Fixed boundary checks are not supplied by the model or administrator.
    fixed = []
    for name, sample in (("empty", ""), ("maximum_input", "A" * MAX_INPUT),
                         ("unicode", "বাংলা Café Straße"), ("literal_code", "__import__('os')")):
        try:
            output = transform(ops, sample)
            ok = isinstance(output, str) and len(output) <= MAX_OUTPUT
            if name == "empty":
                ok = ok and output == ""
        except ValueError:
            ok = False
        fixed.append({"check": name, "passed": ok})
    elapsed = time.perf_counter_ns() - start
    passed = all(r["passed"] for r in results + fixed)
    return {"schema_version": 1, "runner": RUNNER_ID,
            "status": "passed" if passed else "failed",
            "functional_cases": results, "boundary_checks": fixed,
            "elapsed_ns": elapsed, "arbitrary_code_executed": False,
            "proposal_requirements_verified": False, "installation_allowed": False,
            "limitations": ["Only allowlisted text transformations were executed.",
                            "Supplied cases may not cover the proposed skill requirements.",
                            "Elapsed time is a local observation, not a performance acceptance threshold."]}
