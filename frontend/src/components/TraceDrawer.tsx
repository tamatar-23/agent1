import { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import { runEvaluationSuite, searchHybridRag } from '../lib/api';
import type {
  CitationItem,
  EvalReport,
  NodeSpan,
  RetrievalDiagnostics,
} from '../lib/types';

interface TraceDrawerProps {
  open: boolean;
  onClose: () => void;
  latestSpans: NodeSpan[];
  latestRoute?: string;
  latestGroundedness?: number;
  latestCitations?: CitationItem[];
  latestDiagnostics?: RetrievalDiagnostics;
  focusedCitationIndex?: number | null;
}

const GRAPH_NODES = [
  { id: 'load_context', label: '1. load_context', x: 60, y: 40 },
  { id: 'intent_router', label: '2. intent_router', x: 240, y: 40 },
  { id: 'query_rewriter', label: '3. query_rewriter', x: 430, y: 12 },
  { id: 'code_inspector', label: '4. code_inspector', x: 430, y: 62 },
  { id: 'study_planner', label: '5. study_planner', x: 430, y: 112 },
  { id: 'hybrid_retriever', label: '6. hybrid_retriever', x: 625, y: 40 },
  { id: 'synthesizer', label: '7. synthesizer', x: 240, y: 145 },
  { id: 'hallucination_guard', label: '8. hallucination_guard', x: 430, y: 175 },
  { id: 'persist_turn', label: '9. persist_turn', x: 625, y: 175 },
];

export function TraceDrawer({
  open,
  onClose,
  latestSpans,
  latestRoute,
  latestGroundedness,
  latestCitations = [],
  latestDiagnostics,
  focusedCitationIndex,
}: TraceDrawerProps) {
  const [view, setView] = useState<'trace' | 'retrieval' | 'eval'>('trace');
  const [searchInput, setSearchInput] = useState(
    'Why does 1D 0/1 Knapsack iterate capacity backward while Unbounded iterates forward?',
  );
  const [searchResult, setSearchResult] = useState<RetrievalDiagnostics | null>(null);
  const [searching, setSearching] = useState(false);

  const [evalReport, setEvalReport] = useState<EvalReport | null>(null);
  const [runningEval, setRunningEval] = useState(false);

  useEffect(() => {
    if (open && focusedCitationIndex) {
      setView('trace');
    }
  }, [open, focusedCitationIndex]);

  useEffect(() => {
    if (latestDiagnostics && latestDiagnostics.hybrid?.length) {
      setSearchResult(latestDiagnostics);
      if (latestDiagnostics.query) {
        setSearchInput(latestDiagnostics.query);
      }
    }
  }, [latestDiagnostics]);

  if (!open) return null;

  const spanMap = new Map<string, NodeSpan>();
  for (const s of latestSpans) {
    spanMap.set(s.node, s);
  }

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchInput.trim()) return;
    setSearching(true);
    try {
      const res = await searchHybridRag(searchInput.trim(), 4, 0.5);
      setSearchResult(res);
    } finally {
      setSearching(false);
    }
  };

  const handleRunEval = async () => {
    setRunningEval(true);
    try {
      const rep = await runEvaluationSuite();
      setEvalReport(rep);
    } finally {
      setRunningEval(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-40 flex justify-end"
      style={{ backgroundColor: 'var(--overlay)' }}
      onClick={onClose}
    >
      <aside
        className="w-full max-w-[860px] h-full bg-[var(--bg)] border-l border-[var(--line-strong)] flex flex-col overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        aria-label="Execution trace and hybrid retrieval inspector"
      >
        <header className="h-[44px] shrink-0 px-6 border-b border-[var(--line)] flex items-center justify-between">
          <div className="flex items-center gap-6">
            <button
              type="button"
              onClick={() => setView('trace')}
              className={`font-display text-[0.84rem] bg-transparent border-0 cursor-pointer p-0 ${
                view === 'trace' ? 'text-[var(--ink)] font-semibold' : 'text-[var(--muted)]'
              }`}
            >
              LangGraph Trace
            </button>
            <button
              type="button"
              onClick={() => setView('retrieval')}
              className={`font-display text-[0.84rem] bg-transparent border-0 cursor-pointer p-0 ${
                view === 'retrieval' ? 'text-[var(--ink)] font-semibold' : 'text-[var(--muted)]'
              }`}
            >
              pgvector + BM25 RRF
            </button>
            <button
              type="button"
              onClick={() => setView('eval')}
              className={`font-display text-[0.84rem] bg-transparent border-0 cursor-pointer p-0 ${
                view === 'eval' ? 'text-[var(--ink)] font-semibold' : 'text-[var(--muted)]'
              }`}
            >
              25-Case Benchmark
            </button>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close trace drawer"
            className="p-1.5 text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 cursor-pointer"
          >
            <X size={16} />
          </button>
        </header>

        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {view === 'trace' && (
            <>
              <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-4">
                <div className="flex items-center justify-between mb-3 text-[0.78rem] text-[var(--muted)] font-mono">
                  <span>Route: {latestRoute || 'idle'}</span>
                  <span>
                    Groundedness:{' '}
                    {latestGroundedness !== undefined ? latestGroundedness.toFixed(2) : 'n/a'}
                  </span>
                </div>
                <svg
                  viewBox="0 0 800 225"
                  className="w-full h-auto block"
                  role="img"
                  aria-label="Nine-node LangGraph execution state diagram"
                >
                  {[
                    ['load_context', 'intent_router'],
                    ['intent_router', 'query_rewriter'],
                    ['intent_router', 'code_inspector'],
                    ['intent_router', 'study_planner'],
                    ['intent_router', 'synthesizer'],
                    ['query_rewriter', 'hybrid_retriever'],
                    ['code_inspector', 'hybrid_retriever'],
                    ['study_planner', 'hybrid_retriever'],
                    ['hybrid_retriever', 'synthesizer'],
                    ['synthesizer', 'hallucination_guard'],
                    ['hallucination_guard', 'persist_turn'],
                  ].map(([a, b]) => {
                    const na = GRAPH_NODES.find((n) => n.id === a)!;
                    const nb = GRAPH_NODES.find((n) => n.id === b)!;
                    const activeEdge = spanMap.has(a) && spanMap.has(b);
                    return (
                      <line
                        key={`${a}-${b}`}
                        x1={na.x + 70}
                        y1={na.y + 18}
                        x2={nb.x + 70}
                        y2={nb.y + 18}
                        stroke={activeEdge ? 'var(--accent)' : 'var(--line)'}
                        strokeWidth={activeEdge ? '1.5' : '1'}
                      />
                    );
                  })}

                  {GRAPH_NODES.map((n) => {
                    const span = spanMap.get(n.id);
                    const visited = Boolean(span);
                    return (
                      <g key={n.id} transform={`translate(${n.x}, ${n.y})`}>
                        <rect
                          width="145"
                          height="36"
                          rx="3"
                          fill={visited ? 'var(--surface-2)' : 'var(--bg)'}
                          stroke={visited ? 'var(--accent)' : 'var(--line-strong)'}
                          strokeWidth={visited ? '1.4' : '1'}
                        />
                        <text
                          x="8"
                          y="15"
                          fill="var(--ink)"
                          fontSize="10"
                          fontFamily="Satoshi, Inter, sans-serif"
                          fontWeight="600"
                        >
                          {n.label}
                        </text>
                        <text
                          x="8"
                          y="28"
                          fill="var(--muted)"
                          fontSize="9"
                          fontFamily="JetBrains Mono, monospace"
                        >
                          {span ? `${span.duration_ms.toFixed(1)}ms · ${span.detail}` : 'skipped'}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>

              {latestCitations.length > 0 && (
                <div>
                  <h3 className="font-display text-[0.88rem] font-semibold mb-3">
                    Retrieved Grounding Chunks
                  </h3>
                  <div className="space-y-3">
                    {latestCitations.map((c) => {
                      const highlighted = focusedCitationIndex === c.index;
                      return (
                        <div
                          key={c.chunk_id}
                          className={`border rounded-[4px] p-4 ${
                            highlighted
                              ? 'border-[var(--accent)] bg-[var(--surface)]'
                              : 'border-[var(--line)] bg-[var(--bg)]'
                          }`}
                        >
                          <div className="flex items-baseline justify-between gap-3 mb-2">
                            <span className="font-display text-[0.85rem] font-semibold">
                              [{c.index}] {c.topic} / {c.section_title}
                            </span>
                            <span className="font-mono text-[0.73rem] text-[var(--muted)]">
                              RRF {c.rrf_score.toFixed(4)} · dense #{c.dense_rank} · bm25 #{c.bm25_rank}
                            </span>
                          </div>
                          <pre className="m-0 whitespace-pre-wrap text-[0.77rem] text-[var(--muted)] font-mono leading-relaxed">
                            {c.excerpt}
                          </pre>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </>
          )}

          {view === 'retrieval' && (
            <div className="space-y-5">
              <form onSubmit={handleSearch} className="flex gap-2">
                <input
                  type="text"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  aria-label="Hybrid search query"
                  placeholder="Query technical corpus (e.g. O(n log k) heap vs sort, Floyd cycle)..."
                  className="flex-1 bg-[var(--surface)] border border-[var(--line-strong)] rounded-[4px] px-3.5 py-2 text-[0.85rem] text-[var(--ink)] focus:outline-none"
                />
                <button type="submit" disabled={searching} className="cc-btn-primary py-2 px-4">
                  {searching ? 'Searching...' : 'Compare ranks'}
                </button>
              </form>

              {searchResult && (
                <>
                  <div className="font-mono text-[0.75rem] text-[var(--muted)]">
                    Active store: {searchResult.backend} · {searchResult.total_indexed_chunks} chunks indexed
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    {[
                      { title: 'Hybrid RRF + MMR', list: searchResult.hybrid || [] },
                      { title: 'Dense Cosine Only', list: searchResult.dense_only || [] },
                      { title: 'Okapi BM25 Only', list: searchResult.bm25_only || [] },
                    ].map((col) => (
                      <div
                        key={col.title}
                        className="border border-[var(--line)] rounded-[4px] p-3.5 bg-[var(--surface)]"
                      >
                        <div className="font-display text-[0.82rem] font-semibold mb-2.5">
                          {col.title}
                        </div>
                        <div className="space-y-2.5">
                          {col.list.map((hit, idx) => (
                            <div
                              key={hit.chunk_id}
                              className="border border-[var(--line)] bg-[var(--bg)] rounded-[3px] p-2.5"
                            >
                              <div className="flex items-baseline justify-between gap-2 text-[0.78rem] font-medium">
                                <span className="truncate">
                                  #{idx + 1} {hit.topic}
                                </span>
                                {col.title.startsWith('Hybrid') && hit.rank_delta_vs_dense !== 0 && (
                                  <span className="font-mono text-[0.7rem] text-[var(--accent)] shrink-0">
                                    {hit.rank_delta_vs_dense > 0
                                      ? `+${hit.rank_delta_vs_dense}`
                                      : hit.rank_delta_vs_dense}
                                  </span>
                                )}
                              </div>
                              <div className="text-[0.73rem] text-[var(--muted)] truncate">
                                {hit.section_title}
                              </div>
                              <div className="font-mono text-[0.69rem] text-[var(--faint)] mt-1">
                                d={hit.dense_score.toFixed(3)} · b={hit.bm25_score.toFixed(2)} · rrf={hit.rrf_score.toFixed(4)}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}

          {view === 'eval' && (
            <div className="space-y-5">
              <div className="flex items-center justify-between gap-4 border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-4">
                <div>
                  <h3 className="font-display text-[0.9rem] font-semibold m-0">
                    25-Case Multi-Turn & Adversarial Suite
                  </h3>
                  <p className="text-[0.8rem] text-[var(--muted)] m-0 mt-1">
                    Evaluates HitRate@3, MRR, NDCG@3, intent routing, persistent multi-turn recall, and out-of-domain refusal.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleRunEval}
                  disabled={runningEval}
                  className="cc-btn-primary shrink-0"
                >
                  {runningEval ? 'Running 25 cases...' : 'Run benchmark'}
                </button>
              </div>

              {evalReport && (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono">
                    {[
                      ['Passed', `${evalReport.passed_cases}/${evalReport.total_cases}`],
                      ['Route Acc', `${(evalReport.route_accuracy * 100).toFixed(1)}%`],
                      ['HitRate@3', `${(evalReport.hit_rate_at_3 * 100).toFixed(1)}%`],
                      ['MRR / NDCG@3', `${evalReport.mrr.toFixed(2)} / ${evalReport.ndcg_at_3.toFixed(2)}`],
                      ['Groundedness', evalReport.avg_groundedness.toFixed(2)],
                      ['P50 Latency', `${evalReport.p50_latency_ms.toFixed(1)}ms`],
                      ['P95 Latency', `${evalReport.p95_latency_ms.toFixed(1)}ms`],
                      ['DB Dialect', evalReport.dialect],
                    ].map(([label, val]) => (
                      <div
                        key={label}
                        className="border border-[var(--line)] rounded-[4px] p-3 bg-[var(--bg)]"
                      >
                        <div className="text-[0.7rem] text-[var(--muted)]">{label}</div>
                        <div className="text-[0.92rem] font-medium text-[var(--ink)] mt-0.5">
                          {val}
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="border border-[var(--line)] rounded-[4px] overflow-hidden">
                    <table className="w-full text-left border-collapse text-[0.78rem]">
                      <thead>
                        <tr className="border-b border-[var(--line)] bg-[var(--surface)] text-[var(--muted)]">
                          <th className="py-2 px-3">ID</th>
                          <th className="py-2 px-3">Category</th>
                          <th className="py-2 px-3">Route</th>
                          <th className="py-2 px-3 font-mono">RR</th>
                          <th className="py-2 px-3 font-mono">Ground</th>
                          <th className="py-2 px-3 font-mono">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--line)]">
                        {evalReport.cases.map((row) => (
                          <tr key={row.id}>
                            <td className="py-2 px-3 font-mono text-[var(--muted)]">{row.id}</td>
                            <td className="py-2 px-3">{row.category}</td>
                            <td className="py-2 px-3 font-mono text-[0.73rem]">
                              {row.actual_route}
                            </td>
                            <td className="py-2 px-3 font-mono">{row.reciprocal_rank.toFixed(2)}</td>
                            <td className="py-2 px-3 font-mono">{row.groundedness.toFixed(2)}</td>
                            <td
                              className="py-2 px-3 font-mono"
                              style={{ color: row.passed ? 'var(--pass)' : 'var(--fail)' }}
                            >
                              {row.passed ? 'PASS' : 'FAIL'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      </aside>
    </div>
  );
}
