import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface CitedMarkdownProps {
  content: string;
  onCitationClick?: (index: number) => void;
}

function linkifyCitationsOutsideCode(md: string): string {
  // Split on fenced code blocks and inline backtick spans so array literals like `[[0] * cols]` or `dp[1]` are never altered
  const segments = md.split(/(```[\s\S]*?```|`[^`]*`)/g);
  return segments
    .map((seg, idx) => {
      if (idx % 2 === 1) return seg;
      return seg.replace(
        /(?<![a-zA-Z0-9_\[])\[([1-9]\d*)\](?![(\]])/g,
        '[[$1]](#cite-$1)',
      );
    })
    .join('');
}

export function CitedMarkdown({ content, onCitationClick }: CitedMarkdownProps) {
  const prepared = linkifyCitationsOutsideCode(content);

  return (
    <div className="cc-prose">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ href, children }) => {
            if (href && href.startsWith('#cite-')) {
              const idx = Number.parseInt(href.replace('#cite-', ''), 10);
              return (
                <button
                  type="button"
                  onClick={() => onCitationClick?.(idx)}
                  title={`Inspect reference chunk ${idx}`}
                  className="inline align-super font-mono text-[0.68rem] text-[var(--accent)] hover:underline bg-transparent border-0 p-0 ml-0.5 cursor-pointer"
                >
                  {children}
                </button>
              );
            }
            return (
              <a
                href={href}
                target="_blank"
                rel="noreferrer"
                className="underline text-[var(--ink)]"
              >
                {children}
              </a>
            );
          },
        }}
      >
        {prepared}
      </ReactMarkdown>
    </div>
  );
}
