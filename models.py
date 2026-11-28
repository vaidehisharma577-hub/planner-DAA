"""Data model: parcels, depot/customer graph and vehicle."""
from dataclasses import dataclass


@dataclass
class Parcel:
    pid: str
    weight_kg: float
    priority: int        # 1 = normal, 2 = express, 3 = critical
    deadline_h: float    # hours from start of day by which it must be delivered
    dest: int            # customer node id in the graph

    @property
    def weight_units(self) -> int:
        """Integer weight (units of 100 g) so the DP table can be indexed by weight."""
        return max(1, int(round(self.weight_kg * 10)))

    @property
    def value(self) -> int:
        """Knapsack value = business importance of loading this parcel now.
        Priority dominates; an approaching deadline adds an urgency bonus."""
        return int(round(10 * self.priority + 2 * max(0.0, 24 - self.deadline_h)))

    def sort_key(self):
        # earliest deadline first, then higher priority, then id (deterministic ties)
        return (self.deadline_h, -self.priority, self.pid)
