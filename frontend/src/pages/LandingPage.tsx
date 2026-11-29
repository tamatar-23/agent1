import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ThemeIconButton } from '../components/ThemeIconButton';
import { Wordmark } from '../components/Wordmark';
import type { ThemeMode } from '../lib/types';

interface LandingPageProps {
  theme: ThemeMode;
  onToggleTheme: () => void;
}

const PREVIEW_PROBLEMS = [
  {
    id: 'two-sum',
    label: '01 · Two Sum',
    topic: 'Arrays & Hashing',
    bound: 'O(n) time · O(n) space',
    code: `def two_sum(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for idx, val in enumerate(nums):
        need = target - val
        if need in seen:
            return [seen[need], idx]
        seen[val] = idx
    return []`,
    verdict: 'Accepted · 6/6 cases · 0.42 ms',
    ast: 'Loop depth 1 · Dict allocation · Estimated O(n) time',
    note: 'Query target - val before inserting val so duplicate elements at distinct indices never collide [1].',
  },
  {
    id: 'koko',
    label: '11 · Koko Eating Bananas',
    topic: 'Binary Search',
    bound: 'O(n log M) time · O(1) space',
    code: `def min_eating_speed(piles: list[int], h: int) -> int:
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        if sum((p + mid - 1) // mid for p in piles) <= h:
            hi = mid
        else:
            lo = mid + 1
    return lo`,
    verdict: 'Accepted · 5/5 cases · 0.61 ms',
    ast: 'Halving boundary loop · Inner generator · Estimated O(n log M)',
    note: 'Feasibility transitions monotonically once from False to True; keeping hi = mid preserves the boundary [1].',
  },
  {
    id: 'coin',
    label: '16 · Coin Change',
    topic: 'Dynamic Programming',
    bound: 'O(A * C) time · O(A) space',
    code: `def coin_change(coins: list[int], amount: int) -> int:
    inf = amount + 1
    dp = [0] + [inf] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
    return dp[amount] if dp[amount] <= amount else -1`,
    verdict: 'Accepted · 5/5 cases · 1.84 ms',
    ast: 'Loop depth 2 · Bottom-up table · Estimated O(n^2)',
    note: 'Greedy largest-coin selection fails on [1, 3, 4] for amount 6 (4+1+1 vs 3+3); bottom-up DP solves every prefix [1].',
  },
];

export function LandingPage({ theme, onToggleTheme }: LandingPageProps) {
  const [activePreview, setActivePreview] = useState(0);
  const current = PREVIEW_PROBLEMS[activePreview];

  return (
    <div className="bg-[var(--bg)] text-[var(--ink)]">
      {/* Screen 1: Hero + Live Studio Frame */}
      <section className="min-h-[100svh] flex flex-col justify-between border-b border-[var(--line)] py-6">
        <header className="cc-wrap flex items-center justify-between">
          <Wordmark to="/" size="md" />
          <nav className="flex items-center gap-6 text-[0.85rem]">
            <a
              href="#method"
              className="text-[var(--muted)] hover:text-[var(--ink)] no-underline hidden sm:inline"
            >
              Method
            </a>
            <a
              href="#curriculum"
              className="text-[var(--muted)] hover:text-[var(--ink)] no-underline hidden sm:inline"
            >
              Curriculum
            </a>
            <ThemeIconButton theme={theme} onToggle={onToggleTheme} />
            <Link to="/studio" className="cc-btn-primary py-2 px-4">
              Open studio
            </Link>
          </nav>
        </header>

        <div className="cc-wrap my-auto py-8 cc-enter">
          <div className="max-w-[720px] mb-8">
            <h1 className="font-display font-semibold text-[clamp(2.15rem,4.6vw,3.65rem)] leading-[1.06] m-0 mb-4">
              Algorithm practice built around formal{' '}
              <span className="font-editorial font-normal text-[1.08em]">invariants</span>.
            </h1>
            <p className="text-[1rem] text-[var(--muted)] max-w-[600px] m-0 mb-6 leading-[1.6]">
              Execute Python against 48 hidden test suites across 47 interview patterns, inspect
              AST complexity bounds, and search 30 reference guides indexed with PostgreSQL
              pgvector and Okapi BM25.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link to="/studio" className="cc-btn-primary">
                Open studio
              </Link>
              <a href="#method" className="cc-btn-ghost">
                Inspect retrieval
              </a>
            </div>
          </div>

          {/* Real interactive studio preview frame */}
          <div
            data-visual="studio-frame"
            className="border border-[var(--line-strong)] bg-[var(--surface)] rounded-[4px] overflow-hidden"
          >
            <div className="h-[38px] px-4 border-b border-[var(--line)] flex items-center justify-between gap-4 bg-[var(--bg)]">
              <div className="flex items-center gap-2 overflow-x-auto">
                {PREVIEW_PROBLEMS.map((item, idx) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActivePreview(idx)}
                    className={`font-display text-[0.78rem] px-2.5 py-1 rounded-[3px] border cursor-pointer shrink-0 ${
                      idx === activePreview
                        ? 'border-[var(--line-strong)] bg-[var(--surface-2)] text-[var(--ink)] font-medium'
                        : 'border-transparent bg-transparent text-[var(--muted)]'
                    }`}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
              <span className="font-mono text-[0.73rem] text-[var(--muted)] hidden md:inline">
                {current.topic} · {current.bound}
              </span>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-[var(--line)]">
              <div className="lg:col-span-7 p-4 bg-[var(--bg)]">
                <pre className="m-0 font-mono text-[0.78rem] leading-[1.58] text-[var(--ink)] overflow-x-auto">
                  <code>{current.code}</code>
                </pre>
              </div>
              <div className="lg:col-span-5 p-4 flex flex-col justify-between gap-4 bg-[var(--surface)]">
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between font-mono text-[0.75rem]">
                    <span style={{ color: 'var(--pass)' }}>{current.verdict}</span>
                  </div>
                  <div className="font-mono text-[0.74rem] text-[var(--muted)] border-t border-[var(--line)] pt-2.5">
                    AST: {current.ast}
                  </div>
                  <p className="text-[0.83rem] text-[var(--ink)] m-0 pt-1 leading-[1.55]">
                    {current.note}
                  </p>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-[var(--line)] text-[0.75rem] text-[var(--muted)]">
                  <span className="font-mono">concept_rag · RRF + MMR</span>
                  <Link
                    to={`/studio?problem=${current.id === 'koko' ? 'koko-eating-bananas' : current.id === 'coin' ? 'coin-change' : 'two-sum'}`}
                    className="text-[var(--ink)] no-underline font-display font-medium hover:underline"
                  >
                    Open in editor
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="cc-wrap" />
      </section>

      {/* Screen 2: Execution Gate & Hybrid Retrieval */}
      <section
        id="method"
        className="min-h-[100svh] flex items-center border-b border-[var(--line)] py-16"
      >
        <div className="cc-wrap space-y-10">
          <div className="max-w-[640px]">
            <h2 className="font-display font-semibold text-[clamp(1.7rem,3.1vw,2.5rem)] leading-[1.12] m-0 mb-3">
              Verify execution and{' '}
              <span className="font-editorial font-normal text-[1.08em]">citations</span> in one
              pass.
            </h2>
            <p className="text-[0.95rem] text-[var(--muted)] m-0">
              Static Python AST checks run before child-process execution, while a nine-node
              LangGraph pipeline grounds every coaching note in retrieved sections.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-6 flex flex-col justify-between gap-6">
              <div>
                <h3 className="font-display text-[1.08rem] font-semibold m-0 mb-2">
                  Isolated Subprocess & AST Gate
                </h3>
                <p className="text-[0.88rem] text-[var(--muted)] m-0">
                  Candidate code parses through stdlib AST to block unsafe modules, count nested
                  loops, and run under POSIX CPU and memory ceilings.
                </p>
              </div>
              <div className="border border-[var(--line)] bg-[var(--bg)] rounded-[3px] p-4 font-mono text-[0.76rem] space-y-1.5">
                <div className="text-[var(--muted)]">python3 -I -B runner.py (RLIMIT_CPU=3s)</div>
                <div>max_loop_depth: 1 | recursion: False</div>
                <div>estimated_bounds: O(n) time, O(n) space</div>
                <div style={{ color: 'var(--pass)' }}>status: accepted (6/6 passed in 0.48 ms)</div>
              </div>
            </div>

            <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-6 flex flex-col justify-between gap-6">
              <div>
                <h3 className="font-display text-[1.08rem] font-semibold m-0 mb-2">
                  pgvector + Okapi BM25 Rank Fusion
                </h3>
                <p className="text-[0.88rem] text-[var(--muted)] m-0">
                  Dense cosine vectors capture phrasing while BM25 preserves exact complexity
                  tokens such as O(n log k), fused with MMR deduplication.
                </p>
              </div>
              <div className="border border-[var(--line)] bg-[var(--bg)] rounded-[3px] p-4 font-mono text-[0.76rem] space-y-1.5">
                <div className="text-[var(--muted)]">Query: O(n log k) bounded min-heap vs sort</div>
                <div>[1] Heaps &gt; Top-K Merge · dense #2 · bm25 #1 · rrf 0.0165</div>
                <div>[2] Stdlib &gt; heapq Costs · dense #4 · bm25 #2 · rrf 0.0158</div>
                <div style={{ color: 'var(--accent)' }}>hallucination_guard: 0.94 grounded</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Screen 3: Prerequisite Curriculum & Close */}
      <section
        id="curriculum"
        className="min-h-[100svh] flex flex-col justify-between py-16"
      >
        <div />

        <div className="cc-wrap space-y-10">
          <div className="max-w-[640px]">
            <h2 className="font-display font-semibold text-[clamp(1.7rem,3.1vw,2.5rem)] leading-[1.12] m-0 mb-3">
              Sixteen domains scheduled by{' '}
              <span className="font-editorial font-normal text-[1.08em]">dependency</span>.
            </h2>
            <p className="text-[0.95rem] text-[var(--muted)] m-0">
              Every submission updates SM-2 spaced repetition intervals in PostgreSQL and opens
              downstream graph, design, greedy, and dynamic programming patterns.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ['Tier 0-1 · Foundations', 'Asymptotic Bounds, Prefix Sums, Hash Tables'],
              ['Tier 2-3 · Linear & Pointers', 'Two Pointers, Sliding Window, Linked Lists, Monotonic Deques'],
              ['Tier 4-5 · Trees & Graphs', 'Binary Trees, BST Bounds, Bounded Heaps, BFS/DFS, Union-Find'],
              ['Tier 6 · Optimization', 'Kahn Topological Sort, Dijkstra, 1D/2D Knapsack Recurrences'],
            ].map(([tier, topics]) => (
              <div
                key={tier}
                className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-5"
              >
                <div className="font-mono text-[0.74rem] text-[var(--accent)] mb-2">{tier}</div>
                <div className="font-display text-[0.92rem] font-medium leading-snug">
                  {topics}
                </div>
              </div>
            ))}
          </div>

          <div className="pt-2">
            <Link to="/studio" className="cc-btn-primary">
              Open studio
            </Link>
          </div>
        </div>

        <footer className="cc-wrap pt-12 border-t border-[var(--line)] flex flex-wrap items-center justify-between gap-4 text-[0.78rem] text-[var(--muted)]">
          <div className="flex items-center gap-4">
            <span className="font-display font-semibold text-[var(--ink)]">camelCase</span>
            <span>2026</span>
            <span>MIT License</span>
          </div>
          <div className="flex items-center gap-5">
            <Link to="/studio" className="text-[var(--muted)] hover:text-[var(--ink)] no-underline">
              Studio
            </Link>
            <a
              href="#method"
              className="text-[var(--muted)] hover:text-[var(--ink)] no-underline"
            >
              Architecture
            </a>
          </div>
        </footer>
      </section>
    </div>
  );
}
