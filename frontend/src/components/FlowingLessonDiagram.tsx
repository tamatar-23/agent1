import { ChevronLeft, ChevronRight } from 'lucide-react';
import type { LearnLesson } from '../lib/types';

interface FlowingTrackMapProps {
  lessons: LearnLesson[];
  activeSlug: string;
  onSelectLesson: (slug: string) => void;
}

const SNAKE_POSITIONS: { x: number; y: number }[] = [
  // Row 1 (left -> right): Lessons 1..4
  { x: 106, y: 40 },
  { x: 296, y: 40 },
  { x: 486, y: 40 },
  { x: 676, y: 40 },
  // Row 2 (right -> left): Lessons 5..8
  { x: 676, y: 108 },
  { x: 486, y: 108 },
  { x: 296, y: 108 },
  { x: 106, y: 108 },
  // Row 3 (left -> right): Lessons 9..12
  { x: 106, y: 176 },
  { x: 296, y: 176 },
  { x: 486, y: 176 },
  { x: 676, y: 176 },
  // Row 4 (right -> center): Lessons 13..14
  { x: 676, y: 244 },
  { x: 486, y: 244 },
];

function buildSnakePath(
  p1: { x: number; y: number },
  p2: { x: number; y: number },
): string {
  if (p1.y === p2.y) {
    return `M ${p1.x} ${p1.y} L ${p2.x} ${p2.y}`;
  }
  const bendX = p1.x > 390 ? p1.x + 74 : p1.x - 74;
  return `M ${p1.x} ${p1.y} C ${bendX} ${p1.y}, ${bendX} ${p2.y}, ${p2.x} ${p2.y}`;
}

export function FlowingTrackMap({
  lessons,
  activeSlug,
  onSelectLesson,
}: FlowingTrackMapProps) {
  return (
    <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] p-3.5">
      <div className="flex items-center justify-between mb-2">
        <span className="font-mono text-[0.69rem] uppercase tracking-wider text-[var(--muted)]">
          14-Lesson Python-to-DSA Flow Graph (Click any node)
        </span>
        <span className="font-mono text-[0.69rem] text-[var(--muted)]">
          Track 1 -&gt; Track 4
        </span>
      </div>

      <svg
        viewBox="0 0 784 284"
        className="w-full h-auto block select-none"
        role="img"
        aria-label="Flowing 14-lesson Python to DSA learning graph"
      >
        {lessons.slice(0, -1).map((ls, idx) => {
          const p1 = SNAKE_POSITIONS[idx];
          const p2 = SNAKE_POSITIONS[idx + 1];
          if (!p1 || !p2) return null;
          const d = buildSnakePath(p1, p2);
          const nextLs = lessons[idx + 1];
          const activeFlow =
            ls.completed || ls.slug === activeSlug || nextLs?.slug === activeSlug;
          return (
            <g key={`${ls.slug}->${nextLs.slug}`}>
              <path
                d={d}
                fill="none"
                stroke={ls.completed ? 'var(--pass)' : 'var(--line-strong)'}
                strokeWidth="1.35"
              />
              {activeFlow && (
                <path
                  d={d}
                  fill="none"
                  stroke={ls.completed ? 'var(--pass)' : 'var(--accent)'}
                  strokeWidth="1.65"
                  className="cc-flow-edge"
                />
              )}
            </g>
          );
        })}

        {lessons.map((ls, idx) => {
          const pt = SNAKE_POSITIONS[idx] || { x: 106, y: 40 };
          const isSelected = ls.slug === activeSlug;
          const stroke = isSelected
            ? 'var(--ink)'
            : ls.completed
              ? 'var(--pass)'
              : 'var(--line-strong)';
          const shortTitle =
            ls.title.length > 22 ? `${ls.title.slice(0, 20).trimEnd()}...` : ls.title;

          return (
            <g
              key={ls.slug}
              transform={`translate(${pt.x - 80}, ${pt.y - 20})`}
              onClick={() => onSelectLesson(ls.slug)}
              style={{ cursor: 'pointer' }}
            >
              <rect
                width="160"
                height="40"
                rx="4"
                fill={isSelected ? 'var(--surface-2)' : 'var(--bg)'}
                stroke={stroke}
                strokeWidth={isSelected ? '1.6' : '1.05'}
              />
              <text
                x="10"
                y="15"
                fill={ls.completed ? 'var(--pass)' : 'var(--accent)'}
                fontSize="9"
                fontFamily="JetBrains Mono, monospace"
                fontWeight="600"
              >
                {String(ls.number).padStart(2, '0')} {ls.completed ? '· DONE' : ''}
              </text>
              <text
                x="10"
                y="30"
                fill="var(--ink)"
                fontSize="9.8"
                fontFamily="Satoshi, Inter, sans-serif"
                fontWeight="600"
              >
                {shortTitle}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

interface LessonExecutionFlowStepperProps {
  lesson: LearnLesson;
  stepIndex: number;
  onStepChange: (nextIdx: number) => void;
}

const NODE_HALF_W = 72;
const NODE_HALF_H = 23;

interface ScaledNode {
  id: string;
  label: string;
  sublabel: string;
  x: number;
  y: number;
}

interface ComputedEdge {
  key: string;
  d: string;
  isHot: boolean;
  label?: string;
  labelX: number;
  labelY: number;
}

export function LessonExecutionFlowStepper({
  lesson,
  stepIndex,
  onStepChange,
}: LessonExecutionFlowStepperProps) {
  const steps = lesson.flow_steps;
  const safeIdx = Math.min(Math.max(0, stepIndex), Math.max(0, steps.length - 1));
  const step = steps[safeIdx];

  // Expand raw coordinates proportionally onto an 880 x 244 viewBox so inter-node channels are wide
  const rawXs = lesson.flow_nodes.map((n) => n.x);
  const minRawX = Math.min(...rawXs);
  const maxRawX = Math.max(...rawXs);
  const spanX = maxRawX - minRawX;

  const scaledNodes: ScaledNode[] = lesson.flow_nodes.map((n) => ({
    id: n.id,
    label: n.label,
    sublabel: n.sublabel,
    x: spanX > 40 ? 98 + ((n.x - minRawX) / spanX) * 684 : 440,
    y: 26 + (n.y / 190) * 190,
  }));

  const nodeById = Object.fromEntries(scaledNodes.map((n) => [n.id, n]));

  const computedEdges: ComputedEdge[] = [];
  lesson.flow_edges.forEach((edge, idx) => {
    const src = nodeById[edge.source];
    const dst = nodeById[edge.target];
    if (!src || !dst) return;

    const forward = dst.x >= src.x;
    const sameColumn = Math.abs(dst.x - src.x) < 20;

    let x1 = forward ? src.x + NODE_HALF_W : src.x - NODE_HALF_W;
    let y1 = src.y;
    let x2 = forward ? dst.x - NODE_HALF_W : dst.x + NODE_HALF_W;
    let y2 = dst.y;

    if (sameColumn) {
      const downward = dst.y >= src.y;
      x1 = src.x;
      y1 = downward ? src.y + NODE_HALF_H : src.y - NODE_HALF_H;
      x2 = dst.x;
      y2 = downward ? dst.y - NODE_HALF_H : dst.y + NODE_HALF_H;
    }

    // Check if an intermediate node lies between src.x and dst.x near the chord
    const midChordY = (y1 + y2) / 2;
    const hasObstacleBetween =
      forward &&
      scaledNodes.some(
        (other) =>
          other.id !== src.id &&
          other.id !== dst.id &&
          other.x > src.x + 30 &&
          other.x < dst.x - 30 &&
          Math.abs(other.y - midChordY) < 42,
      );

    let curveYOffset = 0;
    if (!forward) {
      curveYOffset = y1 <= 122 ? -48 : 48;
    } else if (hasObstacleBetween) {
      curveYOffset = midChordY <= 125 ? 52 : -52;
    }

    const cx1 = x1 + (x2 - x1) * 0.38;
    const cy1 = y1 + curveYOffset;
    const cx2 = x1 + (x2 - x1) * 0.62;
    const cy2 = y2 + curveYOffset;
    const d = `M ${x1} ${y1} C ${cx1} ${cy1}, ${cx2} ${cy2}, ${x2} ${y2}`;

    // Exact cubic Bezier midpoint at t = 0.5
    let labelX = 0.125 * x1 + 0.375 * cx1 + 0.375 * cx2 + 0.125 * x2;
    let labelY = 0.125 * y1 + 0.375 * cy1 + 0.375 * cy2 + 0.125 * y2;

    // If straight horizontal/gentle curve with no obstacle, lift pill slightly above the stroke
    if (curveYOffset === 0 && Math.abs(y2 - y1) < 12) {
      labelY -= 12;
    } else if (Math.abs(y2 - y1) >= 12 && curveYOffset === 0) {
      // Diagonal S-curve: nudge label toward the outer open quadrant away from both tiles
      labelY += y2 < y1 ? -14 : 14;
    }

    // Final collision guard: ensure pill center never lands inside any node tile box
    for (const nd of scaledNodes) {
      if (
        Math.abs(labelX - nd.x) < NODE_HALF_W + 24 &&
        Math.abs(labelY - nd.y) < NODE_HALF_H + 11
      ) {
        labelY = labelY <= nd.y ? nd.y - NODE_HALF_H - 13 : nd.y + NODE_HALF_H + 13;
      }
    }

    // Keep within vertical SVG bounds
    labelY = Math.max(14, Math.min(230, labelY));
    labelX = Math.max(48, Math.min(832, labelX));

    const isHot = step?.active_node === edge.source || step?.active_node === edge.target;
    computedEdges.push({
      key: `${edge.source}->${edge.target}-${idx}`,
      d,
      isHot,
      label: edge.label,
      labelX,
      labelY,
    });
  });

  return (
    <div className="border border-[var(--line)] bg-[var(--surface)] rounded-[4px] overflow-hidden">
      <div className="px-4 py-2.5 border-b border-[var(--line)] flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="font-mono text-[0.7rem] text-[var(--accent)] font-semibold shrink-0">
            STEP {safeIdx + 1}/{steps.length}
          </span>
          <span className="font-display text-[0.83rem] font-semibold text-[var(--ink)] truncate">
            {step?.title}
          </span>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            disabled={safeIdx === 0}
            onClick={() => onStepChange(safeIdx - 1)}
            aria-label="Previous execution step"
            className="cc-btn-ghost py-1 px-2 text-[0.72rem] disabled:opacity-40"
          >
            <ChevronLeft size={13} />
            <span>Prev</span>
          </button>
          <button
            type="button"
            disabled={safeIdx >= steps.length - 1}
            onClick={() => onStepChange(safeIdx + 1)}
            aria-label="Next execution step"
            className="cc-btn-ghost py-1 px-2 text-[0.72rem] disabled:opacity-40"
          >
            <span>Next</span>
            <ChevronRight size={13} />
          </button>
        </div>
      </div>

      <div className="p-3.5 bg-[var(--bg)] border-b border-[var(--line)]">
        <svg
          viewBox="0 0 880 244"
          className="w-full h-auto block select-none"
          role="img"
          aria-label={`Visual execution flow for ${lesson.title}`}
        >
          <defs>
            <marker
              id="cc-arrow"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 9 5 L 0 9 z" fill="var(--accent)" />
            </marker>
          </defs>

          {/* Layer 1: Edge Curves */}
          {computedEdges.map((ce) => (
            <g key={ce.key}>
              <path
                d={ce.d}
                fill="none"
                stroke={ce.isHot ? 'var(--accent)' : 'var(--line-strong)'}
                strokeWidth={ce.isHot ? '1.55' : '1.15'}
                markerEnd={ce.isHot ? 'url(#cc-arrow)' : undefined}
              />
              {ce.isHot && (
                <path
                  d={ce.d}
                  fill="none"
                  stroke="var(--accent)"
                  strokeWidth="1.75"
                  className="cc-flow-edge"
                />
              )}
            </g>
          ))}

          {/* Layer 2: Clickable Node Tiles */}
          {scaledNodes.map((node) => {
            const active = step?.active_node === node.id;
            const matchingIdx = steps.findIndex((s) => s.active_node === node.id);
            const cleanLabel =
              node.label.length > 21 ? `${node.label.slice(0, 19).trimEnd()}...` : node.label;
            const cleanSub =
              node.sublabel.length > 22
                ? `${node.sublabel.slice(0, 20).trimEnd()}...`
                : node.sublabel;

            return (
              <g
                key={node.id}
                transform={`translate(${node.x - NODE_HALF_W}, ${node.y - NODE_HALF_H})`}
                onClick={() => {
                  if (matchingIdx >= 0) onStepChange(matchingIdx);
                }}
                style={{ cursor: matchingIdx >= 0 ? 'pointer' : 'default' }}
              >
                <rect
                  width={NODE_HALF_W * 2}
                  height={NODE_HALF_H * 2}
                  rx="4"
                  fill={active ? 'var(--surface-2)' : 'var(--surface)'}
                  stroke={active ? 'var(--accent)' : 'var(--line-strong)'}
                  strokeWidth={active ? '1.75' : '1'}
                />
                <text
                  x="10"
                  y="19"
                  fill="var(--ink)"
                  fontSize="10.4"
                  fontFamily="Satoshi, Inter, sans-serif"
                  fontWeight="600"
                >
                  {cleanLabel}
                </text>
                <text
                  x="10"
                  y="34"
                  fill={active ? 'var(--accent)' : 'var(--muted)'}
                  fontSize="9.1"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {cleanSub}
                </text>
              </g>
            );
          })}

          {/* Layer 3 (Topmost): Pill-Backed Edge Labels so tiles NEVER overshadow text */}
          {computedEdges.map((ce) => {
            if (!ce.label) return null;
            const pillW = Math.max(44, ce.label.length * 5.9 + 14);
            const pillH = 16;
            return (
              <g
                key={`${ce.key}-pill`}
                transform={`translate(${ce.labelX}, ${ce.labelY})`}
                style={{ pointerEvents: 'none' }}
              >
                <rect
                  x={-pillW / 2}
                  y={-pillH / 2}
                  width={pillW}
                  height={pillH}
                  rx="3"
                  fill="var(--bg)"
                  stroke={ce.isHot ? 'var(--accent)' : 'var(--line)'}
                  strokeWidth="1"
                />
                <text
                  x="0"
                  y="3.2"
                  textAnchor="middle"
                  fill={ce.isHot ? 'var(--ink)' : 'var(--muted)'}
                  fontSize="9"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {ce.label}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {step && (
        <div className="p-3.5 space-y-2.5 text-[0.8rem]">
          <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[0.75rem] bg-[var(--bg)] border border-[var(--line)] rounded-[3px] px-3 py-2">
            <code className="text-[var(--ink)]">{step.code_line}</code>
            <span className="text-[var(--pass)]">
              return -&gt; {step.return_preview}
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {Object.entries(step.memory_state).map(([k, v]) => (
              <span
                key={k}
                className="font-mono text-[0.71rem] bg-[var(--bg)] border border-[var(--line-strong)] rounded-[3px] px-2 py-0.5"
              >
                <span className="text-[var(--muted)]">{k}: </span>
                <span className="text-[var(--ink)]">{v}</span>
              </span>
            ))}
          </div>

          <p className="text-[0.79rem] text-[var(--muted)] m-0 leading-[1.5]">
            {step.caption}
          </p>
        </div>
      )}
    </div>
  );
}
