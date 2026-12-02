import { useMemo, useState } from 'react';
import { X } from 'lucide-react';
import type { CurriculumSnapshot, SkillNodeStatus } from '../lib/types';

interface CurriculumDrawerProps {
  open: boolean;
  onClose: () => void;
  curriculum: CurriculumSnapshot | null;
  onSelectProblem: (slug: string) => void;
}

const NODE_COORDS: Record<string, { x: number; y: number }> = {
  'asymptotic-complexity': { x: 360, y: 34 },
  'arrays-hashing': { x: 360, y: 98 },
  'partition-sorting': { x: 100, y: 168 },
  'two-pointers': { x: 273, y: 168 },
  'stacks-queues': { x: 447, y: 168 },
  'binary-search': { x: 620, y: 168 },
  'sliding-window': { x: 160, y: 244 },
  'strings-rolling-hash': { x: 360, y: 244 },
  'linked-lists': { x: 560, y: 244 },
  'trees-bst': { x: 360, y: 320 },
  'heaps': { x: 100, y: 400 },
  'data-structure-design': { x: 273, y: 400 },
  'graphs': { x: 447, y: 400 },
  'backtracking-greedy': { x: 620, y: 400 },
  'topological-sort': { x: 235, y: 482 },
  'dynamic-programming': { x: 485, y: 482 },
};

export function CurriculumDrawer({
  open,
  onClose,
  curriculum,
  onSelectProblem,
}: CurriculumDrawerProps) {
  const [selectedSlug, setSelectedSlug] = useState<string>('arrays-hashing');

  const selectedNode = useMemo<SkillNodeStatus | undefined>(() => {
    return curriculum?.nodes.find((n) => n.slug === selectedSlug) ?? curriculum?.nodes[0];
  }, [curriculum, selectedSlug]);

  if (!open) return null;

  const statusStroke = (status: SkillNodeStatus['status']): string => {
    if (status === 'mastered') return 'var(--pass)';
    if (status === 'review_due' || status === 'in_progress') return 'var(--accent)';
    if (status === 'ready') return 'var(--line-strong)';
    return 'var(--line)';
  };

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end"
      style={{ backgroundColor: 'var(--overlay)' }}
      onClick={onClose}
    >
      <aside
        className="w-full max-w-[780px] h-full bg-[var(--bg)] border-l border-[var(--line-strong)] flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        aria-label="Curriculum prerequisite graph"
      >
        <header className="h-[44px] shrink-0 px-6 border-b border-[var(--line)] flex items-center justify-between">
          <div className="flex items-baseline gap-4">
            <h2 className="font-display text-[0.95rem] font-semibold m-0">
              Prerequisite Curriculum
            </h2>
            {curriculum && (
              <span className="font-mono text-[0.75rem] text-[var(--muted)]">
                Readiness {curriculum.readiness_score.toFixed(1)}% · {curriculum.problems_solved_count}/48 solved
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close curriculum drawer"
            className="p-1.5 text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 cursor-pointer"
          >
            <X size={16} />
          </button>
        </header>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {!curriculum ? (
            <p className="text-[0.86rem] text-[var(--muted)]">Loading prerequisite graph...</p>
          ) : (
            <>
              <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-4">
                <svg
                  viewBox="0 0 720 535"
                  className="w-full h-auto block select-none"
                  role="img"
                  aria-label="Sixteen-domain directed acyclic prerequisite graph"
                >
                  {curriculum.edges.map((edge) => {
                    const src = NODE_COORDS[edge.source];
                    const dst = NODE_COORDS[edge.target];
                    if (!src || !dst) return null;
                    const x1 = src.x;
                    const y1 = src.y + 18;
                    const x2 = dst.x;
                    const y2 = dst.y - 18;
                    const midY = (y1 + y2) / 2;
                    const d = `M ${x1} ${y1} C ${x1} ${midY}, ${x2} ${midY}, ${x2} ${y2}`;
                    const isRelated =
                      selectedNode?.slug === edge.source || selectedNode?.slug === edge.target;
                    return (
                      <g key={`${edge.source}->${edge.target}`}>
                        <path
                          d={d}
                          fill="none"
                          stroke={isRelated ? 'var(--accent)' : 'var(--line-strong)'}
                          strokeWidth={isRelated ? '1.4' : '1.1'}
                        />
                        {isRelated && (
                          <path
                            d={d}
                            fill="none"
                            stroke="var(--accent)"
                            strokeWidth="1.5"
                            className="cc-flow-edge"
                          />
                        )}
                      </g>
                    );
                  })}

                  {curriculum.nodes.map((node) => {
                    const pt = NODE_COORDS[node.slug] || { x: 350, y: 260 };
                    const isActive = selectedNode?.slug === node.slug;
                    return (
                      <g
                        key={node.slug}
                        transform={`translate(${pt.x - 76}, ${pt.y - 18})`}
                        onClick={() => setSelectedSlug(node.slug)}
                        style={{ cursor: 'pointer' }}
                      >
                        <rect
                          width="152"
                          height="36"
                          rx="3"
                          fill={isActive ? 'var(--surface-2)' : 'var(--bg)'}
                          stroke={isActive ? 'var(--ink)' : statusStroke(node.status)}
                          strokeWidth={isActive ? '1.5' : '1'}
                        />
                        <text
                          x="10"
                          y="15"
                          fill="var(--ink)"
                          fontSize="10.2"
                          fontFamily="Satoshi, Inter, sans-serif"
                          fontWeight="600"
                        >
                          {node.title.length > 22 ? `${node.title.slice(0, 21)}.` : node.title}
                        </text>
                        <text
                          x="10"
                          y="28"
                          fill="var(--muted)"
                          fontSize="9.2"
                          fontFamily="JetBrains Mono, monospace"
                        >
                          {node.mastery_score.toFixed(0)}% · {node.status.replace('_', ' ')}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>

              {selectedNode && (
                <div className="border border-[var(--line)] rounded-[4px] p-5 bg-[var(--bg)]">
                  <div className="flex items-baseline justify-between gap-4 mb-2">
                    <h3 className="font-display text-[1rem] font-semibold m-0">
                      {selectedNode.title}
                    </h3>
                    <span className="font-mono text-[0.76rem] text-[var(--muted)]">
                      SM-2 interval: {selectedNode.interval_days}d · Mastery {selectedNode.mastery_score.toFixed(0)}%
                    </span>
                  </div>
                  <p className="text-[0.86rem] text-[var(--muted)] m-0 mb-4">
                    {selectedNode.summary}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {selectedNode.problem_slugs.map((slug) => {
                      const isDone = selectedNode.solved_slugs.includes(slug);
                      return (
                        <button
                          key={slug}
                          type="button"
                          onClick={() => {
                            onSelectProblem(slug);
                            onClose();
                          }}
                          className="cc-btn-ghost py-1.5 px-3 text-[0.8rem]"
                        >
                          <span>Open {slug}</span>
                          {isDone && (
                            <span className="font-mono text-[0.7rem] text-[var(--pass)]">
                              solved
                            </span>
                          )}
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              <div>
                <h3 className="font-display text-[0.88rem] font-semibold mb-3">
                  Next Recommended Practice
                </h3>
                <div className="divide-y divide-[var(--line)] border border-[var(--line)] rounded-[4px]">
                  {curriculum.recommendations.map((rec) => (
                    <div
                      key={rec.topic_slug}
                      className="px-4 py-3 flex items-center justify-between gap-4"
                    >
                      <div>
                        <div className="text-[0.86rem] font-medium text-[var(--ink)]">
                          {rec.topic_title}
                        </div>
                        <div className="text-[0.78rem] text-[var(--muted)]">{rec.reason}</div>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          onSelectProblem(rec.recommended_problem_slug);
                          onClose();
                        }}
                        className="cc-btn-ghost py-1.5 px-3 text-[0.78rem] shrink-0"
                      >
                        Solve {rec.recommended_problem_slug}
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
