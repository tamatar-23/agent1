import { useEffect, useState } from 'react';
import { X } from 'lucide-react';
import {
  buildOAuthAuthorizeHref,
  clearJwtToken,
  fetchAuthProviders,
  getProviderConfig,
  loginAccount,
  registerAccount,
  saveProviderConfig,
} from '../lib/api';
import type { AuthProvidersStatus, ProviderConfig, ProviderId, UserProfile } from '../lib/types';

interface AccountModalProps {
  open: boolean;
  onClose: () => void;
  workspaceId: string;
  user: UserProfile | null;
  onAuthUpdated: (workspaceId: string, user: UserProfile | null) => void;
}

function GitHubMark() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M12 .5C5.65.5.5 5.65.5 12a11.5 11.5 0 0 0 7.86 10.92c.58.1.79-.25.79-.56v-2.02c-3.2.7-3.87-1.38-3.87-1.38-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.68 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.18 1.18a11.1 11.1 0 0 1 5.8 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.12 3.05.74.81 1.18 1.83 1.18 3.09 0 4.41-2.69 5.38-5.25 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
    </svg>
  );
}

function GoogleMark() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M21.8 12.23c0-.72-.06-1.41-.19-2.08H12v3.94h5.5a4.7 4.7 0 0 1-2.04 3.09v2.56h3.3c1.93-1.78 3.04-4.4 3.04-7.51Z"
        fill="#4285F4"
      />
      <path
        d="M12 22.2c2.76 0 5.07-.91 6.76-2.46l-3.3-2.56c-.91.61-2.08.98-3.46.98-2.66 0-4.91-1.8-5.72-4.21H2.87v2.64A10.2 10.2 0 0 0 12 22.2Z"
        fill="#34A853"
      />
      <path
        d="M6.28 13.95a6.12 6.12 0 0 1 0-3.9V7.41H2.87a10.2 10.2 0 0 0 0 9.18l3.41-2.64Z"
        fill="#FBBC05"
      />
      <path
        d="M12 5.84c1.5 0 2.85.52 3.91 1.53l2.93-2.93C17.06 2.79 14.76 1.8 12 1.8A10.2 10.2 0 0 0 2.87 7.41l3.41 2.64C7.09 7.64 9.34 5.84 12 5.84Z"
        fill="#EA4335"
      />
    </svg>
  );
}

export function AccountModal({
  open,
  onClose,
  workspaceId,
  user,
  onAuthUpdated,
}: AccountModalProps) {
  const [cfg, setCfg] = useState<ProviderConfig>(() => getProviderConfig());
  const [savedNotice, setSavedNotice] = useState('');
  const [oauthProviders, setOauthProviders] = useState<AuthProvidersStatus | null>(null);

  const [authMode, setAuthMode] = useState<'login' | 'register'>('register');
  const [email, setEmail] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    fetchAuthProviders()
      .then(setOauthProviders)
      .catch(() => {
        // non-blocking
      });
  }, [open]);

  if (!open) return null;

  const handleSaveProvider = (e: React.FormEvent) => {
    e.preventDefault();
    saveProviderConfig(cfg);
    setSavedNotice('Provider configuration saved locally.');
    setTimeout(() => setSavedNotice(''), 2500);
  };

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError('');
    setSubmitting(true);
    try {
      if (authMode === 'register') {
        const res = await registerAccount(email, displayName || email.split('@')[0], password);
        onAuthUpdated(res.workspace_id, res.user);
      } else {
        const res = await loginAccount(email, password);
        onAuthUpdated(res.workspace_id, res.user);
      }
      setPassword('');
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  const handleOAuthContinue = (provider: 'github' | 'google') => {
    window.location.assign(buildOAuthAuthorizeHref(provider));
  };

  const handleSignOut = () => {
    clearJwtToken();
    onAuthUpdated(workspaceId, null);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'var(--overlay)' }}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Workspace and provider settings"
    >
      <div
        className="w-full max-w-[540px] bg-[var(--bg)] border border-[var(--line-strong)] rounded-[4px] overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="h-[44px] px-5 border-b border-[var(--line)] flex items-center justify-between">
          <h2 className="font-display text-[0.92rem] font-semibold m-0">
            Workspace & Model Gateway
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close settings"
            className="p-1 text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 cursor-pointer"
          >
            <X size={16} />
          </button>
        </header>

        <div className="p-5 space-y-6 max-h-[82vh] overflow-y-auto">
          <section className="space-y-3">
            <div className="flex items-baseline justify-between">
              <h3 className="font-display text-[0.85rem] font-semibold m-0">
                Account & Workspace Sync
              </h3>
              <span className="font-mono text-[0.72rem] text-[var(--muted)]">
                id: {workspaceId ? workspaceId.slice(0, 8) : 'guest'}
              </span>
            </div>

            {user ? (
              <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-3.5 flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-[0.85rem] font-medium">{user.display_name}</span>
                    {user.oauth_provider && (
                      <span className="font-mono text-[0.66rem] uppercase tracking-wider px-1.5 py-0.5 rounded-[3px] border border-[var(--line-strong)] text-[var(--muted)]">
                        {user.oauth_provider}
                      </span>
                    )}
                  </div>
                  <div className="text-[0.76rem] text-[var(--muted)]">{user.email}</div>
                </div>
                <button
                  type="button"
                  onClick={handleSignOut}
                  className="cc-btn-ghost py-1.5 px-3 text-[0.78rem]"
                >
                  Sign out
                </button>
              </div>
            ) : (
              <div className="space-y-3 border border-[var(--line)] p-3.5 rounded-[4px]">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => handleOAuthContinue('github')}
                    disabled={oauthProviders ? !oauthProviders.github.enabled : false}
                    className="cc-btn-ghost py-2 px-3 text-[0.8rem] flex items-center justify-center gap-2 font-medium"
                  >
                    <GitHubMark />
                    <span>Continue with GitHub</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleOAuthContinue('google')}
                    disabled={oauthProviders ? !oauthProviders.google.enabled : false}
                    className="cc-btn-ghost py-2 px-3 text-[0.8rem] flex items-center justify-center gap-2 font-medium"
                  >
                    <GoogleMark />
                    <span>Continue with Google</span>
                  </button>
                </div>

                <div className="flex items-center gap-2.5 text-[0.68rem] font-mono uppercase tracking-wider text-[var(--muted)]">
                  <span className="flex-1 h-[1px] bg-[var(--line)]" />
                  <span>or email + password</span>
                  <span className="flex-1 h-[1px] bg-[var(--line)]" />
                </div>

                <form onSubmit={handleAuthSubmit} className="space-y-2.5">
                  <div className="flex gap-4 text-[0.78rem] mb-1">
                    <button
                      type="button"
                      onClick={() => setAuthMode('register')}
                      className={`bg-transparent border-0 p-0 cursor-pointer ${
                        authMode === 'register'
                          ? 'text-[var(--ink)] font-semibold'
                          : 'text-[var(--muted)]'
                      }`}
                    >
                      Claim guest workspace
                    </button>
                    <button
                      type="button"
                      onClick={() => setAuthMode('login')}
                      className={`bg-transparent border-0 p-0 cursor-pointer ${
                        authMode === 'login'
                          ? 'text-[var(--ink)] font-semibold'
                          : 'text-[var(--muted)]'
                      }`}
                    >
                      Sign in with email
                    </button>
                  </div>

                  {authMode === 'register' && (
                    <input
                      type="text"
                      required
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      placeholder="Display name"
                      aria-label="Display name"
                      className="w-full bg-[var(--surface)] border border-[var(--line)] rounded-[3px] px-3 py-1.5 text-[0.83rem] text-[var(--ink)]"
                    />
                  )}
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Email address"
                    aria-label="Email address"
                    className="w-full bg-[var(--surface)] border border-[var(--line)] rounded-[3px] px-3 py-1.5 text-[0.83rem] text-[var(--ink)]"
                  />
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Password (min 8 characters)"
                    aria-label="Password"
                    className="w-full bg-[var(--surface)] border border-[var(--line)] rounded-[3px] px-3 py-1.5 text-[0.83rem] text-[var(--ink)]"
                  />
                  {authError && (
                    <div className="text-[0.76rem]" style={{ color: 'var(--fail)' }}>
                      {authError}
                    </div>
                  )}
                  <button
                    type="submit"
                    disabled={submitting}
                    className="cc-btn-primary py-1.5 px-3.5 text-[0.8rem]"
                  >
                    {submitting
                      ? 'Saving...'
                      : authMode === 'register'
                        ? 'Create account & attach progress'
                        : 'Sign in'}
                  </button>
                </form>
              </div>
            )}
          </section>

          <section className="space-y-3">
            <h3 className="font-display text-[0.85rem] font-semibold m-0">
              Synthesis Engine
            </h3>
            <form onSubmit={handleSaveProvider} className="space-y-3">
              <div>
                <label className="block text-[0.76rem] text-[var(--muted)] mb-1">
                  Active provider
                </label>
                <select
                  value={cfg.provider}
                  onChange={(e) =>
                    setCfg({ ...cfg, provider: e.target.value as ProviderId })
                  }
                  aria-label="Active LLM provider"
                  className="w-full bg-[var(--surface)] border border-[var(--line-strong)] rounded-[3px] px-3 py-1.5 text-[0.84rem] text-[var(--ink)]"
                >
                  <option value="local">Local Deterministic (RRF + AST, zero API key)</option>
                  <option value="groq">Groq (Llama 3.3 70B)</option>
                  <option value="openai">OpenAI (GPT-4o mini)</option>
                  <option value="gemini">Google Gemini (2.5 Flash)</option>
                  <option value="ollama">Ollama (Local HTTP daemon)</option>
                </select>
              </div>

              {cfg.provider !== 'local' && (
                <>
                  <div>
                    <label className="block text-[0.76rem] text-[var(--muted)] mb-1">
                      Model override (optional)
                    </label>
                    <input
                      type="text"
                      value={cfg.model}
                      onChange={(e) => setCfg({ ...cfg, model: e.target.value })}
                      placeholder="Leave blank for provider default"
                      className="w-full bg-[var(--surface)] border border-[var(--line)] rounded-[3px] px-3 py-1.5 text-[0.83rem] text-[var(--ink)] font-mono"
                    />
                  </div>

                  {cfg.provider === 'ollama' ? (
                    <div>
                      <label className="block text-[0.76rem] text-[var(--muted)] mb-1">
                        Ollama endpoint
                      </label>
                      <input
                        type="url"
                        value={cfg.ollamaUrl}
                        onChange={(e) => setCfg({ ...cfg, ollamaUrl: e.target.value })}
                        className="w-full bg-[var(--surface)] border border-[var(--line)] rounded-[3px] px-3 py-1.5 text-[0.83rem] text-[var(--ink)] font-mono"
                      />
                    </div>
                  ) : (
                    <div>
                      <label className="block text-[0.76rem] text-[var(--muted)] mb-1">
                        API key (stored only in browser localStorage)
                      </label>
                      <input
                        type="password"
                        value={cfg.apiKey}
                        onChange={(e) => setCfg({ ...cfg, apiKey: e.target.value })}
                        placeholder="sk-... / gsk_..."
                        className="w-full bg-[var(--surface)] border border-[var(--line)] rounded-[3px] px-3 py-1.5 text-[0.83rem] text-[var(--ink)] font-mono"
                      />
                    </div>
                  )}
                </>
              )}

              <div className="flex items-center justify-between pt-1">
                <button type="submit" className="cc-btn-primary py-1.5 px-3.5 text-[0.8rem]">
                  Save provider
                </button>
                {savedNotice && (
                  <span className="text-[0.76rem]" style={{ color: 'var(--pass)' }}>
                    {savedNotice}
                  </span>
                )}
              </div>
            </form>
          </section>
        </div>
      </div>
    </div>
  );
}
