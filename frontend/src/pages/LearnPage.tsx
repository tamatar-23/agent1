import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Editor, { type BeforeMount } from '@monaco-editor/react';
import {
  ArrowRight,
  ArrowUp,
  Check,
  ChevronDown,
  ChevronRight,
  Play,
  RotateCcw,
} from 'lucide-react';
import { Wordmark } from '../components/Wordmark';
import { ThemeIconButton } from '../components/ThemeIconButton';
import { ReadinessPieMenu } from '../components/ReadinessPieMenu';
import { AccountModal } from '../components/AccountModal';
import { CitedMarkdown } from '../components/CitedMarkdown';
import {
  FlowingTrackMap,
  LessonExecutionFlowStepper,
} from '../components/FlowingLessonDiagram';
import {
  VerticalSplitWorkbench,
  WorkspacePaneHeader,
  WorkspaceThreeColumn,
  useWorkspaceLayout,
} from '../components/WorkspaceLayout';
import {
  fetchLearnOverview,
  fetchMastery,
  initWorkspaceSession,
  runLearnDrill,
  streamChatTurn,
} from '../lib/api';
import type {
  CitationItem,
  CurriculumSnapshot,
  LearnDrillRunReport,
  LearnLesson,
  LearnOverview,
  NodeSpan,
  ThemeMode,
  ThreadMessage,
  UserProfile,
} from '../lib/types';

interface LearnPageProps {
  theme: ThemeMode;
  onToggleTheme: () => void;
}

const DRILL_STORAGE_PREFIX = 'camelcase_learn_drill_';

const LEARN_LAYOUT_DEFAULTS = {
  colOrder: ['curriculum', 'workbench', 'tutor'] as [string, string, string],
  widthsById: { curriculum: 23, workbench: 52, tutor: 25 },
  verticalSplitPct: 56,
};

export function LearnPage({ theme, onToggleTheme }: LearnPageProps) {
  const [searchParams, setSearchParams] = useSearchParams();

  const {
    layout,
    isCustomized,
    swapColumns,
    resizeAdjacentColumns,
    setVerticalSplitPct,
    toggleVerticalSwap,
    resetLayout,
  } = useWorkspaceLayout('camelcase_layout_learn_v1', LEARN_LAYOUT_DEFAULTS);

  const [workspaceId, setWorkspaceId] = useState('');
  const [user, setUser] = useState<UserProfile | null>(null);
  const [accountOpen, setAccountOpen] = useState(false);

  const [overview, setOverview] = useState<LearnOverview | null>(null);
  const [mastery, setMastery] = useState<CurriculumSnapshot | null>(null);
  const [activeSlug, setActiveSlug] = useState<string>(
    searchParams.get('lesson') || 'variables-and-guards',
  );
  const [collapsedTracks, setCollapsedTracks] = useState<Record<string, boolean>>({});
  const [showTrackMap, setShowTrackMap] = useState(true);
  const [stepIndex, setStepIndex] = useState(0);

  const [drillCode, setDrillCode] = useState('');
  const [showHint, setShowHint] = useState(false);
  const [runningDrill, setRunningDrill] = useState(false);
  const [drillReport, setDrillReport] = useState<LearnDrillRunReport | null>(null);

  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ThreadMessage[]>([]);
  const [promptInput, setPromptInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [activeSpans, setActiveSpans] = useState<NodeSpan[]>([]);
  const threadEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const sess = await initWorkspaceSession();
        if (cancelled) return;
        setWorkspaceId(sess.workspace_id);
        setUser(sess.user);

        const [learnData, masteryData] = await Promise.all([
          fetchLearnOverview(),
          fetchMastery(),
        ]);
        if (cancelled) return;
        setOverview(learnData);
        setMastery(masteryData);

        const requested = searchParams.get('lesson');
        if (requested && learnData.lessons.some((l) => l.slug === requested)) {
          setActiveSlug(requested);
        } else if (learnData.lessons[0]) {
          setActiveSlug(learnData.lessons[0].slug);
        }
      } catch (err) {
        console.error('Failed to initialize Python academy:', err);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const activeLesson = useMemo<LearnLesson | undefined>(
    () =>
      overview?.lessons.find((l) => l.slug === activeSlug) ?? overview?.lessons[0],
    [overview, activeSlug],
  );

  useEffect(() => {
    if (!activeLesson) return;
    const saved = localStorage.getItem(`${DRILL_STORAGE_PREFIX}${activeLesson.slug}`);
    setDrillCode(saved ?? activeLesson.starter_code);
    setStepIndex(0);
    setShowHint(false);
    setDrillReport(null);
  }, [activeLesson?.slug]);

  const selectLesson = useCallback(
    (slug: string) => {
      setActiveSlug(slug);
      setSearchParams({ lesson: slug }, { replace: true });
    },
    [setSearchParams],
  );

  const handleRunDrill = useCallback(async () => {
    if (!activeLesson || runningDrill) return;
    setRunningDrill(true);
    try {
      const rep = await runLearnDrill(activeLesson.slug, drillCode);
      setDrillReport(rep);
      if (rep.status === 'accepted') {
        const [freshLearn, freshMastery] = await Promise.all([
          fetchLearnOverview(),
          fetchMastery(),
        ]);
        setOverview(freshLearn);
        setMastery(freshMastery);
      }
    } catch (err) {
      setDrillReport({
        lesson_slug: activeLesson.slug,
        status: 'error',
        error: err instanceof Error ? err.message : 'Execution failed',
        passed_count: 0,
        total_count: 0,
        runtime_ms: 0,
        cases: [],
        ast_analysis: {
          is_safe: true,
          syntax_valid: true,
          functions: [],
          max_loop_depth: 0,
          has_recursion: false,
          recursive_calls_per_body: 0,
          has_memoization: false,
          uses_sorting: false,
          uses_heap: false,
          uses_binary_search_idiom: false,
          allocates_linear_containers: false,
          cyclomatic_complexity: 1,
          estimated_time_complexity: 'O(1)',
          estimated_space_complexity: 'O(1)',
          observations: [],
        },
        completed: false,
        newly_completed: false,
        completed_count: overview?.completed_count ?? 0,
        total_lessons: 14,
        readiness_score: mastery?.readiness_score ?? 0,
        python_track: mastery?.python_track ?? {
          completed: 0,
          total: 14,
          completed_slugs: [],
        },
      });
    } finally {
      setRunningDrill(false);
    }
  }, [activeLesson, drillCode, runningDrill, overview, mastery]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
        e.preventDefault();
        handleRunDrill();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleRunDrill]);

  const askTutor = useCallback(
    async (rawPrompt: string) => {
      const q = rawPrompt.trim();
      if (!q || streaming || !activeLesson) return;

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

      const contextualQuestion = `[Beginner Python Lesson ${activeLesson.number}: ${activeLesson.title} (${activeLesson.library_focus})] ${q}`;

      try {
        await streamChatTurn(
          {
            question: contextualQuestion,
            sessionId,
            problemSlug: activeLesson.next_studio_problem_slug,
            code: drillCode,
            lastExecution: drillReport,
          },
          {
            onSession: (sid) => setSessionId(sid),
            onNodeComplete: (span) => setActiveSpans((prev) => [...prev, span]),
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
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantTurnId
                    ? {
                        ...m,
                        content: (donePayload.answer as string) || m.content,
                        citations,
                        route: donePayload.route as string,
                        groundedness: donePayload.groundedness as number,
                        node_spans: spans,
                      }
                    : m,
                ),
              );
            },
          },
        );
      } catch (err) {
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantTurnId
              ? {
                  ...m,
                  content: err instanceof Error ? err.message : 'Tutor request failed.',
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
    [activeLesson, drillCode, drillReport, sessionId, streaming],
  );

  const handleBeforeMount: BeforeMount = (monaco) => {
    monaco.editor.defineTheme('camelcase-carbon', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '636058', fontStyle: 'italic' },
        { token: 'keyword', foreground: 'c87d55' },
        { token: 'string', foreground: '8ab096' },
      ],
      colors: {
        'editor.background': '#0b0c0e',
        'editor.foreground': '#efece6',
        'editorLineNumber.foreground': '#4a4843',
        'editor.lineHighlightBackground': '#111317',
      },
    });
    monaco.editor.defineTheme('camelcase-paper', {
      base: 'vs',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '86837a', fontStyle: 'italic' },
        { token: 'keyword', foreground: '9e542e' },
      ],
      colors: {
        'editor.background': '#f6f5f1',
        'editor.foreground': '#141413',
        'editor.lineHighlightBackground': '#eeece5',
      },
    });
  };

  const nextLesson = useMemo(() => {
    if (!overview || !activeLesson) return null;
    const idx = overview.lessons.findIndex((l) => l.slug === activeLesson.slug);
    return idx >= 0 && idx + 1 < overview.lessons.length
      ? overview.lessons[idx + 1]
      : null;
  }, [overview, activeLesson]);

  const curriculumColumn = (
    <aside
      aria-label="Python DSA curriculum menu"
      className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
    >
      <WorkspacePaneHeader
        paneId="curriculum"
        dragKind="column"
        title="Curriculum (4 Tracks)"
        rightSlot={
          overview ? (
            <span className="font-mono text-[0.68rem] text-[var(--muted)]">
              {overview.completed_count}/{overview.total_count}
            </span>
          ) : null
        }
      />

      <div className="flex-1 min-h-0 overflow-y-auto p-3.5 space-y-3">
        {!overview ? (
          <p className="font-mono text-[0.75rem] text-[var(--muted)]">
            Loading 14 lessons...
          </p>
        ) : (
          overview.tracks.map((track) => {
            const isCollapsed = Boolean(collapsedTracks[track.slug]);
            const trackLessons = overview.lessons.filter(
              (l) => l.track_slug === track.slug,
            );
            return (
              <div
                key={track.slug}
                className="border border-[var(--line)] rounded-[4px] overflow-hidden bg-[var(--surface)]"
              >
                <button
                  type="button"
                  onClick={() =>
                    setCollapsedTracks((prev) => ({
                      ...prev,
                      [track.slug]: !prev[track.slug],
                    }))
                  }
                  aria-expanded={!isCollapsed}
                  className="w-full px-3 py-2.5 flex items-center justify-between gap-2 bg-transparent border-0 cursor-pointer text-left"
                >
                  <div className="min-w-0">
                    <div className="font-mono text-[0.66rem] text-[var(--muted)]">
                      TRACK {track.order} · {track.completed_count}/{track.total_count}
                    </div>
                    <div className="font-display text-[0.82rem] font-semibold text-[var(--ink)] truncate">
                      {track.title}
                    </div>
                  </div>
                  {isCollapsed ? (
                    <ChevronRight size={14} className="text-[var(--muted)] shrink-0" />
                  ) : (
                    <ChevronDown size={14} className="text-[var(--muted)] shrink-0" />
                  )}
                </button>

                {!isCollapsed && (
                  <div className="border-t border-[var(--line)] divide-y divide-[var(--line)] bg-[var(--bg)]">
                    {trackLessons.map((ls) => {
                      const selected = ls.slug === activeLesson?.slug;
                      return (
                        <button
                          key={ls.slug}
                          type="button"
                          onClick={() => selectLesson(ls.slug)}
                          className={`w-full px-3 py-2 text-left flex items-start justify-between gap-2 border-0 cursor-pointer ${
                            selected
                              ? 'bg-[var(--surface-2)]'
                              : 'bg-transparent hover:bg-[var(--surface)]'
                          }`}
                        >
                          <div className="min-w-0">
                            <div className="flex items-center gap-1.5">
                              <span className="font-mono text-[0.69rem] text-[var(--muted)]">
                                {String(ls.number).padStart(2, '0')}
                              </span>
                              <span className="font-display text-[0.8rem] font-medium text-[var(--ink)] truncate">
                                {ls.title}
                              </span>
                            </div>
                            <div className="font-mono text-[0.66rem] text-[var(--muted)] truncate mt-0.5">
                              {ls.library_focus}
                            </div>
                          </div>
                          {ls.completed && (
                            <Check
                              size={13}
                              style={{ color: 'var(--pass)' }}
                              className="shrink-0 mt-0.5"
                            />
                          )}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </aside>
  );

  const lessonGuideTopPane = (
    <section
      aria-label="Interactive Python lesson and flow graph"
      className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
    >
      <WorkspacePaneHeader
        paneId="workbench"
        dragKind="column"
        onFlipVertical={toggleVerticalSwap}
        title={
          activeLesson
            ? `Lesson ${String(activeLesson.number).padStart(2, '0')} · ${activeLesson.title}`
            : 'Lesson Guide'
        }
        rightSlot={
          <button
            type="button"
            onClick={() => setShowTrackMap((prev) => !prev)}
            className="font-display text-[0.72rem] text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer"
          >
            {showTrackMap ? 'Hide flow map' : 'Show flow map'}
          </button>
        }
      />

      <div className="flex-1 min-h-0 overflow-y-auto p-5 space-y-5">
        {overview && showTrackMap && (
          <FlowingTrackMap
            lessons={overview.lessons}
            activeSlug={activeLesson?.slug ?? ''}
            onSelectLesson={selectLesson}
          />
        )}

        {activeLesson && (
          <>
            <div className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-[0.71rem] text-[var(--accent)]">
                  LESSON {String(activeLesson.number).padStart(2, '0')} ·{' '}
                  {activeLesson.library_focus}
                </span>
                <span className="font-mono text-[0.7rem] text-[var(--muted)]">
                  {activeLesson.reading_minutes} min read
                  {activeLesson.completed ? ' · Completed' : ''}
                </span>
              </div>
              <h1 className="font-display text-[1.32rem] font-semibold m-0 leading-[1.2]">
                {activeLesson.title}
              </h1>
              <p className="text-[0.86rem] text-[var(--muted)] m-0">
                {activeLesson.subtitle}
              </p>
            </div>

            <div className="border-l-2 border-[var(--accent)] bg-[var(--surface)] px-3.5 py-2.5 rounded-r-[4px]">
              <div className="font-mono text-[0.67rem] uppercase tracking-wider text-[var(--accent)] mb-0.5">
                Return Value Pattern
              </div>
              <p className="text-[0.8rem] text-[var(--ink)] m-0 leading-[1.5]">
                {activeLesson.return_pattern_note}
              </p>
            </div>

            <div className="cc-prose">
              <CitedMarkdown content={activeLesson.guide_md} />
            </div>

            <LessonExecutionFlowStepper
              lesson={activeLesson}
              stepIndex={stepIndex}
              onStepChange={setStepIndex}
            />
          </>
        )}
      </div>
    </section>
  );

  const microDrillBottomPane = (
    <section
      aria-label="Interactive Python micro-drill"
      className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
    >
      <WorkspacePaneHeader
        paneId="drill"
        dragKind="vertical"
        onFlipVertical={toggleVerticalSwap}
        title={
          <span className="font-mono text-[0.73rem]">
            Micro-Drill · {activeLesson?.entry_point || 'drill'}()
          </span>
        }
        rightSlot={
          activeLesson ? (
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setShowHint((prev) => !prev)}
                className="font-display text-[0.72rem] text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 px-1.5 py-0.5 cursor-pointer"
              >
                {showHint ? 'Hide hint' : 'Show hint'}
              </button>
              <button
                type="button"
                onClick={() => {
                  localStorage.removeItem(`${DRILL_STORAGE_PREFIX}${activeLesson.slug}`);
                  setDrillCode(activeLesson.starter_code);
                  setDrillReport(null);
                }}
                title="Reset starter code"
                className="inline-flex items-center p-1 text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 cursor-pointer"
              >
                <RotateCcw size={12} />
              </button>
              <button
                type="button"
                disabled={runningDrill}
                onClick={handleRunDrill}
                className="inline-flex items-center gap-1 font-display font-semibold text-[0.73rem] bg-[var(--btn-bg)] text-[var(--btn-ink)] border border-[var(--btn-bg)] rounded-[3px] px-2.5 py-0.5 cursor-pointer disabled:opacity-50"
              >
                <Play size={10} />
                <span>{runningDrill ? 'Checking...' : 'Run check'}</span>
              </button>
            </div>
          ) : null
        }
      />

      {activeLesson && (
        <>
          <div className="shrink-0 px-3.5 py-2 text-[0.78rem] text-[var(--muted)] border-b border-[var(--line)] bg-[var(--surface)]">
            <div>{activeLesson.drill_prompt}</div>
            {showHint && (
              <div className="mt-1.5 p-2 bg-[var(--bg)] border border-[var(--line)] rounded-[3px] text-[var(--ink)] text-[0.76rem]">
                <CitedMarkdown content={activeLesson.solution_hint} />
              </div>
            )}
          </div>

          <div className="flex-1 min-h-[96px] relative">
            <Editor
              height="100%"
              defaultLanguage="python"
              theme={theme === 'carbon' ? 'camelcase-carbon' : 'camelcase-paper'}
              beforeMount={handleBeforeMount}
              value={drillCode}
              onChange={(val) => {
                const next = val ?? '';
                setDrillCode(next);
                localStorage.setItem(
                  `${DRILL_STORAGE_PREFIX}${activeLesson.slug}`,
                  next,
                );
              }}
              options={{
                minimap: { enabled: false },
                fontSize: 13,
                fontFamily: 'JetBrains Mono, monospace',
                lineNumbersMinChars: 3,
                scrollBeyondLastLine: false,
                padding: { top: 8, bottom: 8 },
                automaticLayout: true,
              }}
            />
          </div>

          {drillReport && (
            <div className="shrink-0 max-h-[38%] overflow-y-auto p-3 space-y-1.5 border-t border-[var(--line)] bg-[var(--surface)] text-[0.76rem]">
              <div className="flex items-center justify-between">
                <span
                  className="font-mono font-semibold"
                  style={{
                    color:
                      drillReport.status === 'accepted'
                        ? 'var(--pass)'
                        : 'var(--fail)',
                  }}
                >
                  {drillReport.status === 'accepted'
                    ? `Passed ${drillReport.passed_count}/${drillReport.total_count} checks (${drillReport.runtime_ms} ms)`
                    : `${drillReport.status.replace('_', ' ')} (${drillReport.passed_count}/${drillReport.total_count})`}
                </span>
                <span className="font-mono text-[0.69rem] text-[var(--muted)]">
                  AST est. {drillReport.ast_analysis?.estimated_time_complexity ?? 'O(n)'}
                </span>
              </div>

              {drillReport.error && (
                <pre className="m-0 p-2 bg-[var(--bg)] border border-[var(--line)] rounded-[3px] text-[0.72rem] text-[var(--fail)] overflow-x-auto">
                  {drillReport.error}
                </pre>
              )}

              <div className="space-y-1">
                {drillReport.cases.slice(0, 3).map((c) => (
                  <div
                    key={c.index}
                    className="font-mono text-[0.71rem] flex flex-wrap items-center justify-between gap-2 bg-[var(--bg)] border border-[var(--line)] rounded-[3px] px-2.5 py-1"
                  >
                    <span style={{ color: c.passed ? 'var(--pass)' : 'var(--fail)' }}>
                      Case {c.index}: {c.passed ? 'OK' : 'FAIL'}
                    </span>
                    <span className="text-[var(--muted)] truncate">
                      {c.error
                        ? c.error
                        : c.hidden
                          ? 'Hidden edge case verified'
                          : `expected ${JSON.stringify(c.expected)} | got ${JSON.stringify(c.actual)}`}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="shrink-0 px-3.5 py-2 border-t border-[var(--line)] bg-[var(--surface)] flex flex-wrap items-center justify-between gap-2 text-[0.75rem]">
            <Link
              to={`/studio?problem=${activeLesson.next_studio_problem_slug}`}
              className="font-display font-medium text-[var(--muted)] hover:text-[var(--ink)] no-underline inline-flex items-center gap-1"
            >
              <span>Practice in Studio: {activeLesson.next_studio_problem_title}</span>
              <ArrowRight size={12} />
            </Link>

            {nextLesson && (
              <button
                type="button"
                onClick={() => selectLesson(nextLesson.slug)}
                className="font-display font-semibold text-[var(--ink)] hover:underline bg-transparent border-0 p-0 cursor-pointer inline-flex items-center gap-1"
              >
                <span>
                  Next: {String(nextLesson.number).padStart(2, '0')}. {nextLesson.title}
                </span>
                <ArrowRight size={12} />
              </button>
            )}
          </div>
        </>
      )}
    </section>
  );

  const workbenchColumn = (
    <VerticalSplitWorkbench
      columnId="workbench"
      topPane={lessonGuideTopPane}
      bottomPane={microDrillBottomPane}
      splitPct={layout.verticalSplitPct}
      swapped={layout.verticalSwapped}
      defaultSplitPct={LEARN_LAYOUT_DEFAULTS.verticalSplitPct}
      onChangeSplitPct={setVerticalSplitPct}
      onToggleSwap={toggleVerticalSwap}
    />
  );

  const tutorColumn = (
    <aside
      aria-label="Beginner Socratic Python tutor"
      className="h-full min-h-0 flex flex-col bg-[var(--bg)]"
    >
      <WorkspacePaneHeader
        paneId="tutor"
        dragKind="column"
        title="Python Tutor"
        rightSlot={
          <span className="font-mono text-[0.68rem] text-[var(--muted)]">
            Beginner mode
          </span>
        }
      />

      <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="space-y-3">
            <p className="text-[0.8rem] text-[var(--muted)] m-0 leading-[1.55]">
              Ask anything about Python syntax, return values, or why your micro-drill
              behaves the way it does.
            </p>
            <div className="space-y-1.5">
              {[
                'Explain how return values work in this lesson from scratch',
                'Walk through my current drill code line by line',
                'What beginner mistake should I avoid here?',
              ].map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => askTutor(q)}
                  className="w-full text-left text-[0.76rem] text-[var(--ink)] bg-[var(--surface)] hover:bg-[var(--surface-2)] border border-[var(--line)] rounded-[3px] px-3 py-2 cursor-pointer"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m) => (
            <div key={m.id} className="space-y-1">
              <div className="font-mono text-[0.66rem] uppercase tracking-wider text-[var(--muted)]">
                {m.role === 'user' ? 'You' : 'Tutor'}
              </div>
              <div className="cc-prose text-[0.82rem]">
                <CitedMarkdown content={m.content || (streaming ? '...' : '')} />
              </div>
            </div>
          ))
        )}
        {streaming && activeSpans.length > 0 && (
          <div className="font-mono text-[0.68rem] text-[var(--muted)]">
            {activeSpans[activeSpans.length - 1]?.node}
          </div>
        )}
        <div ref={threadEndRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          askTutor(promptInput);
        }}
        className="p-3 border-t border-[var(--line)] bg-[var(--surface)] flex items-center gap-2"
      >
        <input
          type="text"
          value={promptInput}
          onChange={(e) => setPromptInput(e.target.value)}
          placeholder="Ask about syntax, return values, stdlib..."
          aria-label="Ask the Python tutor"
          className="flex-1 bg-[var(--bg)] border border-[var(--line-strong)] rounded-[3px] px-2.5 py-1.5 text-[0.8rem] text-[var(--ink)] focus:outline-none"
        />
        <button
          type="submit"
          disabled={streaming || !promptInput.trim()}
          aria-label="Send tutor question"
          className="p-1.5 bg-[var(--btn-bg)] text-[var(--btn-ink)] rounded-[3px] border-0 cursor-pointer disabled:opacity-40"
        >
          <ArrowUp size={14} />
        </button>
      </form>
    </aside>
  );

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-[var(--bg)] text-[var(--ink)]">
      {/* Shared 38px Top Rail */}
      <header className="h-[38px] shrink-0 px-3.5 border-b border-[var(--line)] flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <Wordmark to="/" size="sm" />
          <span className="text-[var(--faint)] text-[0.8rem]">/</span>
          <span className="font-display text-[0.82rem] font-semibold text-[var(--ink)]">
            Learn Python
          </span>
          {overview && (
            <span className="font-mono text-[0.71rem] text-[var(--muted)] hidden sm:inline">
              {overview.completed_count}/{overview.total_count} completed
            </span>
          )}
        </div>

        <div className="flex items-center gap-3 shrink-0 text-[0.78rem]">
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
            to="/studio"
            className="font-display text-[var(--muted)] hover:text-[var(--ink)] no-underline"
          >
            Studio
          </Link>

          <button
            type="button"
            onClick={() => setAccountOpen(true)}
            className="font-display text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 p-0 cursor-pointer hidden sm:inline"
          >
            {user ? user.display_name : 'Account'}
          </button>

          <ReadinessPieMenu user={user} mastery={mastery} />

          <ThemeIconButton theme={theme} onToggle={onToggleTheme} />
        </div>
      </header>

      <WorkspaceThreeColumn
        layout={layout}
        columns={{
          curriculum: curriculumColumn,
          workbench: workbenchColumn,
          tutor: tutorColumn,
        }}
        onResizeAdjacent={resizeAdjacentColumns}
        onSwapColumns={swapColumns}
        onResetColumnPair={resetLayout}
      />

      <AccountModal
        open={accountOpen}
        onClose={() => setAccountOpen(false)}
        workspaceId={workspaceId}
        user={user}
        onAuthUpdated={(wsId, nextUser) => {
          setWorkspaceId(wsId);
          setUser(nextUser);
          fetchLearnOverview().then(setOverview).catch(() => {});
          fetchMastery().then(setMastery).catch(() => {});
        }}
      />
    </div>
  );
}
