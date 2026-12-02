export type ThemeMode = 'carbon' | 'paper';

export type ProviderId = 'local' | 'groq' | 'openai' | 'gemini' | 'ollama';

export interface ProviderConfig {
  provider: ProviderId;
  model: string;
  apiKey: string;
  ollamaUrl: string;
}

export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  oauth_provider?: 'github' | 'google' | string | null;
  avatar_url?: string | null;
}

export interface AuthProvidersStatus {
  jwt_enabled: boolean;
  github: { enabled: boolean; configured: boolean; dev_sandbox: boolean };
  google: { enabled: boolean; configured: boolean; dev_sandbox: boolean };
}

export interface SampleCase {
  inputs: Record<string, unknown>;
  expected: unknown;
  explanation?: string;
}

export interface ProblemSpec {
  slug: string;
  title: string;
  topic_slug: string;
  topic_label: string;
  difficulty: 'Easy' | 'Medium' | 'Hard' | string;
  entry_point: string;
  optimal_time: string;
  optimal_space: string;
  statement_md: string;
  constraints: string[];
  starter_code: string;
  hints: string[];
  invariant_note: string;
  pattern_number?: number;
  pattern_name?: string;
  sample_cases: SampleCase[];
  total_test_count: number;
}

export interface ASTAnalysis {
  is_safe: boolean;
  syntax_valid: boolean;
  error_message?: string | null;
  functions: string[];
  max_loop_depth: number;
  has_recursion: boolean;
  recursive_calls_per_body: number;
  has_memoization: boolean;
  uses_sorting: boolean;
  uses_heap: boolean;
  uses_binary_search_idiom: boolean;
  allocates_linear_containers: boolean;
  cyclomatic_complexity: number;
  estimated_time_complexity: string;
  estimated_space_complexity: string;
  observations: string[];
}

export interface CaseRunReport {
  index: number;
  hidden: boolean;
  passed: boolean;
  inputs: Record<string, unknown>;
  expected: unknown;
  actual: unknown;
  error?: string | null;
  stdout?: string;
  runtime_ms: number;
}

export interface ExecutionReport {
  submission_id?: string;
  mode?: 'run' | 'submit';
  status: string;
  error?: string | null;
  passed_count: number;
  total_count: number;
  runtime_ms: number;
  optimal_time?: string;
  optimal_space?: string;
  cases: CaseRunReport[];
  ast_analysis: ASTAnalysis;
  mastery_update?: {
    topic_slug: string;
    mastery_score: number;
    interval_days: number;
    repetitions: number;
  };
}

export interface CitationItem {
  index: number;
  chunk_id: string;
  topic: string;
  section_title: string;
  rrf_score: number;
  dense_rank: number;
  bm25_rank: number;
  excerpt: string;
}

export interface NodeSpan {
  node: string;
  duration_ms: number;
  detail: string;
}

export interface RetrievedChunkDiagnostic {
  chunk_id: string;
  citation_index: number;
  doc_slug: string;
  topic: string;
  category: string;
  section_title: string;
  content: string;
  dense_score: number;
  dense_rank: number;
  bm25_score: number;
  bm25_rank: number;
  rrf_score: number;
  rank_delta_vs_dense: number;
}

export interface RetrievalDiagnostics {
  query?: string;
  backend?: string;
  total_indexed_chunks?: number;
  hybrid?: RetrievedChunkDiagnostic[];
  dense_only?: RetrievedChunkDiagnostic[];
  bm25_only?: RetrievedChunkDiagnostic[];
}

export interface ThreadMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: CitationItem[];
  route?: string;
  groundedness?: number;
  total_latency_ms?: number;
  node_spans?: NodeSpan[];
  retrieval_diagnostics?: RetrievalDiagnostics;
}

export interface SkillNodeStatus {
  slug: string;
  title: string;
  tier: number;
  prerequisites: string[];
  problem_slugs: string[];
  summary: string;
  mastery_score: number;
  status: 'ready' | 'in_progress' | 'mastered' | 'review_due' | 'locked';
  solved_slugs: string[];
  review_due: boolean;
  next_review_at: string | null;
  interval_days: number;
}

export interface DifficultyBucket {
  solved: number;
  total: number;
}

export interface PythonTrackProgress {
  completed: number;
  total: number;
  completed_slugs: string[];
}

export interface CurriculumSnapshot {
  readiness_score: number;
  problems_solved_count: number;
  total_problems_count?: number;
  solved_problem_slugs: string[];
  difficulty_breakdown?: {
    easy: DifficultyBucket;
    medium: DifficultyBucket;
    hard: DifficultyBucket;
  };
  python_track?: PythonTrackProgress;
  nodes: SkillNodeStatus[];
  edges: { source: string; target: string }[];
  recommendations: {
    topic_slug: string;
    topic_title: string;
    mastery_score: number;
    recommended_problem_slug: string;
    reason: string;
  }[];
}

export interface LearnFlowNode {
  id: string;
  label: string;
  sublabel: string;
  x: number;
  y: number;
}

export interface LearnFlowEdge {
  source: string;
  target: string;
  label?: string;
}

export interface LearnFlowStep {
  title: string;
  active_node: string;
  code_line: string;
  memory_state: Record<string, string>;
  return_preview: string;
  caption: string;
}

export interface LearnTrack {
  slug: string;
  order: number;
  title: string;
  subtitle: string;
  lesson_slugs: string[];
  completed_count: number;
  total_count: number;
}

export interface LearnLesson {
  number: number;
  slug: string;
  track_slug: string;
  track_title: string;
  title: string;
  subtitle: string;
  library_focus: string;
  reading_minutes: number;
  guide_md: string;
  return_pattern_note: string;
  flow_nodes: LearnFlowNode[];
  flow_edges: LearnFlowEdge[];
  flow_steps: LearnFlowStep[];
  drill_prompt: string;
  entry_point: string;
  starter_code: string;
  solution_hint: string;
  sample_cases: SampleCase[];
  next_studio_problem_slug: string;
  next_studio_problem_title: string;
  completed: boolean;
}

export interface LearnOverview {
  tracks: LearnTrack[];
  lessons: LearnLesson[];
  roadmap_edges: { source: string; target: string }[];
  completed_slugs: string[];
  completed_count: number;
  total_count: number;
}

export interface LearnDrillRunReport extends ExecutionReport {
  lesson_slug: string;
  completed: boolean;
  newly_completed: boolean;
  completed_count: number;
  total_lessons: number;
  readiness_score: number;
  python_track: PythonTrackProgress;
}

export interface EvalReport {
  total_cases: number;
  passed_cases: number;
  pass_rate: number;
  route_accuracy: number;
  hit_rate_at_3: number;
  mrr: number;
  ndcg_at_3: number;
  avg_groundedness: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  dialect: string;
  cases: {
    id: string;
    category: string;
    question: string;
    expected_route: string;
    actual_route: string;
    hit_at_3: number;
    reciprocal_rank: number;
    ndcg_at_3: number;
    groundedness: number;
    latency_ms: number;
    passed: boolean;
  }[];
}
