"""The map. This is its front door: one question, and one answer."""

from .streets import shortest


class Maps:
    def way(self, start: str, goal: str) -> float:
        """How many kilometres is it from here to there?"""
        return shortest(start, goal)
