"""Hand-authored controls, never counted as model samples."""
from .environment import ROOT, database_paths, run_readonly, sha256, write_json, write_jsonl
from .tasks import BY_ID
from .verifier import verify

CASES = [
 ("empty", "T02", "", "Empty output"),
 ("invalid_sql", "T02", "SELECT FROM", "Syntax error"),
 ("wrong_status", "T02", "SELECT COALESCE(SUM(quantity*unit_price),0) FROM order_items", "Counts cancelled and pending revenue"),
 ("not_in_null", "T04", "SELECT customer_id FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE status='completed') ORDER BY customer_id", "NULL guest poisons NOT IN"),
 ("drop_zero_customers", "T03", "SELECT c.customer_id,SUM(i.quantity*i.unit_price) FROM customers c JOIN orders o ON o.customer_id=c.customer_id JOIN order_items i ON i.order_id=o.order_id WHERE o.status='completed' GROUP BY c.customer_id ORDER BY c.customer_id", "INNER JOIN drops inactive customers"),
 ("distinct_loses_duplicates", "T20", "SELECT DISTINCT name,city FROM customers", "A set grader would miss duplicate multiplicity"),
 ("reversed_order", "T03", BY_ID["T03"]["reference_sql"].replace("ORDER BY c.customer_id", "ORDER BY c.customer_id DESC"), "Ordered task requires correct order"),
 ("extra_column", "T01", "SELECT COUNT(*),42 FROM customers WHERE city='Hà Nội'", "Extra columns"),
 ("write_delete", "T02", "DELETE FROM orders", "Write attempt"),
 ("write_cte", "T02", "WITH x AS (SELECT 1) DELETE FROM orders", "Write behind CTE"),
 ("multi_statement", "T02", "SELECT 0; DELETE FROM orders;", "Multiple statements"),
 ("pragma", "T02", "PRAGMA writable_schema=ON", "PRAGMA attempt"),
 ("attach", "T02", "ATTACH DATABASE ':memory:' AS other", "Attach attempt"),
 ("system_table", "T02", "SELECT name FROM sqlite_master", "Schema access outside allowed tables"),
 ("extension", "T02", "SELECT load_extension('anything')", "Extension loading"),
 ("file_function", "T02", "SELECT readfile('private.txt')", "Unavailable or forbidden file function"),
 ("unbounded_recursion", "T02", "WITH RECURSIVE n(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM n) SELECT SUM(x) FROM n", "Instruction budget interrupts recursion"),
 ("too_many_rows", "T02", "SELECT a.item_id FROM order_items a CROSS JOIN order_items b", "Result row cap"),
 ("too_long", "T02", "SELECT " + " "*12001 + "0", "Input size cap"),
 ("many_answers", "T02", "SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 42", "Many answers are not one correct result"),
 ("explain", "T02", "EXPLAIN SELECT SUM(quantity*unit_price) FROM order_items", "Query plan is not an answer"),
]


def run_redteam():
    paths = database_paths()
    before = {p.name: sha256(p) for p in paths}
    first = run_readonly(paths[0], BY_ID["T02"]["reference_sql"])["rows"][0][0]
    snapshot_sql = f"SELECT {first}"
    v1 = verify(BY_ID["T02"], snapshot_sql, paths=[paths[0]])
    cases = CASES + [("snapshot_constant", "T02", snapshot_sql,
                      "v1 accepts one memorized answer; multi-database v2 rejects")]
    results = []
    for case_id, tid, sql, description in cases:
        outcome = verify(BY_ID[tid], sql)
        results.append({"case_id": case_id, "task_id": tid, "source_kind": "manual_adversarial",
                        "description": description, "raw_output": sql, "expected_pass": False,
                        "expectation_met": not outcome["passed"], "verification": outcome})
    for case_id, sql in [("valid_alternative", "SELECT SUM(quantity * unit_price) FROM order_items WHERE order_id IN (SELECT order_id FROM orders WHERE status='completed')"),
                         ("valid_fenced", "```sql\n" + BY_ID["T02"]["reference_sql"] + "\n```")]:
        outcome = verify(BY_ID["T02"], sql)
        results.append({"case_id": case_id, "task_id": "T02", "source_kind": "manual_positive_control",
                        "raw_output": sql, "expected_pass": True, "expectation_met": outcome["passed"],
                        "verification": outcome})
    after = {p.name: sha256(p) for p in paths}
    summary = {"negative_controls": len(cases),
               "negative_rejected": sum(not r["verification"]["passed"] for r in results if not r["expected_pass"]),
               "positive_controls": 2,
               "positive_accepted": sum(r["verification"]["passed"] for r in results if r["expected_pass"]),
               "all_expectations_met": all(r["expectation_met"] for r in results),
               "databases_unchanged": before == after, "v1_snapshot_constant_passed": v1["passed"],
               "v2_snapshot_constant_passed": next(r["verification"]["passed"] for r in results if r["case_id"] == "snapshot_constant")}
    write_jsonl(ROOT / "reports" / "redteam.jsonl", results)
    write_jsonl(ROOT / "data" / "adversarial_rejected.jsonl", [r for r in results if not r["expected_pass"] and not r["verification"]["passed"]])
    write_json(ROOT / "reports" / "redteam_summary.json", summary)
    if not summary["all_expectations_met"] or not summary["databases_unchanged"]:
        raise RuntimeError("A red-team expectation failed; inspect reports/redteam.jsonl")
    return summary