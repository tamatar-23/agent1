import { useState } from 'react';
import { X } from 'lucide-react';
import {
  clearJwtToken,
  getProviderConfig,
  loginAccount,
  registerAccount,
  saveProviderConfig,
} from '../lib/api';
import type { ProviderConfig, ProviderId, UserProfile } from '../lib/types';

interface AccountModalProps {
  open: boolean;
  onClose: () => void;
  workspaceId: string;
  user: UserProfile | null;
  onAuthUpdated: (workspaceId: string, user: UserProfile | null) => void;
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

  const [authMode, setAuthMode] = useState<'login' | 'register'>('register');
  const [email, setEmail] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState('');
  const [submitting, setSubmitting] = useState(false);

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
                Workspace Sync (Optional JWT)
              </h3>
              <span className="font-mono text-[0.72rem] text-[var(--muted)]">
                id: {workspaceId.slice(0, 8)}
              </span>
            </div>

            {user ? (
              <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-3.5 flex items-center justify-between">
                <div>
                  <div className="text-[0.85rem] font-medium">{user.display_name}</div>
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
              <form onSubmit={handleAuthSubmit} className="space-y-2.5 border border-[var(--line)] p-3.5 rounded-[4px]">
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
                    Sign in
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
