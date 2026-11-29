"""LangGraph StateGraph import with typed async state-machine fallback for Python 3.15+."""

from __future__ import annotations

from collections.abc import AsyncGenerator, Awaitable, Callable
from typing import Any

try:
    from langgraph.graph import END, StateGraph  # type: ignore[import-not-found]
except ImportError:
    END = "__end__"

    class _CompiledGraphDiagram:
        def __init__(
            self,
            entry: str,
            edges: list[tuple[str, str]],
            cond_edges: list[tuple[str, dict[str, str]]],
        ) -> None:
            self._entry = entry
            self._edges = edges
            self._cond_edges = cond_edges

        def draw_mermaid(self) -> str:
            lines = ["flowchart TD", f'    Start(["__start__"]) --> {self._entry}']
            for src, dst in self._edges:
                target = 'Done(["__end__"])' if dst == END else dst
                lines.append(f"    {src} --> {target}")
            for src, mapping in self._cond_edges:
                for label, dst in mapping.items():
                    target = 'Done(["__end__"])' if dst == END else dst
                    lines.append(f'    {src} -->|"{label}"| {target}')
            return "\n".join(lines)

    class _CompiledStateGraph:
        def __init__(
            self,
            nodes: dict[str, Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]],
            entry_point: str,
            edges: dict[str, str],
            conditional_edges: dict[str, tuple[Callable[[dict[str, Any]], str], dict[str, str]]],
        ) -> None:
            self._nodes = nodes
            self._entry = entry_point
            self._edges = edges
            self._cond = conditional_edges

        def get_graph(self) -> _CompiledGraphDiagram:
            edge_pairs = list(self._edges.items())
            cond_pairs = [(src, mapping) for src, (_, mapping) in self._cond.items()]
            return _CompiledGraphDiagram(self._entry, edge_pairs, cond_pairs)

        async def ainvoke(self, initial_state: dict[str, Any]) -> dict[str, Any]:
            state = dict(initial_state)
            async for update in self.astream(initial_state, stream_mode="updates"):
                for _, delta in update.items():
                    state.update(delta)
            return state

        async def astream(
            self,
            initial_state: dict[str, Any],
            stream_mode: str = "updates",
        ) -> AsyncGenerator[dict[str, dict[str, Any]], None]:
            _ = stream_mode
            state = dict(initial_state)
            curr = self._entry
            steps = 0
            while curr != END:
                steps += 1
                if steps > 32:
                    raise RuntimeError("Exceeded maximum StateGraph transition bound (32).")
                node_fn = self._nodes[curr]
                delta = await node_fn(state)
                state.update(delta)
                yield {curr: delta}

                if curr in self._cond:
                    router_fn, mapping = self._cond[curr]
                    branch_key = router_fn(state)
                    curr = mapping[branch_key]
                elif curr in self._edges:
                    curr = self._edges[curr]
                else:
                    curr = END

    class StateGraph:  # type: ignore[no-redef]
        """Deterministic async StateGraph compatible with LangGraph's node/edge API."""

        def __init__(self, state_schema: Any) -> None:
            self._schema = state_schema
            self._nodes: dict[str, Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]] = {}
            self._entry: str = ""
            self._edges: dict[str, str] = {}
            self._cond: dict[str, tuple[Callable[[dict[str, Any]], str], dict[str, str]]] = {}

        def add_node(
            self,
            name: str,
            action: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
        ) -> None:
            self._nodes[name] = action

        def set_entry_point(self, name: str) -> None:
            self._entry = name

        def add_edge(self, start_key: str, end_key: str) -> None:
            self._edges[start_key] = end_key

        def add_conditional_edges(
            self,
            source: str,
            path: Callable[[dict[str, Any]], str],
            path_map: dict[str, str],
        ) -> None:
            self._cond[source] = (path, path_map)

        def compile(self, **_: Any) -> _CompiledStateGraph:
            if not self._entry:
                raise ValueError("Entry point must be set before compiling StateGraph.")
            return _CompiledStateGraph(self._nodes, self._entry, self._edges, self._cond)
