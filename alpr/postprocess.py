from __future__ import annotations

import re
from typing import Iterable, Optional, Tuple


PLATE_PATTERN = re.compile(r"(W\d{5}[A-Z]|\d-\d{5}[A-Z])")


def normalize_plate(raw: str) -> Optional[str]:
    raw = raw.replace(" ", "").upper()
    match = PLATE_PATTERN.search(raw)
    if not match:
        return None
    return match.group(1)


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def best_match(candidate: str, choices: Iterable[str]) -> Tuple[str, int]:
    best = candidate
    best_dist = 999
    for choice in choices:
        dist = levenshtein(candidate, choice)
        if dist < best_dist:
            best_dist = dist
            best = choice
    return best, best_dist
