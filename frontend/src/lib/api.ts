import type {
  ASTAnalysis,
  AuthProvidersStatus,
  CurriculumSnapshot,
  EvalReport,
  ExecutionReport,
  LearnDrillRunReport,
  LearnOverview,
  NodeSpan,
  ProblemSpec,
  ProviderConfig,
  RetrievalDiagnostics,
  UserProfile,
} from './types';

const GUEST_TOKEN_KEY = 'camelcase_guest_token';
const JWT_TOKEN_KEY = 'camelcase_jwt_token';
const PROVIDER_KEY = 'camelcase_provider_cfg';
const THEME_KEY = 'camelcase_theme';

export function getStoredTheme(): 'carbon' | 'paper' {
  const raw = localStorage.getItem(THEME_KEY);
  return raw === 'paper' ? 'paper' : 'carbon';
}

export function setStoredTheme(theme: 'carbon' | 'paper'): void {
  localStorage.setItem(THEME_KEY, theme);
  document.documentElement.setAttribute('data-theme', theme);
}

export function getProviderConfig(): ProviderConfig {
  try {
    const raw = localStorage.getItem(PROVIDER_KEY);
    if (raw) {
      return JSON.parse(raw) as ProviderConfig;
    }
  } catch {
    // ignore invalid local storage
  }
  return {
    provider: 'local',
    model: '',
    apiKey: '',
    ollamaUrl: 'http://127.0.0.1:11434',
  };
}

export function saveProviderConfig(cfg: ProviderConfig): void {
  localStorage.setItem(PROVIDER_KEY, JSON.stringify(cfg));
}

export function clearJwtToken(): void {
  localStorage.removeItem(JWT_TOKEN_KEY);
}

export function saveJwtToken(token: string): void {
  localStorage.setItem(JWT_TOKEN_KEY, token);
}

export function consumeOAuthHashToken(): boolean {
  if (typeof window === 'undefined') return false;
  const hash = window.location.hash;
  if (!hash || !hash.includes('oauth_token=')) return false;
  const params = new URLSearchParams(hash.replace(/^#/, ''));
  const token = params.get('oauth_token');
  const cleanUrl = `${window.location.pathname}${window.location.search}`;
  window.history.replaceState(null, '', cleanUrl);
  if (token && token.split('.').length === 3) {
    saveJwtToken(token);
    return true;
  }
  return false;
}

export function buildOAuthAuthorizeHref(
  provider: 'github' | 'google',
  returnPath?: string,
): string {
  const guest = localStorage.getItem(GUEST_TOKEN_KEY) ?? '';
  const targetPath =
    returnPath ?? `${window.location.origin}${window.location.pathname}${window.location.search}`;
  const qs = new URLSearchParams();
  if (guest) qs.set('guest_token', guest);
  qs.set('return_to', targetPath);
  return `/api/auth/oauth/${provider}/authorize?${qs.toString()}`;
}

function buildHeaders(includeLlmHeaders = false): Record<string, string> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  const guest = localStorage.getItem(GUEST_TOKEN_KEY);
  if (guest) {
    headers['X-Workspace-Token'] = guest;
  }
  const jwt = localStorage.getItem(JWT_TOKEN_KEY);
  if (jwt) {
    headers['Authorization'] = `Bearer ${jwt}`;
  }
  if (includeLlmHeaders) {
    const cfg = getProviderConfig();
    if (cfg.provider) {
      headers['X-LLM-Provider'] = cfg.provider;
    }
    if (cfg.model.trim()) {
      headers['X-LLM-Model'] = cfg.model.trim();
    }
    if (cfg.apiKey.trim()) {
      headers['X-LLM-Api-Key'] = cfg.apiKey.trim();
    }
    if (cfg.ollamaUrl.trim()) {
      headers['X-Ollama-Url'] = cfg.ollamaUrl.trim();
    }
  }
  return headers;
}

export async function initWorkspaceSession(): Promise<{
  workspace_id: string;
  active_problem_slug: string;
  user: UserProfile | null;
}> {
  let resp = await fetch('/api/auth/session', {
    method: 'POST',
    headers: buildHeaders(),
  });
  if (resp.status === 401 && localStorage.getItem(JWT_TOKEN_KEY)) {
    clearJwtToken();
    resp = await fetch('/api/auth/session', {
      method: 'POST',
      headers: buildHeaders(),
    });
  }
  if (!resp.ok) {
    throw new Error('Failed to initialize workspace session');
  }
  const data = await resp.json();
  if (data.guest_token) {
    localStorage.setItem(GUEST_TOKEN_KEY, data.guest_token);
  }
  return data;
}

export async function registerAccount(
  email: string,
  displayName: string,
  password: string,
): Promise<{ workspace_id: string; user: UserProfile }> {
  const resp = await fetch('/api/auth/register', {
    method: 'POST',
    headers: buildHeaders(),
    body: JSON.stringify({ email, display_name: displayName, password }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.detail || 'Registration failed');
  }
  localStorage.setItem(JWT_TOKEN_KEY, data.access_token);
  return data;
}

export async function loginAccount(
  email: string,
  password: string,
): Promise<{ workspace_id: string; user: UserProfile }> {
  const resp = await fetch('/api/auth/login', {
    method: 'POST',
    headers: buildHeaders(),
    body: JSON.stringify({ email, password }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.detail || 'Sign in failed');
  }
  localStorage.setItem(JWT_TOKEN_KEY, data.access_token);
  return data;
}

export async function fetchHealth(): Promise<{
  database_dialect: string;
  pgvector_enabled: boolean;
  indexed_chunks: number;
  problem_count: number;
  default_provider: string;
  default_model: string;
}> {
  const resp = await fetch('/api/health');
  return resp.json();
}

export async function fetchProblems(): Promise<ProblemSpec[]> {
  const resp = await fetch('/api/problems');
  const data = await resp.json();
  return data.problems as ProblemSpec[];
}

export async function inspectAst(problemSlug: string, code: string): Promise<ASTAnalysis> {
  const resp = await fetch('/api/sandbox/ast', {
    method: 'POST',
    headers: buildHeaders(),
    body: JSON.stringify({ problem_slug: problemSlug, code }),
  });
  return resp.json();
}

export async function runCode(
  problemSlug: string,
  code: string,
  mode: 'run' | 'submit',
): Promise<ExecutionReport> {
  const resp = await fetch(`/api/sandbox/${mode}`, {
    method: 'POST',
    headers: buildHeaders(),
    body: JSON.stringify({ problem_slug: problemSlug, code }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.detail || 'Sandbox execution failed');
  }
  return data as ExecutionReport;
}

export async function fetchSubmissions(problemSlug: string): Promise<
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
> {
  const resp = await fetch(`/api/sandbox/submissions/${problemSlug}`, {
    headers: buildHeaders(),
  });
  if (!resp.ok) return [];
  const data = await resp.json();
  return data.submissions || [];
}

export async function fetchMastery(): Promise<CurriculumSnapshot> {
  const resp = await fetch('/api/mastery', { headers: buildHeaders() });
  return resp.json();
}

export async function fetchAuthProviders(): Promise<AuthProvidersStatus> {
  const resp = await fetch('/api/auth/providers');
  return resp.json();
}

export async function fetchLearnOverview(): Promise<LearnOverview> {
  const resp = await fetch('/api/learn', { headers: buildHeaders() });
  if (!resp.ok) {
    throw new Error('Failed to load Python curriculum');
  }
  return resp.json();
}

export async function runLearnDrill(
  lessonSlug: string,
  code: string,
): Promise<LearnDrillRunReport> {
  const resp = await fetch('/api/learn/run', {
    method: 'POST',
    headers: buildHeaders(),
    body: JSON.stringify({ lesson_slug: lessonSlug, code }),
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.detail || 'Failed to execute Python drill');
  }
  return data as LearnDrillRunReport;
}

export async function searchHybridRag(
  query: string,
  topK = 5,
  denseWeight = 0.5,
): Promise<RetrievalDiagnostics> {
  const resp = await fetch('/api/rag/search', {
    method: 'POST',
    headers: buildHeaders(),
    body: JSON.stringify({ query, top_k: topK, dense_weight: denseWeight }),
  });
  return resp.json();
}

export async function runEvaluationSuite(): Promise<EvalReport> {
  const resp = await fetch('/api/eval/run', {
    method: 'POST',
    headers: buildHeaders(),
  });
  return resp.json();
}

export async function streamChatTurn(
  params: {
    question: string;
    sessionId: string | null;
    problemSlug: string | null;
    code: string | null;
    lastExecution: ExecutionReport | null;
  },
  callbacks: {
    onSession?: (sessionId: string) => void;
    onNodeComplete?: (span: NodeSpan) => void;
    onToken?: (delta: string) => void;
    onComplete?: (payload: Record<string, unknown>) => void;
  },
): Promise<void> {
  const resp = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: buildHeaders(true),
    body: JSON.stringify({
      question: params.question,
      session_id: params.sessionId,
      problem_slug: params.problemSlug,
      code: params.code,
      last_execution: params.lastExecution,
    }),
  });

  if (!resp.ok || !resp.body) {
    throw new Error('Failed to connect to streaming endpoint');
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split('\n\n');
    buffer = frames.pop() ?? '';

    for (const frame of frames) {
      const lines = frame.split('\n');
      let eventType = 'message';
      let dataStr = '';
      for (const line of lines) {
        if (line.startsWith('event:')) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith('data:')) {
          dataStr += line.slice(5).trim();
        }
      }
      if (!dataStr) continue;
      const parsed = JSON.parse(dataStr);
      if (eventType === 'session' && callbacks.onSession) {
        callbacks.onSession(parsed.session_id);
      } else if (eventType === 'node_complete' && callbacks.onNodeComplete) {
        callbacks.onNodeComplete(parsed as NodeSpan);
      } else if (eventType === 'token' && callbacks.onToken) {
        callbacks.onToken(parsed.delta as string);
      } else if (eventType === 'complete' && callbacks.onComplete) {
        callbacks.onComplete(parsed);
      }
    }
  }
}
