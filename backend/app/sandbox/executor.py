"""Isolated Python subprocess code runner with OOP class sequences, tree/cycle adapters, and POSIX limits."""

from __future__ import annotations

import asyncio
import copy
import json
import math
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.sandbox.ast_analyzer import analyze_python_code
from app.sandbox.problem_bank import ProblemSpec, get_problem

_HARNESS_SOURCE = '''
import bisect
import collections
import contextlib
import functools
import heapq
import io
import itertools
import json
import math
import operator
import re
import string
import sys
import time
import typing

try:
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
    try:
        mem_bytes = 512 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    except Exception:
        pass
except Exception:
    pass


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def _build_list_node(vals):
    dummy = ListNode(0)
    curr = dummy
    for v in vals:
        curr.next = ListNode(v)
        curr = curr.next
    return dummy.next


def _build_cyclic_list(vals, pos):
    if not vals:
        return None, []
    nodes = [ListNode(v) for v in vals]
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
    if isinstance(pos, int) and 0 <= pos < len(nodes):
        nodes[-1].next = nodes[pos]
    return nodes[0], nodes


def _dump_list_node(node):
    out = []
    steps = 0
    while node is not None:
        if steps > 10000:
            raise RuntimeError("Cycle detected in returned ListNode")
        out.append(node.val)
        node = node.next
        steps += 1
    return out


def _build_tree_node(vals):
    if not vals:
        return None
    root = TreeNode(vals[0])
    q = collections.deque([root])
    idx = 1
    while q and idx < len(vals):
        node = q.popleft()
        if idx < len(vals) and vals[idx] is not None:
            node.left = TreeNode(vals[idx])
            q.append(node.left)
        idx += 1
        if idx < len(vals) and vals[idx] is not None:
            node.right = TreeNode(vals[idx])
            q.append(node.right)
        idx += 1
    return root


def _dump_tree_node(root):
    if root is None:
        return []
    out = []
    q = collections.deque([root])
    steps = 0
    while q:
        steps += 1
        if steps > 10000:
            raise RuntimeError("Cycle detected in returned TreeNode")
        node = q.popleft()
        if node is None:
            out.append(None)
        else:
            out.append(node.val)
            q.append(node.left)
            q.append(node.right)
    while out and out[-1] is None:
        out.pop()
    return out


def _find_tree_node(root, target_val):
    if root is None:
        return None
    if root.val == target_val:
        return root
    left = _find_tree_node(root.left, target_val)
    return left if left is not None else _find_tree_node(root.right, target_val)


def _dump_flattened_right_spine(root):
    out = []
    curr = root
    steps = 0
    while curr is not None:
        steps += 1
        if steps > 10000:
            raise RuntimeError("Cycle detected in flattened tree")
        if curr.left is not None:
            raise RuntimeError(f"Expected node.left to be None at val={curr.val}")
        out.append(curr.val)
        curr = curr.right
    return out


def _run_single_case(ns, entry, raw_inputs, in_adapters, out_adapter):
    if out_adapter == "class_design":
        cls = ns.get(entry)
        if not isinstance(cls, type):
            raise RuntimeError(f"Class `{entry}` not found.")
        ops = raw_inputs["ops"]
        args = raw_inputs["args"]
        instance = cls(*copy.deepcopy(args[0]))
        trace_out = [None]
        for op_name, op_args in zip(ops[1:], args[1:]):
            method = getattr(instance, op_name)
            res = method(*copy.deepcopy(op_args))
            trace_out.append(res)
        return trace_out

    if out_adapter == "tree_codec":
        cls = ns.get(entry)
        if not isinstance(cls, type):
            raise RuntimeError(f"Class `{entry}` not found.")
        orig_root = _build_tree_node(raw_inputs["root"])
        ser = cls()
        deser = cls()
        encoded = ser.serialize(orig_root)
        if not isinstance(encoded, str):
            raise TypeError(f"Codec.serialize must return str, got {type(encoded).__name__}")
        rebuilt = deser.deserialize(encoded)
        return _dump_tree_node(rebuilt)

    fn = ns.get(entry)
    if not callable(fn):
        if "Solution" in ns and hasattr(ns["Solution"], entry):
            fn = getattr(ns["Solution"](), entry)
        else:
            raise RuntimeError(f"Function `{entry}` not found.")

    if out_adapter == "cyclic_list_entry":
        head, nodes = _build_cyclic_list(raw_inputs["head"], raw_inputs["pos"])
        ret = fn(head)
        if ret is None:
            return -1
        for idx, nd in enumerate(nodes):
            if ret is nd:
                return idx
        return -2

    if out_adapter == "tree_lca":
        root = _build_tree_node(raw_inputs["root"])
        p_node = _find_tree_node(root, raw_inputs["p"])
        q_node = _find_tree_node(root, raw_inputs["q"])
        ret = fn(root, p_node, q_node)
        return ret.val if isinstance(ret, TreeNode) else None

    if out_adapter == "tree_flatten":
        root = _build_tree_node(raw_inputs["root"])
        fn(root)
        return _dump_flattened_right_spine(root)

    if out_adapter == "in_place_arg0":
        call_kwargs = {k: copy.deepcopy(v) for k, v in raw_inputs.items()}
        first_key = next(iter(call_kwargs))
        fn(**call_kwargs)
        return call_kwargs[first_key]

    call_kwargs = {}
    for k, v in raw_inputs.items():
        kind = in_adapters.get(k)
        if kind == "list_node":
            call_kwargs[k] = _build_list_node(v)
        elif kind == "tree_node":
            call_kwargs[k] = _build_tree_node(v)
        else:
            call_kwargs[k] = copy.deepcopy(v)

    ret = fn(**call_kwargs)
    if out_adapter == "list_node":
        return _dump_list_node(ret)
    if out_adapter == "tree_node":
        return _dump_tree_node(ret)
    if out_adapter == "tuple":
        if not isinstance(ret, tuple):
            raise TypeError(f"Expected a tuple return (for example `return a, b`), got {type(ret).__name__}")
        return list(ret)
    return ret


def _main():
    import copy as _copy_mod
    globals()["copy"] = _copy_mod
    with open(sys.argv[1], "r", encoding="utf-8") as fh:
        payload = json.loads(fh.read())

    code = payload["code"]
    entry = payload["entry_point"]
    cases = payload["cases"]
    in_adapters = payload["input_adapters"]
    out_adapter = payload["output_adapter"]

    safe_builtins = {
        "abs": abs, "all": all, "any": any, "bin": bin, "bool": bool,
        "chr": chr, "dict": dict, "divmod": divmod, "enumerate": enumerate,
        "filter": filter, "float": float, "frozenset": frozenset, "hash": hash,
        "hex": hex, "int": int, "isinstance": isinstance, "issubclass": issubclass,
        "iter": iter, "len": len, "list": list, "map": map, "max": max,
        "min": min, "next": next, "object": object, "ord": ord, "pow": pow,
        "print": print, "property": property, "range": range, "repr": repr,
        "reversed": reversed, "round": round, "set": set, "slice": slice,
        "sorted": sorted, "staticmethod": staticmethod, "str": str, "sum": sum,
        "super": super, "tuple": tuple, "type": type, "zip": zip,
        "Exception": Exception, "ValueError": ValueError, "TypeError": TypeError,
        "IndexError": IndexError, "KeyError": KeyError, "RuntimeError": RuntimeError,
        "ZeroDivisionError": ZeroDivisionError, "StopIteration": StopIteration,
        "__build_class__": __build_class__,
        "__import__": __import__,
    }
    ns = {
        "__builtins__": safe_builtins,
        "__name__": "__sandbox__",
        "ListNode": ListNode,
        "TreeNode": TreeNode,
    }

    exec(compile(code, "<candidate>", "exec"), ns, ns)

    results = []
    for case in cases:
        buf = io.StringIO()
        t0 = time.perf_counter()
        err = None
        actual = None
        try:
            with contextlib.redirect_stdout(buf):
                actual = _run_single_case(
                    ns, entry, case["inputs"], in_adapters, out_adapter
                )
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        results.append({
            "actual": actual,
            "error": err,
            "stdout": buf.getvalue()[:500],
            "runtime_ms": dt_ms,
        })

    sys.stdout.write(json.dumps({"results": results}))


if __name__ == "__main__":
    _main()
'''


def _values_close(a: Any, b: Any, tol: float = 1e-5) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return all(_values_close(x, y, tol) for x, y in zip(a, b, strict=True))
    return a == b


def _compare_result(problem: ProblemSpec, inputs: dict[str, Any], actual: Any, expected: Any) -> bool:
    comp = problem.comparator
    if comp == "sorted_pair":
        return isinstance(actual, (list, tuple)) and len(actual) == 2 and sorted(actual) == sorted(expected)
    if comp == "set_unordered":
        try:
            return isinstance(actual, (list, tuple)) and len(actual) == len(expected) and set(actual) == set(expected)
        except TypeError:
            return False
    if comp == "sorted_nested":
        try:
            if not isinstance(actual, list) or len(actual) != len(expected):
                return False
            norm_a = sorted(tuple(sorted(x)) for x in actual)
            norm_e = sorted(tuple(sorted(x)) for x in expected)
            return norm_a == norm_e
        except Exception:
            return False
    if comp == "float_tol":
        return _values_close(actual, expected)
    if comp == "valid_palindrome_len":
        s = inputs.get("s", "")
        return (
            isinstance(actual, str)
            and len(actual) == len(expected)
            and actual == actual[::-1]
            and actual in s
        )
    if comp == "valid_topo_order":
        if expected == []:
            return actual == []
        n = inputs["num_courses"]
        prereqs = inputs["prerequisites"]
        if not isinstance(actual, list) or len(actual) != n or set(actual) != set(range(n)):
            return False
        pos = {course: idx for idx, course in enumerate(actual)}
        return all(pos[pre] < pos[crs] for crs, pre in prereqs)
    return _values_close(actual, expected)


async def execute_candidate_code(
    problem_slug: str,
    code: str,
    include_hidden: bool = False,
) -> dict[str, Any]:
    """Validate AST, execute candidate Python code in an isolated child process, and score tests."""
    problem = get_problem(problem_slug)
    if problem is None:
        return {
            "status": "error",
            "error": f"Unknown problem `{problem_slug}`.",
            "passed_count": 0,
            "total_count": 0,
            "runtime_ms": 0.0,
            "cases": [],
            "ast_analysis": {},
        }
    return await execute_problem_spec(problem, code, include_hidden=include_hidden)


async def execute_problem_spec(
    problem: ProblemSpec,
    code: str,
    include_hidden: bool = False,
) -> dict[str, Any]:
    """Validate AST and execute any ProblemSpec (studio problem or learn micro-drill) in the sandbox."""

    ast_report = analyze_python_code(code)
    if not ast_report.syntax_valid:
        return {
            "status": "syntax_error",
            "error": ast_report.error_message,
            "passed_count": 0,
            "total_count": len([c for c in problem.test_cases if include_hidden or not c.hidden]),
            "runtime_ms": 0.0,
            "cases": [],
            "ast_analysis": ast_report.to_dict(),
        }

    if not ast_report.is_safe:
        return {
            "status": "security_blocked",
            "error": ast_report.error_message,
            "passed_count": 0,
            "total_count": len([c for c in problem.test_cases if include_hidden or not c.hidden]),
            "runtime_ms": 0.0,
            "cases": [],
            "ast_analysis": ast_report.to_dict(),
        }

    selected_cases = [tc for tc in problem.test_cases if include_hidden or not tc.hidden]
    payload = {
        "code": code,
        "entry_point": problem.entry_point,
        "input_adapters": problem.input_adapters,
        "output_adapter": problem.output_adapter,
        "cases": [{"inputs": copy.deepcopy(tc.inputs)} for tc in selected_cases],
    }

    settings = get_settings()
    t_wall_start = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="camelcase_sbx_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        runner_file = tmp_path / "runner.py"
        input_file = tmp_path / "payload.json"
        runner_file.write_text(_HARNESS_SOURCE, encoding="utf-8")
        input_file.write_text(json.dumps(payload), encoding="utf-8")

        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-B",
            str(runner_file),
            str(input_file),
            cwd=tmp_dir,
            env={"PYTHONIOENCODING": "utf-8"},
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                proc.communicate(),
                timeout=settings.sandbox_timeout_seconds,
            )
        except TimeoutError:
            try:
                proc.kill()
                await proc.wait()
            except Exception:
                pass
            return {
                "status": "timeout",
                "error": f"Time Limit Exceeded ({settings.sandbox_timeout_seconds:.1f}s wall limit).",
                "passed_count": 0,
                "total_count": len(selected_cases),
                "runtime_ms": round((time.perf_counter() - t_wall_start) * 1000.0, 2),
                "cases": [],
                "ast_analysis": ast_report.to_dict(),
            }

    raw_out = stdout_bytes.decode("utf-8", errors="replace").strip()
    raw_err = stderr_bytes.decode("utf-8", errors="replace").strip()
    if not raw_out:
        return {
            "status": "runtime_error",
            "error": raw_err[:400] or "Execution terminated unexpectedly (check memory or recursion).",
            "passed_count": 0,
            "total_count": len(selected_cases),
            "runtime_ms": round((time.perf_counter() - t_wall_start) * 1000.0, 2),
            "cases": [],
            "ast_analysis": ast_report.to_dict(),
        }

    try:
        parsed = json.loads(raw_out)
    except json.JSONDecodeError:
        return {
            "status": "runtime_error",
            "error": raw_err[:400] or "Invalid runner output.",
            "passed_count": 0,
            "total_count": len(selected_cases),
            "runtime_ms": round((time.perf_counter() - t_wall_start) * 1000.0, 2),
            "cases": [],
            "ast_analysis": ast_report.to_dict(),
        }

    if "fatal" in parsed:
        return {
            "status": "runtime_error",
            "error": parsed["fatal"],
            "passed_count": 0,
            "total_count": len(selected_cases),
            "runtime_ms": 0.0,
            "cases": [],
            "ast_analysis": ast_report.to_dict(),
        }

    raw_results = parsed.get("results", [])
    case_reports: list[dict[str, Any]] = []
    passed = 0
    total_case_ms = 0.0
    has_runtime_err = False

    for idx, tc in enumerate(selected_cases):
        item = raw_results[idx] if idx < len(raw_results) else {"error": "Missing case result"}
        err = item.get("error")
        actual = item.get("actual")
        ok = False
        if err is None:
            ok = _compare_result(problem, tc.inputs, actual, tc.expected)
        else:
            has_runtime_err = True

        if ok:
            passed += 1
        total_case_ms += float(item.get("runtime_ms", 0.0))

        case_reports.append(
            {
                "index": idx + 1,
                "hidden": tc.hidden,
                "passed": ok,
                "inputs": {"hidden": True} if tc.hidden else tc.inputs,
                "expected": "(hidden)" if tc.hidden else tc.expected,
                "actual": "(hidden)" if (tc.hidden and not ok and err is None) else actual,
                "error": err,
                "stdout": item.get("stdout", ""),
                "runtime_ms": item.get("runtime_ms", 0.0),
            }
        )

    if passed == len(selected_cases):
        overall_status = "accepted"
    elif has_runtime_err:
        overall_status = "runtime_error"
    else:
        overall_status = "wrong_answer"

    return {
        "status": overall_status,
        "error": None,
        "passed_count": passed,
        "total_count": len(selected_cases),
        "runtime_ms": round(total_case_ms, 3),
        "optimal_time": problem.optimal_time,
        "optimal_space": problem.optimal_space,
        "cases": case_reports,
        "ast_analysis": ast_report.to_dict(),
    }
