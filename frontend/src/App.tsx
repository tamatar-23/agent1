import { Suspense, lazy, useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { LandingPage } from './pages/LandingPage';
import { consumeOAuthHashToken, getStoredTheme, setStoredTheme } from './lib/api';
import type { ThemeMode } from './lib/types';

// Capture `#oauth_token=...` synchronously before child route effects initialize session
consumeOAuthHashToken();

const StudioPage = lazy(() =>
  import('./pages/StudioPage').then((m) => ({ default: m.StudioPage })),
);

const LearnPage = lazy(() =>
  import('./pages/LearnPage').then((m) => ({ default: m.LearnPage })),
);

export function App() {
  const [theme, setTheme] = useState<ThemeMode>(() => getStoredTheme());

  useEffect(() => {
    setStoredTheme(theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => (prev === 'carbon' ? 'paper' : 'carbon'));
  }, []);

  // Global Ctrl+Alt+T listener in capture phase so it works even inside Monaco Editor
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.altKey && (e.code === 'KeyT' || e.key.toLowerCase() === 't')) {
        e.preventDefault();
        e.stopPropagation();
        toggleTheme();
      }
    };
    window.addEventListener('keydown', onKeyDown, true);
    return () => window.removeEventListener('keydown', onKeyDown, true);
  }, [toggleTheme]);

  return (
    <BrowserRouter>
      <Suspense
        fallback={
          <div className="h-screen w-screen flex items-center justify-center bg-[var(--bg)] text-[var(--muted)] font-mono text-[0.78rem]">
            Loading studio...
          </div>
        }
      >
        <Routes>
          <Route
            path="/"
            element={<LandingPage theme={theme} onToggleTheme={toggleTheme} />}
          />
          <Route
            path="/learn"
            element={<LearnPage theme={theme} onToggleTheme={toggleTheme} />}
          />
          <Route
            path="/studio"
            element={<StudioPage theme={theme} onToggleTheme={toggleTheme} />}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
