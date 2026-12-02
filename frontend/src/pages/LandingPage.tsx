import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ReadinessPieMenu } from '../components/ReadinessPieMenu';
import { ThemeIconButton } from '../components/ThemeIconButton';
import { Wordmark } from '../components/Wordmark';
import { fetchMastery, initWorkspaceSession } from '../lib/api';
import type { CurriculumSnapshot, ThemeMode, UserProfile } from '../lib/types';

interface LandingPageProps {
  theme: ThemeMode;
  onToggleTheme: () => void;
}

const PREVIEW_PROBLEMS = [
  {
    id: 'two-sum',
    slug: 'two-sum',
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
    ast: 'Single loop · Hash map lookup · O(n) time',
    note: 'Check target - val before storing val so duplicate numbers at distinct indices never overwrite each other.',
  },
  {
    id: 'koko',
    slug: 'koko-eating-bananas',
    label: '11 · Koko Eating Bananas',
    topic: 'Binary Search on Answer',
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
    ast: 'Halving search range · Constant extra memory · O(n log M)',
    note: 'Once speed mid finishes within h hours, every faster speed also works; setting hi = mid keeps the first valid speed inside the range.',
  },
  {
    id: 'coin',
    slug: 'coin-change',
    label: '31 · Coin Change',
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
    ast: 'Nested table fill · 1D array · O(A * C) time',
    note: 'Picking the largest coin first fails on coins [1, 3, 4] for amount 6 (4+1+1 uses 3 coins while 3+3 uses 2); building 0..amount finds every optimal prefix.',
  },
];

export function LandingPage({ theme, onToggleTheme }: LandingPageProps) {
  const [activePreview, setActivePreview] = useState(0);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [mastery, setMastery] = useState<CurriculumSnapshot | null>(null);
  const current = PREVIEW_PROBLEMS[activePreview];

  useEffect(() => {
    let cancelled = false;
    initWorkspaceSession()
      .then(async (sess) => {
        if (!cancelled) setUser(sess.user);
        if (sess.user) {
          const m = await fetchMastery();
          if (!cancelled) setMastery(m);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="bg-[var(--bg)] text-[var(--ink)]">
      {/* Screen 1: Hero + Live Studio Frame */}
      <section className="min-h-[100svh] flex flex-col justify-between border-b border-[var(--line)] py-6">
        <header className="cc-wrap flex items-center justify-between">
          <Wordmark to="/" size="md" />
          <nav className="flex items-center gap-5 text-[0.85rem]">
            <Link
              to="/learn"
              className="text-[var(--muted)] hover:text-[var(--ink)] no-underline"
            >
              Learn Python
            </Link>
            <a
              href="#practice"
              className="text-[var(--muted)] hover:text-[var(--ink)] no-underline hidden sm:inline"
            >
              Practice
            </a>
            <a
              href="#roadmap"
              className="text-[var(--muted)] hover:text-[var(--ink)] no-underline hidden md:inline"
            >
              Roadmap
            </a>
            <ReadinessPieMenu user={user} mastery={mastery} />
            <ThemeIconButton theme={theme} onToggle={onToggleTheme} />
            <Link to="/studio" className="cc-btn-primary py-2 px-4">
              Open studio
            </Link>
          </nav>
        </header>

        <div className="cc-wrap my-auto py-8 cc-enter">
          <div className="max-w-[700px] mb-8">
            <h1 className="font-display font-semibold text-[clamp(2.15rem,4.6vw,3.65rem)] leading-[1.06] m-0 mb-4">
              Learn Python and practice algorithms in one{' '}
              <span className="font-editorial font-normal text-[1.08em]">studio</span>.
            </h1>
            <p className="text-[1rem] text-[var(--muted)] max-w-[590px] m-0 mb-6 leading-[1.6]">
              Start from core Python syntax and return patterns across 14 visual lessons,
              then solve 48 interview problems against hidden test suites.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link to="/studio" className="cc-btn-primary">
                Open studio
              </Link>
              <Link to="/learn" className="cc-btn-ghost">
                Start Python track
              </Link>
            </div>
          </div>

          {/* Interactive studio preview frame */}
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
                    Complexity: {current.ast}
                  </div>
                  <p className="text-[0.83rem] text-[var(--ink)] m-0 pt-1 leading-[1.55]">
                    {current.note}
                  </p>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-[var(--line)] text-[0.75rem] text-[var(--muted)]">
                  <span className="font-mono">Python 3 · Hidden suite verified</span>
                  <Link
                    to={`/studio?problem=${current.slug}`}
                    className="text-[var(--ink)] no-underline font-display font-medium hover:underline"
                  >
                    Solve in studio
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="cc-wrap" />
      </section>

      {/* Screen 2: Visual Python Track + Single-Screen Problem Studio */}
      <section
        id="practice"
        className="min-h-[100svh] flex items-center border-b border-[var(--line)] py-16"
      >
        <div className="cc-wrap space-y-10">
          <div className="max-w-[640px]">
            <h2 className="font-display font-semibold text-[clamp(1.7rem,3.1vw,2.5rem)] leading-[1.12] m-0 mb-3">
              Built for first lines of code and final{' '}
              <span className="font-editorial font-normal text-[1.08em]">rounds</span>.
            </h2>
            <p className="text-[0.95rem] text-[var(--muted)] m-0">
              Move from visual Python foundations into timed problem solving in one
              workspace.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-6 flex flex-col justify-between gap-6">
              <div>
                <h3 className="font-display text-[1.08rem] font-semibold m-0 mb-2">
                  Step through memory and return values
                </h3>
                <p className="text-[0.88rem] text-[var(--muted)] m-0">
                  Fourteen interactive lessons teach control flow, tuple unpacking, hash
                  maps, deques, heaps, and tree pointers with runnable micro-drills.
                </p>
              </div>
              <div className="space-y-3">
                <div className="border border-[var(--line)] bg-[var(--bg)] rounded-[3px] p-4 font-mono text-[0.76rem] space-y-1.5">
                  <div className="text-[var(--accent)]">
                    LESSON 02 · How Functions Return Values
                  </div>
                  <div>return min(nums), max(nums), sum(nums)</div>
                  <div className="text-[var(--muted)]">
                    mn, mx, total = array_stats([4, 1, 9, 2])
                  </div>
                  <div style={{ color: 'var(--pass)' }}>
                    Passed 3/3 checks · unpacked (1, 9, 16)
                  </div>
                </div>
                <div>
                  <Link
                    to="/learn"
                    className="font-display text-[0.83rem] font-medium text-[var(--ink)] no-underline hover:underline"
                  >
                    Start Python track -&gt;
                  </Link>
                </div>
              </div>
            </div>

            <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-6 flex flex-col justify-between gap-6">
              <div>
                <h3 className="font-display text-[1.08rem] font-semibold m-0 mb-2">
                  Run Python against hidden edge cases
                </h3>
                <p className="text-[0.88rem] text-[var(--muted)] m-0">
                  Write solutions in Monaco, check time and space complexity before
                  submitting, and ask for targeted hints when a case fails.
                </p>
              </div>
              <div className="space-y-3">
                <div className="border border-[var(--line)] bg-[var(--bg)] rounded-[3px] p-4 font-mono text-[0.76rem] space-y-1.5">
                  <div className="text-[var(--muted)]">
                    48 curated problems across 47 interview patterns
                  </div>
                  <div>Class design, trees, graphs, heaps, and dynamic programming</div>
                  <div>Live runtime + static time and space bounds</div>
                  <div style={{ color: 'var(--pass)' }}>
                    Accepted · 6/6 test cases in 0.48 ms
                  </div>
                </div>
                <div>
                  <Link
                    to="/studio"
                    className="font-display text-[0.83rem] font-medium text-[var(--ink)] no-underline hover:underline"
                  >
                    Open problem studio -&gt;
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Screen 3: 16-Domain Roadmap & Monumental 22%-Cropped Footer */}
      <section
        id="roadmap"
        className="min-h-[100svh] flex flex-col justify-between pt-16 pb-0"
      >
        <div className="cc-wrap space-y-10 my-auto pb-14">
          <div className="max-w-[640px]">
            <h2 className="font-display font-semibold text-[clamp(1.7rem,3.1vw,2.5rem)] leading-[1.12] m-0 mb-3">
              Track readiness across sixteen{' '}
              <span className="font-editorial font-normal text-[1.08em]">domains</span>.
            </h2>
            <p className="text-[0.95rem] text-[var(--muted)] m-0">
              Solved problems and completed Python lessons update your Easy, Medium, and
              Hard readiness ring and schedule spaced reviews automatically.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ['01 · Foundations', 'Complexity Bounds, Arrays, Prefix Sums, Hash Maps'],
              ['02 · Pointers & Windows', 'Two Pointers, Sliding Window, Linked Lists, Monotonic Stacks'],
              ['03 · Trees, Heaps & Design', 'Binary Trees, BSTs, Priority Queues, Tries, LRU Cache'],
              ['04 · Graphs & DP', 'Topological Sort, Shortest Paths, Union-Find, 1D/2D DP'],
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

          <div className="pt-2 flex flex-wrap items-center gap-3">
            <Link to="/studio" className="cc-btn-primary">
              Open studio
            </Link>
            <Link to="/learn" className="cc-btn-ghost">
              Start Python track
            </Link>
          </div>
        </div>

        <footer className="w-full pt-10 border-t border-[var(--line)] overflow-hidden">
          <div className="cc-wrap pb-8 flex flex-wrap items-center justify-between gap-4 text-[0.78rem] text-[var(--muted)]">
            <div className="flex items-center gap-4">
              <span className="font-display font-semibold text-[var(--ink)]">camelCase</span>
              <span>Python &amp; Algorithms Studio</span>
              <span>MIT License</span>
            </div>
            <div className="flex items-center gap-5">
              <Link to="/learn" className="text-[var(--muted)] hover:text-[var(--ink)] no-underline">
                Learn Python
              </Link>
              <Link to="/studio" className="text-[var(--muted)] hover:text-[var(--ink)] no-underline">
                Studio
              </Link>
              <a
                href="#practice"
                className="text-[var(--muted)] hover:text-[var(--ink)] no-underline"
              >
                Practice
              </a>
              <a
                href="#roadmap"
                className="text-[var(--muted)] hover:text-[var(--ink)] no-underline"
              >
                Roadmap
              </a>
            </div>
          </div>

          {/* Full-width monumental camelCase wordmark with bottom 22% of glyph height cut off at page floor */}
          <div
            aria-hidden="true"
            data-testid="footer-monument-crop"
            className="cc-wrap select-none pointer-events-none flex justify-center"
          >
            <div
              data-testid="footer-monument-wordmark"
              className="inline-flex items-baseline font-display font-semibold text-[var(--ink)] tracking-[-0.045em] whitespace-nowrap leading-none pl-[0.03em] pr-[0.14em]"
              style={{
                fontSize: 'clamp(3.8rem, 15.6vw, 13.2rem)',
                height: '0.77em',
                overflowY: 'hidden',
                overflowX: 'visible',
              }}
            >
              <span>camel</span>
              <span className="font-editorial font-normal text-[1.14em] ml-[0.01em] pr-[0.04em] text-[var(--ink)]">
                Case
              </span>
            </div>
          </div>
        </footer>
      </section>
    </div>
  );
}
