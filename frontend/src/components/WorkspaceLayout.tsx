import {
  type ReactNode,
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react';
import { ArrowDownUp, GripVertical } from 'lucide-react';

export interface WorkspaceLayoutDefaults {
  colOrder: [string, string, string];
  widthsById: Record<string, number>;
  verticalSplitPct: number;
}

export interface WorkspaceLayoutState {
  colOrder: [string, string, string];
  widthsById: Record<string, number>;
  verticalSplitPct: number;
  verticalSwapped: boolean;
}

const MIN_COL_PCT = 16;
const MIN_ROW_PCT = 20;
const MAX_ROW_PCT = 80;

export function useWorkspaceLayout(
  storageKey: string,
  defaults: WorkspaceLayoutDefaults,
) {
  const [state, setState] = useState<WorkspaceLayoutState>(() => {
    try {
      const raw = localStorage.getItem(storageKey);
      if (raw) {
        const parsed = JSON.parse(raw) as Partial<WorkspaceLayoutState>;
        if (
          Array.isArray(parsed.colOrder) &&
          parsed.colOrder.length === 3 &&
          parsed.colOrder.every((id) => defaults.colOrder.includes(id)) &&
          new Set(parsed.colOrder).size === 3 &&
          parsed.widthsById &&
          typeof parsed.verticalSplitPct === 'number'
        ) {
          return {
            colOrder: parsed.colOrder as [string, string, string],
            widthsById: { ...defaults.widthsById, ...parsed.widthsById },
            verticalSplitPct: Math.min(
              MAX_ROW_PCT,
              Math.max(MIN_ROW_PCT, parsed.verticalSplitPct),
            ),
            verticalSwapped: Boolean(parsed.verticalSwapped),
          };
        }
      }
    } catch {
      // ignore corrupted storage
    }
    return {
      colOrder: [...defaults.colOrder] as [string, string, string],
      widthsById: { ...defaults.widthsById },
      verticalSplitPct: defaults.verticalSplitPct,
      verticalSwapped: false,
    };
  });

  useEffect(() => {
    try {
      localStorage.setItem(storageKey, JSON.stringify(state));
    } catch {
      // ignore quota errors
    }
  }, [storageKey, state]);

  const swapColumns = useCallback((sourceId: string, targetId: string) => {
    if (sourceId === targetId) return;
    setState((prev) => {
      const nextOrder = [...prev.colOrder] as [string, string, string];
      const i = nextOrder.indexOf(sourceId);
      const j = nextOrder.indexOf(targetId);
      if (i === -1 || j === -1) return prev;
      [nextOrder[i], nextOrder[j]] = [nextOrder[j], nextOrder[i]];
      return { ...prev, colOrder: nextOrder };
    });
  }, []);

  const resizeAdjacentColumns = useCallback(
    (leftIndex: 0 | 1, deltaPct: number) => {
      setState((prev) => {
        const leftId = prev.colOrder[leftIndex];
        const rightId = prev.colOrder[leftIndex + 1];
        const otherId = prev.colOrder[leftIndex === 0 ? 2 : 0];
        const otherW = prev.widthsById[otherId] ?? 25;
        const available = 100 - otherW;

        const curLeft = prev.widthsById[leftId] ?? 33;
        const nextLeft = Math.min(
          available - MIN_COL_PCT,
          Math.max(MIN_COL_PCT, curLeft + deltaPct),
        );
        const nextRight = Math.max(MIN_COL_PCT, available - nextLeft);

        return {
          ...prev,
          widthsById: {
            ...prev.widthsById,
            [leftId]: Number(nextLeft.toFixed(2)),
            [rightId]: Number(nextRight.toFixed(2)),
          },
        };
      });
    },
    [],
  );

  const setVerticalSplitPct = useCallback((pct: number) => {
    setState((prev) => ({
      ...prev,
      verticalSplitPct: Number(
        Math.min(MAX_ROW_PCT, Math.max(MIN_ROW_PCT, pct)).toFixed(2),
      ),
    }));
  }, []);

  const toggleVerticalSwap = useCallback(() => {
    setState((prev) => ({ ...prev, verticalSwapped: !prev.verticalSwapped }));
  }, []);

  const resetLayout = useCallback(() => {
    localStorage.removeItem(storageKey);
    setState({
      colOrder: [...defaults.colOrder] as [string, string, string],
      widthsById: { ...defaults.widthsById },
      verticalSplitPct: defaults.verticalSplitPct,
      verticalSwapped: false,
    });
  }, [storageKey, defaults]);

  const isCustomized =
    state.verticalSwapped ||
    Math.abs(state.verticalSplitPct - defaults.verticalSplitPct) > 0.5 ||
    state.colOrder.some((id, idx) => id !== defaults.colOrder[idx]) ||
    defaults.colOrder.some(
      (id) =>
        Math.abs((state.widthsById[id] ?? 0) - (defaults.widthsById[id] ?? 0)) > 0.5,
    );

  return {
    layout: state,
    isCustomized,
    swapColumns,
    resizeAdjacentColumns,
    setVerticalSplitPct,
    toggleVerticalSwap,
    resetLayout,
  };
}

interface PaneHeaderProps {
  paneId: string;
  title: ReactNode;
  dragKind: 'column' | 'vertical';
  onStartColumnDrag?: (paneId: string) => void;
  onEndDrag?: () => void;
  onFlipVertical?: () => void;
  rightSlot?: ReactNode;
}

export function WorkspacePaneHeader({
  paneId,
  title,
  dragKind,
  onStartColumnDrag,
  onEndDrag,
  onFlipVertical,
  rightSlot,
}: PaneHeaderProps) {
  return (
    <div
      data-testid={`pane-header-${paneId}`}
      draggable
      onDragStart={(e) => {
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', `${dragKind}:${paneId}`);
        if (dragKind === 'column' && onStartColumnDrag) {
          onStartColumnDrag(paneId);
        }
      }}
      onDragEnd={() => onEndDrag?.()}
      className="h-[30px] shrink-0 px-2.5 border-b border-[var(--line)] bg-[var(--surface)] flex items-center justify-between gap-2 select-none"
    >
      <div className="flex items-center gap-1.5 min-w-0">
        <span
          data-testid={`pane-grip-${paneId}`}
          title={
            dragKind === 'column'
              ? 'Drag header to swap column position'
              : 'Drag header to swap top and bottom panes'
          }
          className="inline-flex items-center justify-center text-[var(--faint)] hover:text-[var(--ink)] cursor-grab active:cursor-grabbing shrink-0"
        >
          <GripVertical size={13} />
        </span>
        <div className="text-[0.75rem] font-display font-medium text-[var(--ink)] truncate">
          {title}
        </div>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        {rightSlot}
        {onFlipVertical && (
          <button
            type="button"
            onClick={onFlipVertical}
            title="Swap top and bottom split panes"
            aria-label="Swap top and bottom split panes"
            className="inline-flex items-center justify-center p-0.5 text-[var(--muted)] hover:text-[var(--ink)] bg-transparent border-0 cursor-pointer"
          >
            <ArrowDownUp size={12} />
          </button>
        )}
      </div>
    </div>
  );
}

interface WorkspaceThreeColumnProps {
  layout: WorkspaceLayoutState;
  columns: Record<string, ReactNode>;
  onResizeAdjacent: (leftIndex: 0 | 1, deltaPct: number) => void;
  onSwapColumns: (sourceId: string, targetId: string) => void;
  onResetColumnPair: () => void;
}

export function WorkspaceThreeColumn({
  layout,
  columns,
  onResizeAdjacent,
  onSwapColumns,
  onResetColumnPair,
}: WorkspaceThreeColumnProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [draggingSplit, setDraggingSplit] = useState<0 | 1 | null>(null);
  const [dragSourceCol, setDragSourceCol] = useState<string | null>(null);
  const [dropTargetCol, setDropTargetCol] = useState<string | null>(null);
  const lastXRef = useRef<number>(0);
  const [isDesktop, setIsDesktop] = useState<boolean>(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true,
  );

  useEffect(() => {
    const mq = window.matchMedia('(min-width: 1024px)');
    const onChange = (ev: MediaQueryListEvent) => setIsDesktop(ev.matches);
    setIsDesktop(mq.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  if (!isDesktop) {
    return (
      <main className="flex-1 min-h-0 overflow-y-auto flex flex-col divide-y divide-[var(--line)]">
        {layout.colOrder.map((colId) => (
          <div key={colId} className="min-h-[360px] flex flex-col">
            {columns[colId]}
          </div>
        ))}
      </main>
    );
  }

  return (
    <main
      ref={containerRef}
      className={`flex-1 min-h-0 flex flex-row overflow-hidden ${
        draggingSplit !== null ? 'select-none' : ''
      }`}
    >
      {layout.colOrder.map((colId, idx) => {
        const widthPct = layout.widthsById[colId] ?? 33.33;
        const isDropTarget =
          dropTargetCol === colId && dragSourceCol !== null && dragSourceCol !== colId;

        return (
          <div key={colId} className="contents">
            <div
              data-testid={`workspace-col-${colId}`}
              data-col-slot={idx}
              style={{
                width: `${widthPct}%`,
                outline: isDropTarget ? '1.5px dashed var(--accent)' : 'none',
                outlineOffset: '-2px',
              }}
              onDragOver={(e) => {
                const types = e.dataTransfer.types;
                if (types.includes('text/plain')) {
                  e.preventDefault();
                  e.dataTransfer.dropEffect = 'move';
                  if (dropTargetCol !== colId) setDropTargetCol(colId);
                }
              }}
              onDragLeave={(e) => {
                if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
                  if (dropTargetCol === colId) setDropTargetCol(null);
                }
              }}
              onDrop={(e) => {
                const payload = e.dataTransfer.getData('text/plain');
                setDropTargetCol(null);
                setDragSourceCol(null);
                if (payload.startsWith('column:')) {
                  e.preventDefault();
                  const srcId = payload.slice('column:'.length);
                  onSwapColumns(srcId, colId);
                }
              }}
              onDragStartCapture={(e) => {
                const target = e.target as HTMLElement;
                if (target.closest('[data-testid^="pane-header-"]')) {
                  setDragSourceCol(colId);
                }
              }}
              onDragEndCapture={() => {
                setDragSourceCol(null);
                setDropTargetCol(null);
              }}
              className="h-full min-h-0 min-w-0 flex flex-col overflow-hidden"
            >
              {columns[colId]}
            </div>

            {idx < 2 && (
              <div
                role="separator"
                aria-orientation="vertical"
                aria-label={`Resize column divider ${idx + 1}`}
                data-testid={`col-splitter-${idx}`}
                title="Drag to resize columns (double-click to reset)"
                onDoubleClick={onResetColumnPair}
                onPointerDown={(e) => {
                  e.preventDefault();
                  e.currentTarget.setPointerCapture(e.pointerId);
                  lastXRef.current = e.clientX;
                  setDraggingSplit(idx as 0 | 1);
                }}
                onPointerMove={(e) => {
                  if (draggingSplit !== idx || !containerRef.current) return;
                  const totalW = containerRef.current.getBoundingClientRect().width;
                  if (totalW <= 0) return;
                  const dx = e.clientX - lastXRef.current;
                  if (Math.abs(dx) < 1) return;
                  lastXRef.current = e.clientX;
                  onResizeAdjacent(idx as 0 | 1, (dx / totalW) * 100);
                }}
                onPointerUp={(e) => {
                  if (e.currentTarget.hasPointerCapture(e.pointerId)) {
                    e.currentTarget.releasePointerCapture(e.pointerId);
                  }
                  setDraggingSplit(null);
                }}
                className="group relative w-[7px] -mx-[3px] z-20 shrink-0 cursor-col-resize flex items-center justify-center"
              >
                <div
                  className={`h-full transition-colors ${
                    draggingSplit === idx
                      ? 'w-[2px] bg-[var(--accent)]'
                      : 'w-[1px] bg-[var(--line)] group-hover:w-[2px] group-hover:bg-[var(--accent)]'
                  }`}
                />
              </div>
            )}
          </div>
        );
      })}
    </main>
  );
}

interface VerticalSplitWorkbenchProps {
  columnId: string;
  columnHeader?: ReactNode;
  topPane: ReactNode;
  bottomPane: ReactNode;
  splitPct: number;
  swapped: boolean;
  defaultSplitPct: number;
  onChangeSplitPct: (nextPct: number) => void;
  onToggleSwap: () => void;
}

export function VerticalSplitWorkbench({
  columnHeader,
  topPane,
  bottomPane,
  splitPct,
  swapped,
  defaultSplitPct,
  onChangeSplitPct,
  onToggleSwap,
}: VerticalSplitWorkbenchProps) {
  const stackRef = useRef<HTMLDivElement | null>(null);
  const [draggingRow, setDraggingRow] = useState(false);
  const [dropHighlight, setDropHighlight] = useState<'first' | 'second' | null>(null);

  const firstContent = swapped ? bottomPane : topPane;
  const secondContent = swapped ? topPane : bottomPane;

  return (
    <div className="h-full min-h-0 flex flex-col overflow-hidden bg-[var(--bg)]">
      {columnHeader}

      <div
        ref={stackRef}
        className={`flex-1 min-h-0 flex flex-col overflow-hidden ${
          draggingRow ? 'select-none' : ''
        }`}
      >
        <div
          data-testid="workbench-first-pane"
          style={{
            height: `${splitPct}%`,
            outline: dropHighlight === 'first' ? '1.5px dashed var(--accent)' : 'none',
            outlineOffset: '-2px',
          }}
          onDragOver={(e) => {
            if (e.dataTransfer.types.includes('text/plain')) {
              e.preventDefault();
              setDropHighlight('first');
            }
          }}
          onDragLeave={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
              setDropHighlight(null);
            }
          }}
          onDrop={(e) => {
            const payload = e.dataTransfer.getData('text/plain');
            setDropHighlight(null);
            if (payload.startsWith('vertical:')) {
              e.preventDefault();
              e.stopPropagation();
              onToggleSwap();
            }
          }}
          className="min-h-0 flex flex-col overflow-hidden"
        >
          {firstContent}
        </div>

        <div
          role="separator"
          aria-orientation="horizontal"
          aria-label="Resize vertical split"
          data-testid="row-splitter"
          title="Drag to resize height (double-click to reset)"
          onDoubleClick={() => onChangeSplitPct(defaultSplitPct)}
          onPointerDown={(e) => {
            e.preventDefault();
            e.currentTarget.setPointerCapture(e.pointerId);
            setDraggingRow(true);
          }}
          onPointerMove={(e) => {
            if (!draggingRow || !stackRef.current) return;
            const rect = stackRef.current.getBoundingClientRect();
            if (rect.height <= 0) return;
            const nextPct = ((e.clientY - rect.top) / rect.height) * 100;
            onChangeSplitPct(nextPct);
          }}
          onPointerUp={(e) => {
            if (e.currentTarget.hasPointerCapture(e.pointerId)) {
              e.currentTarget.releasePointerCapture(e.pointerId);
            }
            setDraggingRow(false);
          }}
          className="group relative h-[7px] -my-[3px] z-20 shrink-0 cursor-row-resize flex items-center justify-center"
        >
          <div
            className={`w-full transition-colors ${
              draggingRow
                ? 'h-[2px] bg-[var(--accent)]'
                : 'h-[1px] bg-[var(--line)] group-hover:h-[2px] group-hover:bg-[var(--accent)]'
            }`}
          />
        </div>

        <div
          data-testid="workbench-second-pane"
          style={{
            height: `${100 - splitPct}%`,
            outline: dropHighlight === 'second' ? '1.5px dashed var(--accent)' : 'none',
            outlineOffset: '-2px',
          }}
          onDragOver={(e) => {
            if (e.dataTransfer.types.includes('text/plain')) {
              e.preventDefault();
              setDropHighlight('second');
            }
          }}
          onDragLeave={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
              setDropHighlight(null);
            }
          }}
          onDrop={(e) => {
            const payload = e.dataTransfer.getData('text/plain');
            setDropHighlight(null);
            if (payload.startsWith('vertical:')) {
              e.preventDefault();
              e.stopPropagation();
              onToggleSwap();
            }
          }}
          className="min-h-0 flex flex-col overflow-hidden"
        >
          {secondContent}
        </div>
      </div>
    </div>
  );
}
