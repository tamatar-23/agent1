"""Unit and security tests for the Python AST analyzer and isolated subprocess sandbox."""

from __future__ import annotations

import pytest

from app.sandbox.ast_analyzer import analyze_python_code
from app.sandbox.executor import execute_candidate_code
from app.sandbox.problem_bank import PROBLEMS


class TestASTSecurityAndComplexity:
    @pytest.mark.parametrize(
        "malicious_snippet",
        [
            "import os\ndef two_sum(nums, target): return os.listdir('.')",
            "import subprocess\ndef two_sum(nums, target): subprocess.run(['id'])",
            "from pathlib import Path\ndef two_sum(nums, target): return []",
            "def two_sum(nums, target): return open('/etc/passwd').read()",
            "def two_sum(nums, target): return eval('1+1')",
            "def two_sum(nums, target): return __import__('os').system('ls')",
            "def two_sum(nums, target): return ().__class__.__bases__",
        ],
    )
    def test_blocks_dangerous_imports_calls_and_dunders(self, malicious_snippet: str):
        report = analyze_python_code(malicious_snippet)
        assert report.syntax_valid is True
        assert report.is_safe is False
        assert report.error_message is not None

    def test_reports_syntax_errors_cleanly(self):
        report = analyze_python_code("def broken(:\n    pass")
        assert report.syntax_valid is False
        assert report.is_safe is False
        assert "SyntaxError" in (report.error_message or "")

    def test_estimates_quadratic_nested_loops(self):
        src = (
            "def two_sum(nums, target):\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return [i, j]\n"
        )
        rep = analyze_python_code(src)
        assert rep.is_safe is True
        assert rep.max_loop_depth == 2
        assert rep.estimated_time_complexity == "O(n^2)"

    def test_estimates_exponential_vs_memoized_recursion(self):
        exp_src = (
            "def fib(n):\n"
            "    if n <= 1: return n\n"
            "    return fib(n - 1) + fib(n - 2)\n"
        )
        memo_src = (
            "from functools import cache\n"
            "@cache\n"
            "def fib(n):\n"
            "    if n <= 1: return n\n"
            "    return fib(n - 1) + fib(n - 2)\n"
        )
        assert analyze_python_code(exp_src).estimated_time_complexity == "O(2^n)"
        assert analyze_python_code(memo_src).estimated_time_complexity == "O(n)"

    def test_flags_list_pop_zero_antipattern(self):
        src = "def bfs(q):\n    while q:\n        q.pop(0)\n"
        rep = analyze_python_code(src)
        assert any("pop(0)" in obs for obs in rep.observations)


class TestProblemBankIntegrity:
    def test_curated_pattern_problems_present(self):
        assert len(PROBLEMS) == 48
        slugs = [p.slug for p in PROBLEMS]
        assert len(slugs) == len(set(slugs))
        for prob in PROBLEMS:
            assert len(prob.hints) == 3
            assert len(prob.test_cases) >= 2
            assert any(tc.hidden for tc in prob.test_cases)


@pytest.mark.asyncio
class TestIsolatedExecutor:
    async def test_accepts_optimal_two_sum(self):
        sol = (
            "def two_sum(nums: list[int], target: int) -> list[int]:\n"
            "    seen = {}\n"
            "    for i, x in enumerate(nums):\n"
            "        if target - x in seen:\n"
            "            return [seen[target - x], i]\n"
            "        seen[x] = i\n"
            "    return []\n"
        )
        res = await execute_candidate_code("two-sum", sol, include_hidden=True)
        assert res["status"] == "accepted"
        assert res["passed_count"] == res["total_count"] == 6

    async def test_detects_wrong_answer(self):
        sol = "def two_sum(nums, target):\n    return [0, 0]\n"
        res = await execute_candidate_code("two-sum", sol, include_hidden=False)
        assert res["status"] == "wrong_answer"
        assert res["passed_count"] == 0

    async def test_executes_linked_list_adapter(self):
        sol = (
            "def reverse_list(head):\n"
            "    prev = None\n"
            "    curr = head\n"
            "    while curr:\n"
            "        nxt = curr.next\n"
            "        curr.next = prev\n"
            "        prev = curr\n"
            "        curr = nxt\n"
            "    return prev\n"
        )
        res = await execute_candidate_code("reverse-linked-list", sol, include_hidden=True)
        assert res["status"] == "accepted"
        assert res["passed_count"] == 4

    async def test_executes_tree_node_adapter(self):
        sol = (
            "def is_valid_bst(root) -> bool:\n"
            "    def ok(node, lo, hi):\n"
            "        if not node: return True\n"
            "        if not (lo < node.val < hi): return False\n"
            "        return ok(node.left, lo, node.val) and ok(node.right, node.val, hi)\n"
            "    return ok(root, float('-inf'), float('inf'))\n"
        )
        res = await execute_candidate_code("validate-binary-search-tree", sol, include_hidden=True)
        assert res["status"] == "accepted"

    async def test_validates_topological_order_comparator(self):
        sol = (
            "from collections import deque\n"
            "def find_order(num_courses: int, prerequisites: list[list[int]]) -> list[int]:\n"
            "    adj = [[] for _ in range(num_courses)]\n"
            "    indeg = [0] * num_courses\n"
            "    for c, p in prerequisites:\n"
            "        adj[p].append(c)\n"
            "        indeg[c] += 1\n"
            "    q = deque(i for i in range(num_courses) if indeg[i] == 0)\n"
            "    order = []\n"
            "    while q:\n"
            "        u = q.popleft()\n"
            "        order.append(u)\n"
            "        for v in adj[u]:\n"
            "            indeg[v] -= 1\n"
            "            if indeg[v] == 0: q.append(v)\n"
            "    return order if len(order) == num_courses else []\n"
        )
        res = await execute_candidate_code("course-schedule-order", sol, include_hidden=True)
        assert res["status"] == "accepted"

    async def test_kills_infinite_loop_on_timeout(self):
        sol = "def two_sum(nums, target):\n    while True:\n        pass\n"
        res = await execute_candidate_code("two-sum", sol, include_hidden=False)
        assert res["status"] == "timeout"

    async def test_blocks_unsafe_code_before_subprocess(self):
        sol = "import socket\ndef two_sum(nums, target): return [0, 1]\n"
        res = await execute_candidate_code("two-sum", sol, include_hidden=False)
        assert res["status"] == "security_blocked"

    async def test_executes_oop_lru_cache_class_runner(self):
        sol = (
            "from collections import OrderedDict\n"
            "class LRUCache:\n"
            "    def __init__(self, capacity: int) -> None:\n"
            "        self.cap = capacity\n"
            "        self.od = OrderedDict()\n"
            "    def get(self, key: int) -> int:\n"
            "        if key not in self.od: return -1\n"
            "        self.od.move_to_end(key)\n"
            "        return self.od[key]\n"
            "    def put(self, key: int, value: int) -> None:\n"
            "        if key in self.od: self.od.move_to_end(key)\n"
            "        self.od[key] = value\n"
            "        if len(self.od) > self.cap: self.od.popitem(last=False)\n"
        )
        res = await execute_candidate_code("lru-cache", sol, include_hidden=True)
        assert res["status"] == "accepted"

    async def test_executes_oop_trie_and_median_finder(self):
        trie_sol = (
            "class Trie:\n"
            "    def __init__(self):\n"
            "        self.root = {}\n"
            "    def insert(self, word: str) -> None:\n"
            "        n = self.root\n"
            "        for ch in word: n = n.setdefault(ch, {})\n"
            "        n['$'] = True\n"
            "    def search(self, word: str) -> bool:\n"
            "        n = self.root\n"
            "        for ch in word:\n"
            "            if ch not in n: return False\n"
            "            n = n[ch]\n"
            "        return '$' in n\n"
            "    def starts_with(self, prefix: str) -> bool:\n"
            "        n = self.root\n"
            "        for ch in prefix:\n"
            "            if ch not in n: return False\n"
            "            n = n[ch]\n"
            "        return True\n"
        )
        t_res = await execute_candidate_code("implement-trie", trie_sol, include_hidden=True)
        assert t_res["status"] == "accepted"

        med_sol = (
            "import heapq\n"
            "class MedianFinder:\n"
            "    def __init__(self):\n"
            "        self.lo, self.hi = [], []\n"
            "    def add_num(self, num: int) -> None:\n"
            "        heapq.heappush(self.lo, -num)\n"
            "        heapq.heappush(self.hi, -heapq.heappop(self.lo))\n"
            "        if len(self.hi) > len(self.lo):\n"
            "            heapq.heappush(self.lo, -heapq.heappop(self.hi))\n"
            "    def find_median(self) -> float:\n"
            "        return float(-self.lo[0]) if len(self.lo) > len(self.hi) else (-self.lo[0] + self.hi[0]) / 2.0\n"
        )
        m_res = await execute_candidate_code("median-from-data-stream", med_sol, include_hidden=True)
        assert m_res["status"] == "accepted"

    async def test_executes_tree_codec_lca_and_cycle_entry_harnesses(self):
        codec_sol = (
            "class Codec:\n"
            "    def serialize(self, root) -> str:\n"
            "        out = []\n"
            "        def dfs(n):\n"
            "            if not n: out.append('#'); return\n"
            "            out.append(str(n.val)); dfs(n.left); dfs(n.right)\n"
            "        dfs(root)\n"
            "        return ','.join(out)\n"
            "    def deserialize(self, data: str):\n"
            "        it = iter(data.split(','))\n"
            "        def dfs():\n"
            "            tok = next(it)\n"
            "            if tok == '#': return None\n"
            "            nd = TreeNode(int(tok))\n"
            "            nd.left = dfs(); nd.right = dfs()\n"
            "            return nd\n"
            "        return dfs()\n"
        )
        c_res = await execute_candidate_code("serialize-deserialize-tree", codec_sol, include_hidden=True)
        assert c_res["status"] == "accepted"

        lca_sol = (
            "def lowest_common_ancestor(root, p, q):\n"
            "    if not root or root is p or root is q: return root\n"
            "    l = lowest_common_ancestor(root.left, p, q)\n"
            "    r = lowest_common_ancestor(root.right, p, q)\n"
            "    return root if (l and r) else (l or r)\n"
        )
        l_res = await execute_candidate_code("lowest-common-ancestor", lca_sol, include_hidden=True)
        assert l_res["status"] == "accepted"

        cyc_sol = (
            "def detect_cycle(head):\n"
            "    s = f = head\n"
            "    while f and f.next:\n"
            "        s, f = s.next, f.next.next\n"
            "        if s is f:\n"
            "            p = head\n"
            "            while p is not s: p, s = p.next, s.next\n"
            "            return p\n"
            "    return None\n"
        )
        cy_res = await execute_candidate_code("linked-list-cycle-entry", cyc_sol, include_hidden=True)
        assert cy_res["status"] == "accepted"
