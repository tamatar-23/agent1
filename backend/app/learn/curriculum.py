"""Assembles the 4 tracks and 14 lessons of the camelCase Python-to-DSA Academy."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from app.learn.lessons_a import LESSONS_PART_A
from app.learn.lessons_b import LESSONS_PART_B
from app.learn.lessons_c import LESSONS_PART_C
from app.learn.types import LearnLesson, LearnTrackSpec

LEARN_TRACKS: list[LearnTrackSpec] = [
    LearnTrackSpec(
        slug="logic-and-returns",
        order=1,
        title="Logic & Return Shapes",
        subtitle="Variables, guard clauses, how functions return values, tuple unpacking, and iterators.",
    ),
    LearnTrackSpec(
        slug="sequences-and-hashing",
        order=2,
        title="Sequences, Hashing & Sorting",
        subtitle="Lists, 2D grid aliasing, ASCII math, O(1) dicts/sets, and custom lambda sort keys.",
    ),
    LearnTrackSpec(
        slug="dsa-stdlib",
        order=3,
        title="Python DSA Standard Library",
        subtitle="Counter, defaultdict, deque, heapq priority queues, bisect, and @functools.cache.",
    ),
    LearnTrackSpec(
        slug="nodes-and-pointers",
        order=4,
        title="Linked Nodes & Recursive Trees",
        subtitle="ListNode pointer rewiring with dummy heads and bottom-up TreeNode recursion.",
    ),
]

LESSONS: list[LearnLesson] = [
    *LESSONS_PART_A,
    *LESSONS_PART_B,
    *LESSONS_PART_C,
]

LESSONS_BY_SLUG: dict[str, LearnLesson] = {lesson.slug: lesson for lesson in LESSONS}


def get_lesson(slug: str) -> LearnLesson | None:
    return LESSONS_BY_SLUG.get(slug)


def normalize_completed_lessons(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    seen: list[str] = []
    for item in raw:
        if isinstance(item, str) and item in LESSONS_BY_SLUG and item not in seen:
            seen.append(item)
    return seen


def build_learn_overview(completed_slugs: list[str]) -> dict[str, Any]:
    completed_set = set(normalize_completed_lessons(completed_slugs))
    tracks_payload: list[dict[str, Any]] = []
    for track in LEARN_TRACKS:
        track_lessons = [ls for ls in LESSONS if ls.track_slug == track.slug]
        tracks_payload.append(
            {
                **asdict(track),
                "lesson_slugs": [ls.slug for ls in track_lessons],
                "completed_count": sum(1 for ls in track_lessons if ls.slug in completed_set),
                "total_count": len(track_lessons),
            }
        )

    roadmap_edges = [
        {"source": LESSONS[i].slug, "target": LESSONS[i + 1].slug}
        for i in range(len(LESSONS) - 1)
    ]

    return {
        "tracks": tracks_payload,
        "lessons": [
            {
                **ls.to_public_dict(),
                "completed": ls.slug in completed_set,
            }
            for ls in LESSONS
        ],
        "roadmap_edges": roadmap_edges,
        "completed_slugs": [ls.slug for ls in LESSONS if ls.slug in completed_set],
        "completed_count": len(completed_set),
        "total_count": len(LESSONS),
    }
