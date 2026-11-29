"""Static Python AST security gate and asymptotic complexity estimator."""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from typing import Any

FORBIDDEN_MODULES: frozenset[str] = frozenset(
    {
        "os", "sys", "subprocess", "socket", "shutil", "pathlib", "urllib",
        "http", "ctypes", "multiprocessing", "threading", "pty", "resource",
        "signal", "importlib", "builtins", "inspect", "pickle", "marshal",
        "tempfile", "glob", "webbrowser", "asyncio",
    }
)

FORBIDDEN_CALLS: frozenset[str] = frozenset(
    {
        "eval", "exec", "compile", "open", "__import__", "input",
        "breakpoint", "globals", "locals", "vars", "getattr", "setattr", "delattr",
    }
)

ALLOWED_MODULES: frozenset[str] = frozenset(
    {
        "collections", "heapq", "bisect", "math", "functools",
        "itertools", "operator", "typing", "string", "re",
    }
)


@dataclass(slots=True)
class ASTAnalysisResult:
    """Structured summary of candidate Python AST safety and complexity patterns."""

    is_safe: bool
    syntax_valid: bool
    error_message: str | None = None
    functions: list[str] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    max_loop_depth: int = 0
    has_recursion: bool = False
    recursive_calls_per_body: int = 0
    has_memoization: bool = False
    uses_sorting: bool = False
    uses_heap: bool = False
    uses_binary_search_idiom: bool = False
    allocates_linear_containers: bool = False
    cyclomatic_complexity: int = 1
    estimated_time_complexity: str = "O(1)"
    estimated_space_complexity: str = "O(1)"
    observations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def analyze_python_code(source: str) -> ASTAnalysisResult:
    """Parse Python code, enforce sandbox safety rules, and infer structural Big-O."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return ASTAnalysisResult(
            is_safe=False,
            syntax_valid=False,
            error_message=f"SyntaxError on line {exc.lineno}: {exc.msg}",
        )

    violations: list[str] = []
    functions: list[str] = []
    classes: list[str] = []
    memoized_funcs: set[str] = set()
    uses_sorting = False
    uses_heap = False
    uses_bisect = False
    allocates_containers = False
    observations: list[str] = []
    complexity_branches = 1

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in FORBIDDEN_MODULES or root_mod not in ALLOWED_MODULES:
                    violations.append(f"Disallowed import: `{alias.name}`")
                if root_mod == "heapq":
                    uses_heap = True
                if root_mod == "bisect":
                    uses_bisect = True

        elif isinstance(node, ast.ImportFrom):
            root_mod = (node.module or "").split(".")[0]
            if root_mod in FORBIDDEN_MODULES or root_mod not in ALLOWED_MODULES:
                violations.append(f"Disallowed import from: `{node.module}`")
            if root_mod == "heapq":
                uses_heap = True
            if root_mod == "bisect":
                uses_bisect = True

        elif isinstance(node, ast.Attribute):
            if node.attr != "__init__" and node.attr.startswith("__") and node.attr.endswith("__"):
                violations.append(f"Disallowed dunder attribute access: `{node.attr}`")
            if node.attr == "sort":
                uses_sorting = True
            if node.attr in ("heappush", "heappop", "nlargest", "nsmallest"):
                uses_heap = True
            if node.attr in ("bisect_left", "bisect_right"):
                uses_bisect = True

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                fname = node.func.id
                if fname in FORBIDDEN_CALLS:
                    violations.append(f"Disallowed builtin call: `{fname}()`")
                if fname == "sorted":
                    uses_sorting = True
                if fname in ("heappush", "heappop"):
                    uses_heap = True
                if fname in ("bisect_left", "bisect_right"):
                    uses_bisect = True
                if fname in ("dict", "set", "defaultdict", "Counter", "deque"):
                    allocates_containers = True
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr in ("pop", "insert") and node.args:
                    first_arg = node.args[0]
                    if isinstance(first_arg, ast.Constant) and first_arg.value == 0:
                        observations.append(
                            "Detected `.pop(0)` or `.insert(0, ...)` which shifts a Python list in O(n); prefer `collections.deque`."
                        )

        elif isinstance(node, (ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)):
            allocates_containers = True

        elif isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp)):
            complexity_branches += 1
        elif isinstance(node, ast.BoolOp):
            complexity_branches += max(0, len(node.values) - 1)

    max_loop_depth = _compute_max_loop_depth(tree, current=0)

    has_recursion = False
    max_rec_calls = 0
    has_halving_loop = uses_bisect

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, ast.FunctionDef):
            functions.append(node.name)
            for dec in node.decorator_list:
                dec_name = ""
                if isinstance(dec, ast.Name):
                    dec_name = dec.id
                elif isinstance(dec, ast.Attribute):
                    dec_name = dec.attr
                elif isinstance(dec, ast.Call):
                    if isinstance(dec.func, ast.Name):
                        dec_name = dec.func.id
                    elif isinstance(dec.func, ast.Attribute):
                        dec_name = dec.func.attr
                if dec_name in ("cache", "lru_cache"):
                    memoized_funcs.add(node.name)

            rec_count = sum(
                1
                for sub in ast.walk(node)
                if sub is not node
                and isinstance(sub, ast.Call)
                and (
                    (isinstance(sub.func, ast.Name) and sub.func.id == node.name)
                    or (
                        isinstance(sub.func, ast.Attribute)
                        and isinstance(sub.func.value, ast.Name)
                        and sub.func.value.id == "self"
                        and sub.func.attr == node.name
                    )
                )
            )
            if rec_count > 0:
                has_recursion = True
                max_rec_calls = max(max_rec_calls, rec_count)

        elif isinstance(node, ast.While):
            body_src = ast.unparse(node)
            if "// 2" in body_src or ">> 1" in body_src:
                if "mid" in body_src or ("lo" in body_src and "hi" in body_src) or ("left" in body_src and "right" in body_src):
                    has_halving_loop = True

    src_lower = source.lower()
    has_memo = bool(memoized_funcs) or ("memo" in src_lower and ("in memo" in src_lower or "memo[" in src_lower))

    if violations:
        return ASTAnalysisResult(
            is_safe=False,
            syntax_valid=True,
            error_message="; ".join(sorted(set(violations))),
            functions=functions,
        )

    time_est, space_est = _infer_asymptotics(
        max_loop_depth=max_loop_depth,
        has_recursion=has_recursion,
        max_rec_calls=max_rec_calls,
        has_memo=has_memo,
        uses_sorting=uses_sorting,
        uses_heap=uses_heap,
        has_halving_loop=has_halving_loop,
        allocates_containers=allocates_containers,
        source=source,
    )

    if max_loop_depth >= 2 and not ("while" in src_lower and ("left" in src_lower or "stack" in src_lower)):
        observations.append(
            f"Nested loop depth {max_loop_depth} detected; check if hashing, two pointers, or a monotonic stack reduces time."
        )
    if has_recursion and max_rec_calls >= 2 and not has_memo and "left" not in src_lower:
        observations.append(
            "Branching recursion without memoization detected; overlapping subproblems may trigger exponential O(2^n) work."
        )

    return ASTAnalysisResult(
        is_safe=True,
        syntax_valid=True,
        functions=functions,
        classes=classes,
        max_loop_depth=max_loop_depth,
        has_recursion=has_recursion,
        recursive_calls_per_body=max_rec_calls,
        has_memoization=has_memo,
        uses_sorting=uses_sorting,
        uses_heap=uses_heap,
        uses_binary_search_idiom=has_halving_loop,
        allocates_linear_containers=allocates_containers,
        cyclomatic_complexity=complexity_branches,
        estimated_time_complexity=time_est,
        estimated_space_complexity=space_est,
        observations=observations,
    )


def _compute_max_loop_depth(node: ast.AST, current: int) -> int:
    is_loop = isinstance(node, (ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))
    nxt = current + (1 if is_loop else 0)
    best = nxt
    for child in ast.iter_child_nodes(node):
        best = max(best, _compute_max_loop_depth(child, nxt))
    return best


def _infer_asymptotics(
    *,
    max_loop_depth: int,
    has_recursion: bool,
    max_rec_calls: int,
    has_memo: bool,
    uses_sorting: bool,
    uses_heap: bool,
    has_halving_loop: bool,
    allocates_containers: bool,
    source: str,
) -> tuple[str, str]:
    src = source.lower()
    amortized_two_ptr = (
        max_loop_depth == 2
        and "while" in src
        and any(tok in src for tok in ("left +=", "stack.pop", "dq.pop", "queue.popleft"))
    )

    if has_recursion and max_rec_calls >= 2 and not has_memo:
        if ".left" in src and ".right" in src:
            time_est = "O(n)"
            space_est = "O(h)"
        else:
            time_est = "O(2^n)"
            space_est = "O(n)"
    elif has_recursion and has_memo:
        time_est = "O(n^2)" if max_loop_depth >= 1 else "O(n)"
        space_est = "O(n)"
    elif max_loop_depth >= 3:
        time_est = f"O(n^{max_loop_depth})"
        space_est = "O(n)" if allocates_containers else "O(1)"
    elif max_loop_depth == 2 and not amortized_two_ptr:
        if has_halving_loop and ("for " in src or "sum(" in src):
            time_est = "O(n log M)"
        else:
            time_est = "O(n^2)"
        space_est = "O(n)" if allocates_containers else "O(1)"
    elif uses_sorting:
        time_est = "O(n log n)"
        space_est = "O(n)"
    elif uses_heap and max_loop_depth >= 1:
        time_est = "O(n log k)" if "len(" in src and ">" in src else "O(n log n)"
        space_est = "O(n)"
    elif has_halving_loop and max_loop_depth == 1:
        time_est = "O(log n)"
        space_est = "O(1)"
    elif max_loop_depth >= 1 or has_recursion:
        time_est = "O(n)"
        space_est = "O(n)" if (allocates_containers or has_recursion) else "O(1)"
    else:
        time_est = "O(1)"
        space_est = "O(1)"

    return time_est, space_est
