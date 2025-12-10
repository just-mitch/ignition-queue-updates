"""Data models for the queue security simulation."""

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Tuple


@dataclass
class Validator:
    """Represents a validator in the network."""
    id: int
    is_honest: bool
    stake: int  # in TST (not wei)
    active_since_epoch: int = 0
    slash_count: int = 0


@dataclass
class SimulationConfig:
    """Configuration parameters for the simulation."""
    # Time units
    slots_per_epoch: int = 32
    epochs_per_round: int = 4

    # Staking parameters
    activation_threshold: int = 200_000
    ejection_threshold: int = 196_000
    slash_amount: int = 2_000

    # Entry queue parameters
    normal_flush_size_min: int = 3  # The parameter we're testing
    normal_flush_size_quotient: int = 2048
    max_queue_flush_size: int = 8

    # Committee selection
    target_committee_size: int = 24

    # Slashing parameters
    slashing_quorum: int = 65
    slash_offset_rounds: int = 2
    slash_exec_delay_rounds: int = 28
    slash_lifetime_rounds: int = 34

    # Initial conditions
    initial_validators: int = 800
    initial_honest_ratio: float = 0.95

    # Queue composition (probability that a joining validator is dishonest)
    queue_dishonest_ratio: float = 1.0  # 1.0 = worst case (all dishonest)

    # Simulation limits
    max_epochs: int = 10_000
    honest_threshold: float = 2 / 3  # Security threshold


@dataclass
class SimulationState:
    """Current state of the simulation."""
    current_epoch: int = 0

    active_validators: Dict[int, Validator] = field(default_factory=dict)
    entry_queue: Deque[Validator] = field(default_factory=deque)

    # Track appearances per round: round -> validator_id -> appearance_count
    pending_votes: Dict[int, Dict[int, int]] = field(default_factory=dict)

    # Track slashes pending execution: execution_round -> List[(validator_id, slash_amount)]
    pending_slash_executions: Dict[int, List[Tuple[int, int]]] = field(default_factory=dict)

    # Counts
    honest_count: int = 0
    dishonest_count: int = 0
    next_validator_id: int = 0

    # Tracking metrics
    dishonest_removed: int = 0
    dishonest_joined: int = 0
    quorum_failures: int = 0

    @property
    def current_round(self) -> int:
        """Calculate current round from epoch."""
        return self.current_epoch // 4

    @property
    def total_validators(self) -> int:
        """Total active validators."""
        return len(self.active_validators)

    @property
    def honest_ratio(self) -> float:
        """Current honest validator ratio."""
        if self.total_validators == 0:
            return 1.0
        return self.honest_count / self.total_validators


@dataclass
class SimulationResult:
    """Results from a simulation run."""
    config: SimulationConfig
    epochs_elapsed: int
    honest_ratio_over_time: List[float] = field(default_factory=list)
    total_validators_over_time: List[int] = field(default_factory=list)
    min_honest_ratio: float = 1.0
    dishonest_removed: int = 0
    dishonest_joined: int = 0
    quorum_failures: int = 0
    termination_reason: str = "max_epochs"  # "stable", "threshold_breached", "max_epochs"
