"""Data structures for the 4-track, 14-lesson Python-to-DSA curriculum."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from app.sandbox.problem_bank import ProblemSpec, TestCaseSpec


@dataclass(slots=True)
class FlowNode:
    id: str
    label: str
    sublabel: str
    x: int
    y: int


@dataclass(slots=True)
class FlowEdge:
    source: str
    target: str
    label: str = ""


@dataclass(slots=True)
class FlowStep:
    title: str
    active_node: str
    code_line: str
    memory_state: dict[str, str]
    return_preview: str
    caption: str


@dataclass(slots=True)
class LearnTrackSpec:
    slug: str
    order: int
    title: str
    subtitle: str


@dataclass(slots=True)
class LearnLesson:
    number: int
    slug: str
    track_slug: str
    track_title: str
    title: str
    subtitle: str
    library_focus: str
    reading_minutes: int
    guide_md: str
    return_pattern_note: str
    flow_nodes: list[FlowNode]
    flow_edges: list[FlowEdge]
    flow_steps: list[FlowStep]
    drill_prompt: str
    entry_point: str
    starter_code: str
    reference_solution: str
    solution_hint: str
    test_cases: list[TestCaseSpec]
    next_studio_problem_slug: str
    next_studio_problem_title: str
    input_adapters: dict[str, str] = field(default_factory=dict)
    output_adapter: str = "plain"
    comparator: str = "exact"

    def to_public_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        raw["sample_cases"] = [
            {"inputs": tc.inputs, "expected": tc.expected, "explanation": tc.explanation}
            for tc in self.test_cases
            if not tc.hidden
        ]
        raw.pop("reference_solution", None)
        raw.pop("test_cases", None)
        raw.pop("input_adapters", None)
        raw.pop("output_adapter", None)
        raw.pop("comparator", None)
        return raw

    def to_problem_spec(self) -> ProblemSpec:
        return ProblemSpec(
            slug=f"learn-{self.slug}",
            title=self.title,
            topic_slug="arrays-hashing",
            topic_label=self.track_title,
            difficulty="Easy",
            entry_point=self.entry_point,
            input_adapters=self.input_adapters,
            output_adapter=self.output_adapter,
            comparator=self.comparator,
            optimal_time="O(n)",
            optimal_space="O(1)",
            statement_md=self.drill_prompt,
            constraints=[],
            starter_code=self.starter_code,
            hints=[self.solution_hint],
            invariant_note=self.return_pattern_note,
            test_cases=self.test_cases,
        )
