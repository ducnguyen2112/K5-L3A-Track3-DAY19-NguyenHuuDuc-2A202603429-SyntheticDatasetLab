"""Compare executed result tables, never SQL strings; every database must pass."""
from collections import Counter
import re
from .environment import QueryRejected, database_paths, run_readonly


def extract_sql(raw):
    if not isinstance(raw, str):
        return ""
    text = raw.strip()
    fenced = re.fullmatch(r"```(?:sql|sqlite)?\s*\n(.*?)\n```", text, flags=re.I | re.S)
    return fenced.group(1).strip() if fenced else text


def same_result(expected, actual, ordered=False):
    if expected["columns"] != actual["columns"]:
        return False
    erows = [tuple(row) for row in expected["rows"]]
    arows = [tuple(row) for row in actual["rows"]]
    return erows == arows if ordered else Counter(erows) == Counter(arows)


def verify(task, raw_output, paths=None):
    sql = extract_sql(raw_output)
    if not sql:
        return {"passed": False, "reason": "empty_sql", "checks": []}
    checks = []
    for path in database_paths() if paths is None else paths:
        try:
            expected = run_readonly(path, task["reference_sql"])
        except QueryRejected as exc:
            raise RuntimeError(f"Broken reference {task['task_id']} on {path.name}: {exc}") from exc
        try:
            actual = run_readonly(path, sql)
            matched = same_result(expected, actual, task["ordered"])
            check = {"database": path.name, "passed": matched,
                     "reason": "match" if matched else "result_mismatch",
                     "expected_rows": len(expected["rows"]), "actual_rows": len(actual["rows"])}
        except QueryRejected as exc:
            check = {"database": path.name, "passed": False, "reason": exc.code, "detail": str(exc)}
        checks.append(check)
    if not checks:
        raise ValueError("Verification needs at least one database")
    failures = [c for c in checks if not c["passed"]]
    return {"passed": not failures, "reason": failures[0]["reason"] if failures else "match", "checks": checks}