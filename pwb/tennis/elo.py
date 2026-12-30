"""Tennis Elo (FiveThirtyEight-style K that shrinks with matches played)."""
from __future__ import annotations

import collections


class Ratings:
    def __init__(self, base: float = 1500.0, k_fixed: float | None = None, home: float = 0.0):
        """home: Elo points added to the second-named side (the home team in NBA markets)."""
        self.r = collections.defaultdict(lambda: base)
        self.n = collections.Counter()
        self.k_fixed, self.home = k_fixed, home

    def prob(self, a: str, b: str) -> float:
        return 1 / (1 + 10 ** ((self.r[b] + self.home - self.r[a]) / 400))

    def k(self, p: str) -> float:
        return self.k_fixed if self.k_fixed else 250 / (self.n[p] + 5) ** 0.4

    def update(self, a: str, b: str, a_won: bool) -> None:
        e = self.prob(a, b)
        s = 1.0 if a_won else 0.0
        ka, kb = self.k(a), self.k(b)
        self.r[a] += ka * (s - e)
        self.r[b] -= kb * (s - e)
        self.n[a] += 1
        self.n[b] += 1
