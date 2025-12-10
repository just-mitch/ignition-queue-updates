"""Core simulation logic for the queue security simulation."""

from typing import List, Optional

import numpy as np

from models import SimulationConfig, SimulationState, SimulationResult, Validator

# Global RNG instance, seeded per simulation run
_rng: np.random.Generator = np.random.default_rng()


def calculate_flush_size(active_count: int, config: SimulationConfig) -> int:
    """Calculate how many validators to flush from the entry queue per epoch.

    Formula: min(maxQueueFlushSize, max(normalFlushSizeMin, floor(active_count / normalFlushSizeQuotient)))
    """
    dynamic_size = active_count // config.normal_flush_size_quotient
    clamped_size = max(config.normal_flush_size_min, dynamic_size)
    return min(config.max_queue_flush_size, clamped_size)


def create_validator(state: SimulationState, is_honest: bool, config: SimulationConfig) -> Validator:
    """Create a new validator."""
    validator = Validator(
        id=state.next_validator_id,
        is_honest=is_honest,
        stake=config.activation_threshold,
        active_since_epoch=state.current_epoch
    )
    state.next_validator_id += 1
    return validator


def add_validator_to_active_set(state: SimulationState, validator: Validator):
    """Add a validator to the active set."""
    state.active_validators[validator.id] = validator
    if validator.is_honest:
        state.honest_count += 1
    else:
        state.dishonest_count += 1
        state.dishonest_joined += 1


def remove_validator(state: SimulationState, validator_id: int):
    """Remove a validator from the active set."""
    if validator_id not in state.active_validators:
        return

    validator = state.active_validators[validator_id]
    if validator.is_honest:
        state.honest_count -= 1
    else:
        state.dishonest_count -= 1
        state.dishonest_removed += 1

    del state.active_validators[validator_id]


def process_entry_queue(state: SimulationState, config: SimulationConfig):
    """Process the entry queue, adding validators to the active set."""
    flush_count = calculate_flush_size(len(state.active_validators), config)

    for _ in range(flush_count):
        if state.entry_queue:
            validator = state.entry_queue.popleft()
            validator.active_since_epoch = state.current_epoch
            add_validator_to_active_set(state, validator)


def refill_entry_queue(state: SimulationState, config: SimulationConfig, queue_size: int = 100):
    """Keep entry queue topped up with validators based on queue_dishonest_ratio."""
    needed = queue_size - len(state.entry_queue)
    if needed <= 0:
        return

    # Batch generate random values for honesty
    honest_flags = _rng.random(needed) >= config.queue_dishonest_ratio

    for is_honest in honest_flags:
        state.entry_queue.append(create_validator(state, is_honest=bool(is_honest), config=config))


def sample_committee(active_validators: dict, size: int) -> List[int]:
    """Sample committee without replacement."""
    validator_ids = np.fromiter(active_validators.keys(), dtype=np.int64, count=len(active_validators))
    if len(validator_ids) <= size:
        return validator_ids.tolist()
    return _rng.choice(validator_ids, size=size, replace=False).tolist()


def record_committee_appearances(state: SimulationState, committee: List[int]):
    """Record dishonest validator appearances in the current round."""
    current_round = state.current_round

    if current_round not in state.pending_votes:
        state.pending_votes[current_round] = {}

    for validator_id in committee:
        if validator_id not in state.active_validators:
            continue
        validator = state.active_validators[validator_id]
        if not validator.is_honest:
            state.pending_votes[current_round][validator_id] = \
                state.pending_votes[current_round].get(validator_id, 0) + 1


def process_round_transition(state: SimulationState, config: SimulationConfig):
    """Process voting on validators from (current_round - slash_offset) rounds ago."""
    current_round = state.current_round
    target_round = current_round - config.slash_offset_rounds

    if target_round < 0:
        return

    # Calculate expected honest proposers in this round (128 slots per round)
    total = len(state.active_validators)
    if total == 0:
        return

    honest = state.honest_count
    # Each slot has one proposer, probability of honest proposer = honest/total
    expected_honest_proposers = int(128 * honest / total)

    # For each dishonest validator that appeared in target_round
    if target_round not in state.pending_votes:
        return

    for validator_id, appearances in state.pending_votes[target_round].items():
        if validator_id not in state.active_validators:
            continue  # Already removed

        # Each appearance can be voted on separately
        for _ in range(appearances):
            if expected_honest_proposers >= config.slashing_quorum:
                # Schedule slash execution
                exec_round = current_round + config.slash_exec_delay_rounds
                if exec_round not in state.pending_slash_executions:
                    state.pending_slash_executions[exec_round] = []
                state.pending_slash_executions[exec_round].append((validator_id, config.slash_amount))
            else:
                state.quorum_failures += 1

    # Clean up processed votes
    del state.pending_votes[target_round]


def execute_pending_slashes(state: SimulationState, config: SimulationConfig):
    """Execute any slashes scheduled for the current round."""
    current_round = state.current_round

    if current_round not in state.pending_slash_executions:
        return

    for validator_id, slash_amount in state.pending_slash_executions[current_round]:
        if validator_id not in state.active_validators:
            continue  # Already removed

        validator = state.active_validators[validator_id]
        validator.stake -= slash_amount
        validator.slash_count += 1

        # Check ejection
        if validator.stake < config.ejection_threshold:
            remove_validator(state, validator_id)

    del state.pending_slash_executions[current_round]


def simulate_epoch(state: SimulationState, config: SimulationConfig):
    """Simulate a single epoch."""
    # 1. Process entry queue
    process_entry_queue(state, config)

    # 2. Refill entry queue (infinite dishonest validators waiting)
    refill_entry_queue(state, config)

    # 3. Select committee for this epoch
    committee = sample_committee(state.active_validators, config.target_committee_size)

    # 4. Record committee appearances for current round
    record_committee_appearances(state, committee)

    # 5. If this is the first epoch of a new round, process round transitions
    if state.current_epoch % config.epochs_per_round == 0:
        process_round_transition(state, config)
        execute_pending_slashes(state, config)

    # 6. Advance epoch
    state.current_epoch += 1


def initialize_state(config: SimulationConfig) -> SimulationState:
    """Initialize simulation state with starting validators."""
    state = SimulationState()

    # Create initial validators
    honest_count = int(config.initial_validators * config.initial_honest_ratio)
    dishonest_count = config.initial_validators - honest_count

    # Add honest validators
    for _ in range(honest_count):
        validator = create_validator(state, is_honest=True, config=config)
        state.active_validators[validator.id] = validator
        state.honest_count += 1

    # Add initial dishonest validators (these don't count towards dishonest_joined)
    for _ in range(dishonest_count):
        validator = create_validator(state, is_honest=False, config=config)
        state.active_validators[validator.id] = validator
        state.dishonest_count += 1

    # Pre-fill entry queue
    refill_entry_queue(state, config)

    return state


def run_simulation(config: SimulationConfig, seed: Optional[int] = None) -> SimulationResult:
    """Run a complete simulation."""
    global _rng
    _rng = np.random.default_rng(seed)

    state = initialize_state(config)
    result = SimulationResult(config=config, epochs_elapsed=0)

    # Record initial state
    result.honest_ratio_over_time.append(state.honest_ratio)
    result.total_validators_over_time.append(state.total_validators)
    result.min_honest_ratio = state.honest_ratio

    # Run simulation
    for epoch in range(config.max_epochs):
        simulate_epoch(state, config)

        # Record metrics
        current_ratio = state.honest_ratio
        result.honest_ratio_over_time.append(current_ratio)
        result.total_validators_over_time.append(state.total_validators)

        if current_ratio < result.min_honest_ratio:
            result.min_honest_ratio = current_ratio

        # Check termination: threshold breached
        if current_ratio < config.honest_threshold:
            result.termination_reason = "threshold_breached"
            result.epochs_elapsed = epoch + 1
            break
    else:
        result.epochs_elapsed = config.max_epochs
        result.termination_reason = "max_epochs"

    # Copy final metrics
    result.dishonest_removed = state.dishonest_removed
    result.dishonest_joined = state.dishonest_joined
    result.quorum_failures = state.quorum_failures

    return result
