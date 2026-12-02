import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import type { CurriculumSnapshot, UserProfile } from '../lib/types';

interface ReadinessPieMenuProps {
  user: UserProfile | null;
  mastery: CurriculumSnapshot | null;
  onOpenRoadmap?: () => void;
}

function SegmentedPieSvg({
  size,
  strokeWidth,
  solvedFraction,
  pythonFraction,
}: {
  size: number;
  strokeWidth: number;
  solvedFraction: number;
  pythonFraction: number;
}) {
  const r = (size - strokeWidth) / 2;
  const c = 2 * Math.PI * r;
  const clampedSolved = Math.max(0, Math.min(1, solvedFraction));
  const clampedPython = Math.max(0, Math.min(1 - clampedSolved, pythonFraction));
  const solvedDash = clampedSolved * c;
  const pythonDash = clampedPython * c;

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      aria-hidden="true"
      className="shrink-0 -rotate-90 block"
    >
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="var(--line-strong)"
        strokeWidth={strokeWidth}
      />
      {clampedSolved > 0 && (
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--pass)"
          strokeWidth={strokeWidth}
          strokeDasharray={`${solvedDash} ${c}`}
          strokeLinecap="butt"
        />
      )}
      {clampedPython > 0 && (
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--accent)"
          strokeWidth={strokeWidth}
          strokeDasharray={`${pythonDash} ${c}`}
          strokeDashoffset={-solvedDash}
          strokeLinecap="butt"
        />
      )}
    </svg>
  );
}

export function ReadinessPieMenu({
  user,
  mastery,
  onOpenRoadmap,
}: ReadinessPieMenuProps) {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('mousedown', onPointerDown);
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.removeEventListener('mousedown', onPointerDown);
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  if (!user) return null;

  const readiness = mastery?.readiness_score ?? 0;
  const totalProblems = mastery?.total_problems_count ?? 48;
  const solvedProblems = mastery?.problems_solved_count ?? 0;

  const easy = mastery?.difficulty_breakdown?.easy ?? { solved: 0, total: 4 };
  const medium = mastery?.difficulty_breakdown?.medium ?? { solved: 0, total: 35 };
  const hard = mastery?.difficulty_breakdown?.hard ?? { solved: 0, total: 9 };
  const pyTrack = mastery?.python_track ?? {
    completed: 0,
    total: 14,
    completed_slugs: [],
  };

  // Two-arc visual split: 80% problem coverage + 20% Python track foundations
  const solvedArc = (solvedProblems / Math.max(1, totalProblems)) * 0.8;
  const pythonArc = (pyTrack.completed / Math.max(1, pyTrack.total)) * 0.2;

  return (
    <div ref={wrapRef} className="relative inline-flex items-center">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label="Inspect DSA readiness breakdown"
        title={`Prep readiness: ${readiness.toFixed(0)}%`}
        className="inline-flex items-center justify-center w-7 h-7 rounded-[3px] border border-transparent hover:border-[var(--line-strong)] hover:bg-[var(--surface)] bg-transparent p-0 cursor-pointer transition-colors"
      >
        <SegmentedPieSvg
          size={18}
          strokeWidth={2.6}
          solvedFraction={solvedArc}
          pythonFraction={pythonArc}
        />
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Prep readiness completion breakdown"
          className="absolute right-0 top-[calc(100%+7px)] z-50 w-[308px] bg-[var(--bg)] border border-[var(--line-strong)] rounded-[4px] p-4 shadow-lg"
        >
          <div className="flex items-center justify-between mb-3">
            <span className="font-display text-[0.82rem] font-semibold">
              Prep Readiness
            </span>
            <span className="font-mono text-[0.7rem] text-[var(--muted)] tabular-nums">
              {solvedProblems}/{totalProblems} solved
            </span>
          </div>

          <div className="flex items-center gap-4 pb-3.5 border-b border-[var(--line)]">
            <div className="relative w-[76px] h-[76px] flex items-center justify-center shrink-0">
              <SegmentedPieSvg
                size={76}
                strokeWidth={7}
                solvedFraction={solvedArc}
                pythonFraction={pythonArc}
              />
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="font-mono text-[0.88rem] font-semibold tabular-nums text-[var(--ink)]">
                  {readiness.toFixed(0)}%
                </span>
                <span className="font-mono text-[0.6rem] uppercase tracking-wider text-[var(--muted)]">
                  ready
                </span>
              </div>
            </div>

            <div className="flex-1 space-y-2 text-[0.73rem]">
              {[
                { label: 'Easy', data: easy, color: 'var(--pass)' },
                { label: 'Medium', data: medium, color: 'var(--accent)' },
                { label: 'Hard', data: hard, color: 'var(--fail)' },
              ].map((row) => {
                const pct = (row.data.solved / Math.max(1, row.data.total)) * 100;
                return (
                  <div key={row.label}>
                    <div className="flex items-center justify-between mb-0.5">
                      <span style={{ color: row.color }} className="font-medium">
                        {row.label}
                      </span>
                      <span className="font-mono text-[0.69rem] text-[var(--muted)] tabular-nums">
                        {row.data.solved}/{row.data.total}
                      </span>
                    </div>
                    <div className="h-[4px] w-full bg-[var(--surface-2)] rounded-[2px] overflow-hidden">
                      <div
                        className="h-full transition-all duration-200"
                        style={{ width: `${pct}%`, backgroundColor: row.color }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="py-3 border-b border-[var(--line)]">
            <div className="flex items-center justify-between text-[0.73rem] mb-1">
              <span className="text-[var(--ink)] font-medium">Python Foundations</span>
              <span className="font-mono text-[0.69rem] text-[var(--accent)] tabular-nums">
                {pyTrack.completed}/{pyTrack.total} lessons
              </span>
            </div>
            <div className="h-[4px] w-full bg-[var(--surface-2)] rounded-[2px] overflow-hidden">
              <div
                className="h-full transition-all duration-200"
                style={{
                  width: `${(pyTrack.completed / Math.max(1, pyTrack.total)) * 100}%`,
                  backgroundColor: 'var(--accent)',
                }}
              />
            </div>
          </div>

          <div className="pt-3 flex items-center gap-2">
            <Link
              to="/learn"
              onClick={() => setOpen(false)}
              className="cc-btn-ghost flex-1 py-1.5 px-2.5 text-[0.73rem] text-center no-underline"
            >
              Open Python track
            </Link>
            {onOpenRoadmap ? (
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  onOpenRoadmap();
                }}
                className="cc-btn-primary flex-1 py-1.5 px-2.5 text-[0.73rem]"
              >
                Open 16-domain DAG
              </button>
            ) : (
              <Link
                to="/studio?drawer=roadmap"
                onClick={() => setOpen(false)}
                className="cc-btn-primary flex-1 py-1.5 px-2.5 text-[0.73rem] text-center no-underline"
              >
                Open 16-domain DAG
              </Link>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
