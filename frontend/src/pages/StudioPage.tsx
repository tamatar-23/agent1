import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Editor, { type BeforeMount } from '@monaco-editor/react';
import { ArrowUp, Command, Play, RotateCcw, Send } from 'lucide-react';
import { Wordmark } from '../components/Wordmark';
import { ThemeIconButton } from '../components/ThemeIconButton';
import { ReadinessPieMenu } from '../components/ReadinessPieMenu';
import {
  VerticalSplitWorkbench,
  WorkspacePaneHeader,
  WorkspaceThreeColumn,
  useWorkspaceLayout,
} from '../components/WorkspaceLayout';
import { CommandPalette } from '../components/CommandPalette';
import { CurriculumDrawer } from '../components/CurriculumDrawer';
import { TraceDrawer } from '../components/TraceDrawer';
import { AccountModal } from '../components/AccountModal';
import { CitedMarkdown } from '../components/CitedMarkdown';
import {
  fetchHealth,
  fetchMastery,
  fetchProblems,
  fetchSubmissions,
  initWorkspaceSession,
  inspectAst,
  runCode,
  streamChatTurn,
} from '../lib/api';
import type {
  ASTAnalysis,
  CitationItem,
  CurriculumSnapshot,
  ExecutionReport,
  NodeSpan,
  ProblemSpec,
  RetrievalDiagnostics,
  ThemeMode,
  ThreadMessage,
  UserProfile,
} from '../lib/types';

interface StudioPageProps {
  theme: ThemeMode;
  onToggleTheme: () => void;
}

const CODE_STORAGE_PREFIX = 'camelcase_code_';

const STUDIO_LAYOUT_DEFAULTS = {
  colOrder: ['problem', 'workbench', 'coach'] as [string, string, string],
  widthsById: { problem: 25, workbench: 45, coach: 30 },
  verticalSplitPct: 63,
};

export function StudioPage({ theme, onToggleTheme }: StudioPageProps) {
  const [searchParams, setSearchParams] = useSearchParams();

  const {
    layout,
    isCustomized,
    swapColumns,
    resizeAdjacentColumns,
    setVerticalSplitPct,
    toggleVerticalSwap,
    resetLayout,
  } = useWorkspaceLayout('camelcase_layout_studio_v1', STUDIO_LAYOUT_DEFAULTS);

  const [workspaceId, setWorkspaceId] = useState('');
  const [user, setUser] = useState<UserProfile | null>(null);
  const [dbDialect, setDbDialect] = useState('postgresql');

  const [problems, setProblems] = useState<ProblemSpec[]>([]);
  const [activeSlug, setActiveSlug] = useState<string>(
    searchParams.get('problem') || 'two-sum',
  );
  const [code, setCode] = useState<string>('');
  const [revealedHints, setRevealedHints] = useState<number>(0);

  // Console state
  const [consoleView, setConsoleView] = useState<'tests' | 'ast' | 'history'>('tests');
  const [runningMode, setRunningMode] = useState<'run' | 'submit' | null>(null);
  const [execReport, setExecReport] = useState<ExecutionReport | null>(null);
  const [astLive, setAstLive] = useState<ASTAnalysis | null>(null);
  const [submissionHistory, setSubmissionHistory] = useState<
    {
      id: string;
      mode: string;
      status: string;
      passed_count: number;
      total_count: number;
      runtime_ms: number;
      estimated_time: string;
      created_at: string;
    }[]
  >([]);

  // Marginal Socratic & RAG thread state
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ThreadMessage[]>([]);
  const [promptInput, setPromptInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [activeSpans, setActiveSpans] = useState<NodeSpan[]>([]);
  const threadEndRef = useRef<HTMLDivElement>(null);

  // Mastery & Drawers
  const [curriculum, setCurriculum] = useState<CurriculumSnapshot | null>(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteSeed, setPaletteSeed] = useState('');
  const [curriculumOpen, setCurriculumOpen] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [focusedCitation, setFocusedCitation] = useState<number | null>(null);

  // Latest trace payload for TraceDrawer
  const [latestTraceMeta, setLatestTraceMeta] = useState<{
    spans: NodeSpan[];
    route?: string;
    groundedness?: number;
    citations?: CitationItem[];
    diagnostics?: RetrievalDiagnostics;
  }>({ spans: [] });

  const activeProblem = useMemo<ProblemSpec | undefined>(
    () => problems.find((p) => p.slug === activeSlug) ?? problems[0],
    [problems, activeSlug],
  );

  const solvedSet = useMemo<Set<string>>(
    () => new Set(curriculum?.solved_problem_slugs ?? []),
    [curriculum],
  );

  // Bootstrap workspace, problems, health, and curriculum
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [sess, probs, health] = await Promise.all([
          initWorkspaceSession(),
          fetchProblems(),
          fetchHealth(),
        ]);
        if (cancelled) return;
        setWorkspaceId(sess.workspace_id);
        setUser(sess.user);
        setProblems(probs);
        setDbDialect(
          health.pgvector_enabled ? 'pgvector' : health.database_dialect,
        );

        const urlProb = searchParams.get('problem');
        const initialSlug =
          urlProb && probs.some((p) => p.slug === urlProb)
            ? urlProb
            : sess.active_problem_slug || probs[0]?.slug || 'two-sum';
        setActiveSlug(initialSlug);

        if (searchParams.get('drawer') === 'roadmap') {
          setCurriculumOpen(true);
        }

        const mast = await fetchMastery();
        if (!cancelled) setCurriculum(mast);
      } catch (err) {
        console.error('Initialization failed:', err);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  // Load saved buffer or starter code when switching problems
  useEffect(() => {
    if (!activeProblem) return;
    const saved = localStorage.getItem(`${CODE_STORAGE_PREFIX}${activeProblem.slug}`);
    const nextCode = saved ?? activeProblem.starter_code;
    setCode(nextCode);
    setRevealedHints(0);
    setExecReport(null);
    fetchSubmissions(activeProblem.slug).then(setSubmissionHistory).catch(() => {});
    inspectAst(activeProblem.slug, nextCode).then(setAstLive).catch(() => {});
  }, [activeProblem?.slug]);

  // Debounced live AST inspection on buffer edits
  useEffect(() => {
    if (!activeProblem || !code.trim()) return;
    localStorage.setItem(`${CODE_STORAGE_PREFIX}${activeProblem.slug}`, code);
    const timer = window.setTimeout(() => {
      inspectAst(activeProblem.slug, code).then(setAstLive).catch(() => {});
    }, 450);
    return () => window.clearTimeout(timer);
  }, [code, activeProblem?.slug]);

  const handleSelectProblem = useCallback(
    (slug: string) => {
      setActiveSlug(slug);
      setSearchParams({ problem: slug }, { replace: true });
    },
    [setSearchParams],
  );

  const handleExecute = useCallback(
    async (mode: 'run' | 'submit') => {
      if (!activeProblem || runningMode) return;
      setRunningMode(mode);
      setConsoleView('tests');
      try {
        const rep = await runCode(activeProblem.slug, code, mode);
        setExecReport(rep);
        if (rep.ast_analysis) {
          setAstLive(rep.ast_analysis);
        }
        const subs = await fetchSubmissions(activeProblem.slug);
        setSubmissionHistory(subs);
        if (mode === 'submit') {
          const mast = await fetchMastery();
          setCurriculum(mast);
        }
      } finally {
        setRunningMode(null);
      }
    },
    [activeProblem, code, runningMode],
  );

  // Global keyboard shortcuts: Cmd/Ctrl+K, Ctrl+Enter, Ctrl+Shift+Enter
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaletteSeed('');
        setPaletteOpen((prev) => !prev);
      } else if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 'Enter') {
        e.preventDefault();
        handleExecute('submit');
      } else if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
        e.preventDefault();
        handleExecute('run');
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleExecute]);

  const sendQuestion = useCallback(
    async (rawQuestion: string) => {
      const q = rawQuestion.trim();
      if (!q || streaming) return;

      const userTurnId = `u-${Date.now()}`;
      const assistantTurnId = `a-${Date.now() + 1}`;

      setMessages((prev) => [
        ...prev,
        { id: userTurnId, role: 'user', content: q },
        { id: assistantTurnId, role: 'assistant', content: '' },
      ]);
      setPromptInput('');
      setStreaming(true);
      setActiveSpans([]);

      try {
        await streamChatTurn(
          {
            question: q,
            sessionId,
            problemSlug: activeProblem?.slug ?? null,
            code,
            lastExecution: execReport,
          },
          {
            onSession: (sid) => setSessionId(sid),
            onNodeComplete: (span) => {
              setActiveSpans((prev) => [...prev, span]);
            },
            onToken: (delta) => {
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantTurnId ? { ...m, content: m.content + delta } : m,
                ),
              );
            },
            onComplete: (donePayload) => {
              const citations = (donePayload.citations as CitationItem[]) || [];
              const spans = (donePayload.node_spans as NodeSpan[]) || [];
              const route = donePayload.route as string;
              const groundedness = donePayload.groundedness as number;
              const totalMs = donePayload.total_latency_ms as number;
              const diagnostics =
                donePayload.retrieval_diagnostics as RetrievalDiagnostics;

              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantTurnId
                    ? {
                        ...m,
                        content: (donePayload.answer as string) || m.content,
                        citations,
                        route,
                        groundedness,
                        total_latency_ms: totalMs,
                        node_spans: spans,
                        retrieval_diagnostics: diagnostics,
                      }
                    : m,
                ),
              );

              setLatestTraceMeta({
                spans,
                route,
                groundedness,
                citations,
                diagnostics,
              });
            },
          },
        );
      } catch (err) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantTurnId
              ? {
                  ...m,
                  content:
                    err instanceof Error
                      ? `Request error: ${err.message}`
                      : 'Request failed.',
                }
              : m,
          ),
        );
      } finally {
        setStreaming(false);
        requestAnimationFrame(() =>
          threadEndRef.current?.scrollIntoView({ behavior: 'smooth' }),
        );
      }
    },
    [streaming, sessionId, activeProblem?.slug, code, execReport],
  );

  const handleBeforeMount: BeforeMount = (monaco) => {
    monaco.editor.defineTheme('camelcase-carbon', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '636058', fontStyle: 'italic' },
        { token: 'keyword', foreground: 'c87d55' },
        { token: 'string', foreground: '8ab096' },
        { token: 'number', foreground: 'd2b48c' },
      ],
      colors: {
        'editor.background': '#0b0c0e',
        'editor.foreground': '#efece6',
        'editorLineNumber.foreground': '#4a4843',
        'editorLineNumber.activeForeground': '#938f86',
        'editor.lineHighlightBackground': '#111317',
        'editorCursor.foreground': '#efece6',
      },
    });
    monaco.editor.defineTheme('camelcase-paper', {
      base: 'vs',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '86837a', fontStyle: 'italic' },
        { token: 'keyword', foreground: '9e542e' },
        { token: 'string', foreground: '2b754c' },
      ],
      colors: {
        'editor.background': '#f6f5f1',
        'editor.foreground': '#141413',
        'editorLineNumber.foreground': '#a29e94',
        'editorLineNumber.activeForeground': '#5b5953',
        'editor.lineHighlightBackground': '#eeece5',
        'editorCursor.foreground': '#141413',
      },
    });
  };

  const problemIdx = problems.findIndex((p) => p.slug === activeProblem?.slug);

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-[var(--bg)] text-[var(--ink)]">
      {/* 38px Single-Line Studio Rail (Zero Tabs) */}
      <header className="h-[38px] shrink-0 px-3.5 border-b border-[var(--line)] flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <Wordmark to="/" size="sm" />
          <span className="text-[var(--faint)] text-[0.8rem]">/</span>
          <button
            type="button"
            onClick={() => {
              setPaletteSeed('');
              setPaletteOpen(true);
            }}
            className="flex items-center gap-2 bg-transparent border border-transparent hover:border-[var(--line)] rounded-[3px] px-2 py-0.5 cursor-pointer text-left truncate"
            title="Switch problem (Cmd+K)"
          >
            <span className="font-mono text-[0.73rem] text-[var(--muted)]">
              {problemIdx >= 0 ? String(problemIdx + 1).padStart(2, '0') : '01'}
            </span>
            <span className="font-display text-[0.83rem] font-medium text-[var(--ink)] truncate">
              {activeProblem?.title || 'Loading...'}
            </span>
            {activeProblem && (
              <span className="text-[0.72rem] text-[var(--muted)] hidden sm:inline">
                {activeProblem.difficulty}
              </span>
            )}
          </button>
        </div>

        <div className="flex items-center gap-3.5 shrink-0 text-[0.78rem]">
          <button
            type="button"
            onClick={() => {
              setPaletteSeed('');
              setPaletteOpen(true);
            }}
            className="hidden md:inline-flex items-center gap-1 font-mono text-[0.72rem] text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border border-[var(--line)] rounded-[3px] px-2 py-0.5 cursor-pointer"
          >
            <Command size={11} />
            <span>K</span>
          </button>

          {isCustomized && (
            <button
              type="button"
              data-testid="reset-layout-btn"
              onClick={resetLayout}
              className="font-display text-[0.74rem] text-[var(--accent)] hover:underline bg-transparent border-0 p-0 cursor-pointer"
            >
              Reset layout
            </button>
          )}

          <Link
            to="/learn"
            className="font-display text-[var(--muted)] hover:text-[var(--ink)] no-underline hidden sm:inline"
          >
            Learn Python
          </Link>

          <ReadinessPieMenu
            user={user}
            mastery={curriculum}
            onOpenRoadmap={() => setCurriculumOpen(true)}
          />

          <button
            type="button"
            onClick={() => setCurriculumOpen(true)}
            className="font-display text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer hidden lg:inline"
          >
            Curriculum
          </button>

          <button
            type="button"
            onClick={() => {
              setFocusedCitation(null);
              setTraceOpen(true);
            }}
            className="font-display text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer"
          >
            Trace ({dbDialect})
          </button>

          <button
            type="button"
            onClick={() => setAccountOpen(true)}
            className="font-display text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer hidden sm:inline"
          >
            {user ? user.display_name : 'Account'}
          </button>

          <ThemeIconButton theme={theme} onToggle={onToggleTheme} />

          <div className="h-3.5 w-[1px] bg-[var(--line)]" />

          <button
            type="button"
            disabled={Boolean(runningMode)}
            onClick={() => handleExecute('run')}
            className="inline-flex items-center gap-1.5 font-display font-medium text-[0.77rem] text-[var(--ink)] bg-[var(--surface)] hover:bg-[var(--surface-2)] border border-[var(--line-strong)] rounded-[3px] px-2.5 py-1 cursor-pointer"
          >
            <Play size={11} />
            <span>{runningMode === 'run' ? 'Running...' : 'Run tests'}</span>
          </button>

          <button
            type="button"
            disabled={Boolean(runningMode)}
            onClick={() => handleExecute('submit')}
            className="inline-flex items-center gap-1.5 font-display font-semibold text-[0.77rem] bg-[var(--btn-bg)] text-[var(--btn-ink)] border border-[var(--btn-bg)] rounded-[3px] px-2.5 py-1 cursor-pointer"
          >
            <Send size={11} />
            <span>{runningMode === 'submit' ? 'Grading...' : 'Submit code'}</span>
          </button>
        </div>
      </header>

      {/* Dynamic Resizable & Drag-to-Reorder 3-Column IDE Grid */}
      <WorkspaceThreeColumn
        layout={layout}
        onResizeAdjacent={resizeAdjacentColumns}
        onSwapColumns={swapColumns}
        onResetColumnPair={resetLayout}
        columns={{
          problem: (
            <section
              aria-label="Problem specification"
              className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
            >
              <WorkspacePaneHeader
                paneId="problem"
                dragKind="column"
                title="Problem Specification"
                rightSlot={
                  activeProblem ? (
                    <span className="font-mono text-[0.69rem] text-[var(--muted)]">
                      {activeProblem.optimal_time} · {activeProblem.optimal_space}
                    </span>
                  ) : null
                }
              />
              <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-5">
                {activeProblem ? (
                  <>
                    <div>
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="font-mono text-[0.72rem] text-[var(--muted)] truncate">
                          {activeProblem.pattern_number
                            ? `P${String(activeProblem.pattern_number).padStart(2, '0')} · ${activeProblem.pattern_name}`
                            : activeProblem.topic_label}
                        </span>
                      </div>
                      <h1 className="font-display text-[1.18rem] font-semibold m-0">
                        {activeProblem.title}
                      </h1>
                    </div>

              <CitedMarkdown content={activeProblem.statement_md} />

              <div>
                <h2 className="font-display text-[0.78rem] font-semibold text-[var(--muted)] m-0 mb-2">
                  Constraints
                </h2>
                <ul className="m-0 pl-4 space-y-1 font-mono text-[0.74rem] text-[var(--muted)]">
                  {activeProblem.constraints.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              </div>

              <div className="space-y-2.5">
                <h2 className="font-display text-[0.78rem] font-semibold text-[var(--muted)] m-0">
                  Sample Cases ({activeProblem.total_test_count} total in suite)
                </h2>
                {activeProblem.sample_cases.map((sc, idx) => (
                  <div
                    key={idx}
                    className="border border-[var(--line)] bg-[var(--surface)] rounded-[3px] p-2.5 font-mono text-[0.73rem] space-y-1"
                  >
                    <div>
                      <span className="text-[var(--muted)]">in: </span>
                      <span>{JSON.stringify(sc.inputs)}</span>
                    </div>
                    <div>
                      <span className="text-[var(--muted)]">out: </span>
                      <span>{JSON.stringify(sc.expected)}</span>
                    </div>
                    {sc.explanation && (
                      <div className="text-[var(--muted)] font-sans text-[0.75rem] pt-0.5">
                        {sc.explanation}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              <div className="border-t border-[var(--line)] pt-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-display text-[0.78rem] font-semibold text-[var(--muted)]">
                    Progressive Hints ({revealedHints}/{activeProblem.hints.length})
                  </span>
                  {revealedHints < activeProblem.hints.length && (
                    <button
                      type="button"
                      onClick={() => setRevealedHints((h) => h + 1)}
                      className="font-display text-[0.76rem] text-[var(--accent)] hover:underline bg-transparent border-0 p-0 cursor-pointer"
                    >
                      Reveal hint {revealedHints + 1}
                    </button>
                  )}
                </div>
                {activeProblem.hints.slice(0, revealedHints).map((hint, idx) => (
                  <div
                    key={idx}
                    className="border border-[var(--line)] bg-[var(--surface)] rounded-[3px] p-2.5 text-[0.8rem] text-[var(--ink)]"
                  >
                    <span className="font-mono text-[0.7rem] text-[var(--muted)] mr-1.5">
                      [{idx + 1}]
                    </span>
                    {hint}
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="text-[0.84rem] text-[var(--muted)]">Loading problem...</div>
          )}
              </div>
            </section>
          ),
          workbench: (
            <VerticalSplitWorkbench
              columnId="workbench"
              splitPct={layout.verticalSplitPct}
              swapped={layout.verticalSwapped}
              defaultSplitPct={STUDIO_LAYOUT_DEFAULTS.verticalSplitPct}
              onChangeSplitPct={setVerticalSplitPct}
              onToggleSwap={toggleVerticalSwap}
              topPane={
                <section
                  aria-label="Code editor"
                  className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
                >
                  <WorkspacePaneHeader
                    paneId="workbench"
                    dragKind="column"
                    onFlipVertical={toggleVerticalSwap}
                    title={
                      <span className="font-mono text-[0.73rem]">
                        python3 · {activeProblem?.entry_point || 'solution'}()
                      </span>
                    }
                    rightSlot={
                      <div className="flex items-center gap-2.5 text-[0.72rem] text-[var(--muted)]">
                        {astLive && astLive.syntax_valid && (
                          <span className="font-mono text-[0.69rem] hidden xl:inline">
                            est: {astLive.estimated_time_complexity} · {astLive.estimated_space_complexity}
                          </span>
                        )}
                        {activeProblem && (
                          <button
                            type="button"
                            onClick={() => setCode(activeProblem.starter_code)}
                            title="Reset to starter signature"
                            className="inline-flex items-center gap-1 text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer font-display text-[0.72rem]"
                          >
                            <RotateCcw size={11} />
                            <span>Reset</span>
                          </button>
                        )}
                      </div>
                    }
                  />

                  <div className="flex-1 min-h-[120px] relative">
                    <Editor
                      height="100%"
                      defaultLanguage="python"
                      value={code}
                      onChange={(val) => setCode(val ?? '')}
                      theme={theme === 'carbon' ? 'camelcase-carbon' : 'camelcase-paper'}
                      beforeMount={handleBeforeMount}
                      loading={
                        <textarea
                          value={code}
                          onChange={(e) => setCode(e.target.value)}
                          aria-label="Python code editor"
                          spellCheck={false}
                          className="w-full h-full p-4 bg-[var(--bg)] text-[var(--ink)] font-mono text-[0.82rem] leading-[1.58] border-0 resize-none focus:outline-none"
                        />
                      }
                      options={{
                        fontSize: 13,
                        fontFamily: 'JetBrains Mono, ui-monospace, monospace',
                        minimap: { enabled: false },
                        lineNumbersMinChars: 3,
                        scrollBeyondLastLine: false,
                        padding: { top: 12, bottom: 12 },
                        renderLineHighlight: 'line',
                        tabSize: 4,
                        automaticLayout: true,
                      }}
                    />
                  </div>
                </section>
              }
              bottomPane={
                <section
                  aria-label="Verification console"
                  className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
                >
                  <WorkspacePaneHeader
                    paneId="console"
                    dragKind="vertical"
                    onFlipVertical={toggleVerticalSwap}
                    title={
                      <div className="flex items-center gap-3.5">
                        {[
                          ['tests', 'Test Output'],
                          ['ast', 'AST Complexity'],
                          ['history', `Submissions (${submissionHistory.length})`],
                        ].map(([key, label]) => (
                          <button
                            key={key}
                            type="button"
                            onClick={() => setConsoleView(key as 'tests' | 'ast' | 'history')}
                            className={`font-display bg-transparent border-0 p-0 cursor-pointer text-[0.74rem] ${
                              consoleView === key
                                ? 'text-[var(--ink)] font-semibold'
                                : 'text-[var(--muted)]'
                            }`}
                          >
                            {label}
                          </button>
                        ))}
                      </div>
                    }
                    rightSlot={
                      execReport ? (
                        <span
                          className="font-mono text-[0.7rem]"
                          style={{
                            color: execReport.status === 'accepted' ? 'var(--pass)' : 'var(--fail)',
                          }}
                        >
                          {execReport.status} · {execReport.passed_count}/{execReport.total_count} ·{' '}
                          {execReport.runtime_ms}ms
                        </span>
                      ) : null
                    }
                  />

            <div className="flex-1 overflow-y-auto p-3.5 text-[0.79rem]">
              {consoleView === 'tests' && (
                <>
                  {!execReport ? (
                    <div className="text-[var(--muted)] text-[0.8rem]">
                      Press <code className="font-mono text-[0.74rem]">Run tests</code> (Ctrl+Enter)
                      to execute sample cases or{' '}
                      <code className="font-mono text-[0.74rem]">Submit code</code> for the hidden
                      edge-case suite.
                    </div>
                  ) : execReport.error ? (
                    <div
                      className="font-mono text-[0.76rem] whitespace-pre-wrap p-2.5 border border-[var(--line)] bg-[var(--surface)] rounded-[3px]"
                      style={{ color: 'var(--fail)' }}
                    >
                      {execReport.error}
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {execReport.mastery_update && (
                        <div className="text-[0.76rem] text-[var(--muted)] pb-1 border-b border-[var(--line)] font-mono">
                          SM-2 updated: {execReport.mastery_update.topic_slug} mastery{' '}
                          {execReport.mastery_update.mastery_score.toFixed(0)}% · next review in{' '}
                          {execReport.mastery_update.interval_days}d
                        </div>
                      )}
                      {execReport.cases.map((c) => (
                        <div
                          key={c.index}
                          className="border border-[var(--line)] bg-[var(--surface)] rounded-[3px] p-2.5 font-mono text-[0.73rem] space-y-1"
                        >
                          <div className="flex items-center justify-between">
                            <span
                              style={{ color: c.passed ? 'var(--pass)' : 'var(--fail)' }}
                            >
                              Case {c.index} {c.hidden ? '(hidden)' : ''}:{' '}
                              {c.passed ? 'PASS' : 'FAIL'}
                            </span>
                            <span className="text-[var(--muted)]">{c.runtime_ms}ms</span>
                          </div>
                          {!c.hidden && (
                            <div className="text-[var(--muted)]">
                              in: {JSON.stringify(c.inputs)}
                            </div>
                          )}
                          {(!c.passed || !c.hidden) && (
                            <div>
                              expected: {JSON.stringify(c.expected)} | actual:{' '}
                              {c.error ? c.error : JSON.stringify(c.actual)}
                            </div>
                          )}
                          {c.stdout && (
                            <div className="text-[var(--muted)]">stdout: {c.stdout}</div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}

              {consoleView === 'ast' && (
                <div className="space-y-2.5">
                  {astLive ? (
                    <>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[0.74rem]">
                        {[
                          ['Est. Time', astLive.estimated_time_complexity],
                          ['Est. Space', astLive.estimated_space_complexity],
                          ['Loop Depth', String(astLive.max_loop_depth)],
                          ['Branches', String(astLive.cyclomatic_complexity)],
                        ].map(([k, v]) => (
                          <div
                            key={k}
                            className="border border-[var(--line)] bg-[var(--surface)] rounded-[3px] p-2"
                          >
                            <div className="text-[0.68rem] text-[var(--muted)]">{k}</div>
                            <div className="font-medium mt-0.5">{v}</div>
                          </div>
                        ))}
                      </div>
                      {astLive.observations.length > 0 ? (
                        <ul className="m-0 pl-4 space-y-1 text-[0.78rem] text-[var(--muted)]">
                          {astLive.observations.map((obs, idx) => (
                            <li key={idx}>{obs}</li>
                          ))}
                        </ul>
                      ) : (
                        <div className="text-[0.78rem] text-[var(--muted)]">
                          AST gate clean: no forbidden imports or quadratic container anti-patterns
                          flagged.
                        </div>
                      )}
                    </>
                  ) : (
                    <div className="text-[var(--muted)]">Parsing candidate buffer...</div>
                  )}
                </div>
              )}

              {consoleView === 'history' && (
                <div className="divide-y divide-[var(--line)] font-mono text-[0.73rem]">
                  {submissionHistory.length === 0 ? (
                    <div className="text-[var(--muted)] font-sans text-[0.79rem]">
                      No runs recorded for this problem yet.
                    </div>
                  ) : (
                    submissionHistory.map((s) => (
                      <div key={s.id} className="py-1.5 flex items-center justify-between gap-2">
                        <span
                          style={{
                            color: s.status === 'accepted' ? 'var(--pass)' : 'var(--muted)',
                          }}
                        >
                          {s.mode} · {s.status} ({s.passed_count}/{s.total_count})
                        </span>
                        <span className="text-[var(--muted)]">
                          {s.estimated_time} · {s.runtime_ms}ms
                        </span>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
                </section>
              }
            />
          ),
          coach: (
            <section
              aria-label="Socratic coaching and reference thread"
              className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
            >
              <WorkspacePaneHeader
                paneId="coach"
                dragKind="column"
                title="Socratic Notes & Search"
                rightSlot={
                  messages.length > 0 ? (
                    <button
                      type="button"
                      onClick={() => {
                        setMessages([]);
                        setSessionId(null);
                      }}
                      className="font-display text-[0.72rem] text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer"
                    >
                      Clear thread
                    </button>
                  ) : null
                }
              />

          <div className="flex-1 overflow-y-auto px-4 py-3 divide-y divide-[var(--line)]">
            {messages.length === 0 ? (
              <div className="py-4 space-y-4">
                <p className="text-[0.84rem] text-[var(--muted)] m-0 leading-relaxed">
                  Ask about invariants, edge cases, complexity trade-offs, or your current editor
                  buffer. Every answer cites retrieved sections and records its LangGraph trace.
                </p>
                <div className="space-y-1.5">
                  {[
                    'Check invariant and edge cases for my current code',
                    'Review my code and analyze my complexity',
                    'Why does 1D 0/1 Knapsack iterate capacity backward?',
                    'Build me a prioritized study plan from my curriculum',
                  ].map((starter) => (
                    <button
                      key={starter}
                      type="button"
                      onClick={() => sendQuestion(starter)}
                      className="w-full text-left px-3 py-2 border border-[var(--line)] hover:border-[var(--line-strong)] bg-[var(--surface)] rounded-[3px] text-[0.8rem] text-[var(--ink)] cursor-pointer block"
                    >
                      {starter}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <article key={msg.id} className="py-3.5 first:pt-1">
                  <div className="font-mono text-[0.69rem] text-[var(--faint)] mb-1.5">
                    {msg.role === 'user' ? 'Query' : 'camelCase'}
                  </div>

                  {msg.role === 'user' ? (
                    <p className="m-0 text-[0.86rem] font-medium text-[var(--ink)] whitespace-pre-wrap">
                      {msg.content}
                    </p>
                  ) : (
                    <>
                      {msg.content ? (
                        <CitedMarkdown
                          content={msg.content}
                          onCitationClick={(idx) => {
                            if (msg.node_spans) {
                              setLatestTraceMeta({
                                spans: msg.node_spans,
                                route: msg.route,
                                groundedness: msg.groundedness,
                                citations: msg.citations,
                                diagnostics: msg.retrieval_diagnostics,
                              });
                            }
                            setFocusedCitation(idx);
                            setTraceOpen(true);
                          }}
                        />
                      ) : (
                        <div className="font-mono text-[0.74rem] text-[var(--muted)]">
                          {activeSpans.length > 0
                            ? `${activeSpans[activeSpans.length - 1].node}...`
                            : 'routing...'}
                        </div>
                      )}

                      {msg.route && (
                        <div className="mt-2 pt-2 border-t border-[var(--line)] flex items-center justify-between gap-2 font-mono text-[0.69rem] text-[var(--muted)]">
                          <span>
                            {msg.route} · {msg.citations?.length ?? 0} refs ·{' '}
                            {(msg.groundedness ?? 1).toFixed(2)} grounded ·{' '}
                            {(msg.total_latency_ms ?? 0).toFixed(1)}ms
                          </span>
                          <button
                            type="button"
                            onClick={() => {
                              setLatestTraceMeta({
                                spans: msg.node_spans || [],
                                route: msg.route,
                                groundedness: msg.groundedness,
                                citations: msg.citations,
                                diagnostics: msg.retrieval_diagnostics,
                              });
                              setFocusedCitation(null);
                              setTraceOpen(true);
                            }}
                            className="text-[var(--ink)] hover:underline bg-transparent border-0 p-0 cursor-pointer font-mono text-[0.69rem]"
                          >
                            Inspect trace
                          </button>
                        </div>
                      )}
                    </>
                  )}
                </article>
              ))
            )}
            <div ref={threadEndRef} />
          </div>

          {/* Prompt Actions + Flat Input Box */}
          <div className="shrink-0 border-t border-[var(--line)] p-3 bg-[var(--surface)] space-y-2">
            <div className="flex items-center gap-3 overflow-x-auto text-[0.73rem]">
              {[
                ['Check invariant', 'Give me a subtle nudge on checking the loop invariant'],
                ['Review complexity', 'Review my code and analyze my complexity'],
                ['Next topic', 'Build me a study plan for my next topic'],
              ].map(([shortLabel, fullPrompt]) => (
                <button
                  key={shortLabel}
                  type="button"
                  disabled={streaming}
                  onClick={() => sendQuestion(fullPrompt)}
                  className="font-display text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer shrink-0"
                >
                  {shortLabel}
                </button>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendQuestion(promptInput);
              }}
              className="flex items-center gap-2 border border-[var(--line-strong)] bg-[var(--bg)] rounded-[3px] px-2.5 py-1.5"
            >
              <input
                type="text"
                value={promptInput}
                onChange={(e) => setPromptInput(e.target.value)}
                disabled={streaming}
                aria-label="Ask about algorithms or active code"
                placeholder="Ask about invariants, complexity, or your code..."
                className="flex-1 bg-transparent text-[0.83rem] text-[var(--ink)] placeholder:text-[var(--faint)] focus:outline-none"
              />
              <button
                type="submit"
                disabled={streaming || !promptInput.trim()}
                aria-label="Send query"
                className="p-1 bg-[var(--btn-bg)] text-[var(--btn-ink)] rounded-[3px] border-0 cursor-pointer disabled:opacity-40"
              >
                <ArrowUp size={13} />
              </button>
            </form>
          </div>
            </section>
          ),
        }}
      />

      <CommandPalette
        open={paletteOpen}
        initialQuery={paletteSeed}
        onClose={() => setPaletteOpen(false)}
        problems={problems}
        solvedSlugs={solvedSet}
        activeProblemSlug={activeProblem?.slug || ''}
        theme={theme}
        onSelectProblem={handleSelectProblem}
        onRunTests={() => handleExecute('run')}
        onSubmitCode={() => handleExecute('submit')}
        onOpenCurriculum={() => setCurriculumOpen(true)}
        onOpenTrace={() => setTraceOpen(true)}
        onOpenAccount={() => setAccountOpen(true)}
        onToggleTheme={onToggleTheme}
      />

      <CurriculumDrawer
        open={curriculumOpen}
        onClose={() => setCurriculumOpen(false)}
        curriculum={curriculum}
        onSelectProblem={handleSelectProblem}
      />

      <TraceDrawer
        open={traceOpen}
        onClose={() => setTraceOpen(false)}
        latestSpans={latestTraceMeta.spans}
        latestRoute={latestTraceMeta.route}
        latestGroundedness={latestTraceMeta.groundedness}
        latestCitations={latestTraceMeta.citations}
        latestDiagnostics={latestTraceMeta.diagnostics}
        focusedCitationIndex={focusedCitation}
      />

      <AccountModal
        open={accountOpen}
        onClose={() => setAccountOpen(false)}
        workspaceId={workspaceId}
        user={user}
        onAuthUpdated={(wsId, nextUser) => {
          setWorkspaceId(wsId);
          setUser(nextUser);
          fetchMastery().then(setCurriculum).catch(() => {});
        }}
      />
    </div>
  );
}
