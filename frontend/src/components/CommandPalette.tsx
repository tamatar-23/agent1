import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { ProblemSpec, ThemeMode } from '../lib/types';

export interface PaletteAction {
  id: string;
  group: string;
  label: string;
  meta?: string;
  onSelect: () => void;
}

interface CommandPaletteProps {
  open: boolean;
  initialQuery?: string;
  onClose: () => void;
  problems: ProblemSpec[];
  solvedSlugs: Set<string>;
  activeProblemSlug: string;
  theme: ThemeMode;
  onSelectProblem: (slug: string) => void;
  onRunTests: () => void;
  onSubmitCode: () => void;
  onOpenCurriculum: () => void;
  onOpenTrace: () => void;
  onOpenAccount: () => void;
  onToggleTheme: () => void;
}

export function CommandPalette({
  open,
  initialQuery = '',
  onClose,
  problems,
  solvedSlugs,
  activeProblemSlug,
  theme,
  onSelectProblem,
  onRunTests,
  onSubmitCode,
  onOpenCurriculum,
  onOpenTrace,
  onOpenAccount,
  onToggleTheme,
}: CommandPaletteProps) {
  const [query, setQuery] = useState(initialQuery);
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (open) {
      setQuery(initialQuery);
      setActiveIndex(0);
      requestAnimationFrame(() => inputRef.current?.focus());
    }
  }, [open, initialQuery]);

  const items = useMemo<PaletteAction[]>(() => {
    const baseActions: PaletteAction[] = [
      {
        id: 'act-run',
        group: 'Workspace',
        label: 'Run sample tests',
        meta: 'Ctrl+Enter',
        onSelect: () => {
          onClose();
          onRunTests();
        },
      },
      {
        id: 'act-submit',
        group: 'Workspace',
        label: 'Submit against hidden suite',
        meta: 'Ctrl+Shift+Enter',
        onSelect: () => {
          onClose();
          onSubmitCode();
        },
      },
      {
        id: 'act-learn',
        group: 'Academy',
        label: 'Open Python-to-DSA interactive academy',
        meta: '14 lessons + flowing graphs',
        onSelect: () => {
          onClose();
          navigate('/learn');
        },
      },
      {
        id: 'act-curriculum',
        group: 'Drawers',
        label: 'Open curriculum prerequisite graph',
        meta: 'SM-2 schedule',
        onSelect: () => {
          onClose();
          onOpenCurriculum();
        },
      },
      {
        id: 'act-trace',
        group: 'Drawers',
        label: 'Open retrieval & LangGraph trace',
        meta: 'pgvector + BM25 + evals',
        onSelect: () => {
          onClose();
          onOpenTrace();
        },
      },
      {
        id: 'act-account',
        group: 'Settings',
        label: 'Configure LLM provider or account sync',
        meta: 'JWT & API keys',
        onSelect: () => {
          onClose();
          onOpenAccount();
        },
      },
      {
        id: 'act-theme',
        group: 'Settings',
        label: theme === 'carbon' ? 'Switch surface to Warm Paper' : 'Switch surface to Matte Carbon',
        meta: 'Ctrl+Alt+T',
        onSelect: () => {
          onToggleTheme();
          onClose();
        },
      },
    ];

    const problemActions: PaletteAction[] = problems.map((p, idx) => {
      const solved = solvedSlugs.has(p.slug);
      const current = p.slug === activeProblemSlug;
      const patTag = p.pattern_number
        ? `P${String(p.pattern_number).padStart(2, '0')} ${p.pattern_name}`
        : p.topic_label;
      return {
        id: `prob-${p.slug}`,
        group: `Problems (${problems.length})`,
        label: `${String(idx + 1).padStart(2, '0')}. ${p.title}`,
        meta: `${patTag} · ${p.difficulty} · ${solved ? 'Solved' : 'Unsolved'}${current ? ' · Active' : ''}`,
        onSelect: () => {
          onSelectProblem(p.slug);
          onClose();
        },
      };
    });

    const all = [...problemActions, ...baseActions];
    const q = query.trim().toLowerCase();
    if (!q) return all;
    return all.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        (item.meta && item.meta.toLowerCase().includes(q)) ||
        item.group.toLowerCase().includes(q),
    );
  }, [
    problems,
    solvedSlugs,
    activeProblemSlug,
    theme,
    query,
    onClose,
    onRunTests,
    onSubmitCode,
    onOpenCurriculum,
    onOpenTrace,
    onOpenAccount,
    onToggleTheme,
    onSelectProblem,
    navigate,
  ]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  if (!open) return null;

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveIndex((prev) => (items.length ? (prev + 1) % items.length : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveIndex((prev) => (items.length ? (prev - 1 + items.length) % items.length : 0));
    } else if (e.key === 'Enter' && items[activeIndex]) {
      e.preventDefault();
      items[activeIndex].onSelect();
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-[11vh] px-4"
      style={{ backgroundColor: 'var(--overlay)' }}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
    >
      <div
        className="w-full max-w-[620px] border border-[var(--line-strong)] bg-[var(--bg)] rounded-[4px] overflow-hidden shadow-2xl"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={handleKeyDown}
      >
        <div className="flex items-center border-b border-[var(--line)] px-4 py-3">
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to problem, open drawer, or run command..."
            aria-label="Filter commands"
            className="w-full bg-transparent text-[0.9rem] text-[var(--ink)] placeholder:text-[var(--faint)] focus:outline-none"
          />
          <span className="font-mono text-[0.72rem] text-[var(--faint)] ml-3">ESC</span>
        </div>

        <div className="max-h-[390px] overflow-y-auto py-1.5">
          {items.length === 0 ? (
            <div className="px-4 py-8 text-center text-[0.84rem] text-[var(--muted)]">
              No matching problem or action.
            </div>
          ) : (
            items.map((item, idx) => {
              const selected = idx === activeIndex;
              const prevGroup = idx > 0 ? items[idx - 1].group : null;
              return (
                <div key={item.id}>
                  {item.group !== prevGroup && (
                    <div className="px-4 pt-2.5 pb-1 text-[0.7rem] font-display font-medium tracking-[0.02em] text-[var(--faint)]">
                      {item.group}
                    </div>
                  )}
                  <button
                    type="button"
                    onMouseEnter={() => setActiveIndex(idx)}
                    onClick={item.onSelect}
                    className={`w-full flex items-center justify-between px-4 py-2 text-left text-[0.85rem] cursor-pointer border-0 ${
                      selected
                        ? 'bg-[var(--surface-2)] text-[var(--ink)]'
                        : 'bg-transparent text-[var(--ink)]'
                    }`}
                  >
                    <span className="truncate pr-3">{item.label}</span>
                    {item.meta && (
                      <span className="text-[0.74rem] text-[var(--muted)] shrink-0">
                        {item.meta}
                      </span>
                    )}
                  </button>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
