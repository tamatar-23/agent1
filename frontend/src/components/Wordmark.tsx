import { Link } from 'react-router-dom';

interface WordmarkProps {
  to?: string;
  size?: 'sm' | 'md';
}

export function Wordmark({ to = '/', size = 'md' }: WordmarkProps) {
  const cls =
    size === 'sm'
      ? 'text-[1.02rem] tracking-[-0.03em]'
      : 'text-[1.22rem] tracking-[-0.035em]';

  return (
    <Link
      to={to}
      className={`inline-flex items-baseline no-underline select-none text-[var(--ink)] font-display font-semibold ${cls}`}
    >
      <span>camel</span>
      <span className="font-editorial text-[1.14em] ml-[0.5px] font-normal text-[var(--ink)]">
        Case
      </span>
    </Link>
  );
}
