import { Moon, Sun } from 'lucide-react';
import type { ThemeMode } from '../lib/types';

interface ThemeIconButtonProps {
  theme: ThemeMode;
  onToggle: () => void;
}

export function ThemeIconButton({ theme, onToggle }: ThemeIconButtonProps) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label="Toggle color theme (Ctrl+Alt+T)"
      title="Toggle theme (Ctrl+Alt+T)"
      className="inline-flex items-center justify-center w-7 h-7 rounded-[3px] text-[var(--muted)] hover:text-[var(--ink)] hover:bg-[var(--surface)] bg-transparent border border-transparent hover:border-[var(--line)] cursor-pointer p-0 transition-colors"
    >
      {theme === 'carbon' ? (
        <Sun size={14} strokeWidth={1.7} />
      ) : (
        <Moon size={14} strokeWidth={1.7} />
      )}
    </button>
  );
}
