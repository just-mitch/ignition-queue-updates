# Queue Security Simulation

A Python simulation to analyze validator queue security parameters for proof-of-stake networks. Determines whether parameter changes could compromise the 2/3 honest validator threshold.

## Overview

This simulation models a validator staking system where:

- Validators join through an entry queue at a rate determined by `normalFlushSizeMin` and `normalFlushSizeQuotient`
- Dishonest validators misbehave when selected for committees
- Honest validators vote to slash dishonest validators
- Slashed validators are ejected after their stake drops below threshold

The key security invariant: **maintain > 2/3 honest validators at all times**.

## Key Findings

### 1. Entry Rate Ceiling (~2/epoch for large validator sets)

With 100% adversarial queue, the maximum safe entry rate is approximately **2 validators per epoch**, regardless of validator set size (for N > 1000).

| Validators | Max Safe Entry Rate |
| ---------- | ------------------- |
| 512        | 1/epoch             |
| 1024       | 1/epoch             |
| 2048       | 2/epoch             |
| 4096+      | 2/epoch             |

**Why?** The slashing throughput is bottlenecked by:

- Fixed committee size (24 per epoch, 96 per round)
- 3 slashes needed to kick a validator
- Max kicks/epoch = 96 \* D / 3 / 4 = 8D (where D = dishonest ratio)
- At safety threshold (D < 1/3): max kicks ~= 2.67/epoch

### 2. Queue Composition Matters

For `quotient=512` (entry rate 2/epoch) to be safe:

- **48% dishonest max** in queue (52%+ honest joining)
- At 50% dishonest: ~36% breach rate
- At 100% dishonest: 100% breach rate

### 3. Parameter Change Risks

| Change                                     | Risk Level                  |
| ------------------------------------------ | --------------------------- |
| `normalFlushSizeMin`: 1 -> 3               | **HIGH** - 100% breach rate |
| `quotient`: 2048 -> 512 (100% adversarial) | **HIGH** - 100% breach rate |
| `quotient`: 2048 -> 512 (48% adversarial)  | **SAFE** - 0% breach rate   |

### 4. Two Constraints Govern Safety

1. **Initial delay survival**: Must survive 120 epochs before first slashes execute

   - Constraint: `E < N * (3 * honest_ratio - 2) / 240`

2. **Steady-state throughput**: Slashing must keep pace with entries
   - Constraint: `E < 8 * D_max ~= 2.67/epoch`

The tighter constraint wins. For small N, constraint #1 dominates. For large N, constraint #2 is the ceiling.

## Installation

```bash
# Requires Python 3.11+
uv sync
```

## Usage

### Quick Start

```bash
# Default: Compare quotient=2048 vs quotient=512
uv run python main.py

# Single simulation run
uv run python main.py --mode single --quotient 512 --seed 42

# Monte Carlo (100 runs)
uv run python main.py --mode monte_carlo --quotient 512 --runs 100
```

### CLI Options

```
--mode          Simulation mode: single, monte_carlo, sweep, compare, compare_quotient
--min           normalFlushSizeMin value (default: 1)
--quotient      normalFlushSizeQuotient value (default: 2048)
--validators    Initial validator count (default: 1024)
--honest-ratio  Initial honest ratio (default: 0.90)
--queue-dishonest  Probability joining validators are dishonest (default: 1.0)
--runs          Number of Monte Carlo runs (default: 100)
--epochs        Max epochs per simulation (default: 10000)
--seed          Random seed for reproducibility
--no-plot       Disable chart generation
--export        Export results to CSV
```

### Example Scenarios

```bash
# Test with 52% honest joining validators
uv run python main.py --mode single --quotient 512 --queue-dishonest 0.48

# Parameter sweep (normalFlushSizeMin 1-8)
uv run python main.py --mode sweep --runs 50

# Compare min=1 vs min=3
uv run python main.py --mode compare --validators 800 --honest-ratio 0.95

# Large validator set test
uv run python main.py --mode single --validators 4096 --quotient 2048
```

## System Parameters

| Parameter              | Value       | Description       |
| ---------------------- | ----------- | ----------------- |
| `activationThreshold`  | 200,000 TST | Starting stake    |
| `ejectionThreshold`    | 196,000 TST | Kicked when below |
| `slashAmount`          | 2,000 TST   | Per slash         |
| `slashesToKick`        | 3           | Slashes needed    |
| `committeeSize`        | 24          | Per epoch         |
| `epochsPerRound`       | 4           | 128 slots         |
| `slashOffsetRounds`    | 2           | Voting delay      |
| `slashExecDelayRounds` | 28          | Execution delay   |
| `slashingQuorum`       | 65          | Votes needed      |

## Output Files

| File                               | Description                            |
| ---------------------------------- | -------------------------------------- |
| `honest_ratio_*.png`               | Single run time series                 |
| `monte_carlo_*.png`                | Monte Carlo distribution + sample runs |
| `parameter_sweep.png`              | Min ratio by parameter value           |
| `queue_composition_comparison.png` | Impact of queue composition            |
| `results_*.csv`                    | Raw data export                        |

## Project Structure

```
main.py          # CLI entry point
models.py        # Data classes (Validator, SimulationConfig, etc.)
simulation.py    # Core simulation logic
analysis.py      # Metrics and plotting
```

## Reproducing Key Results

### Finding 1: Entry rate ceiling

```bash
uv run python -c "
from dataclasses import replace
from models import SimulationConfig
from simulation import run_simulation

for n in [512, 1024, 2048, 4096]:
    for rate in [1, 2, 3]:
        quotient = n // rate
        config = SimulationConfig(
            initial_validators=n, initial_honest_ratio=0.90,
            normal_flush_size_quotient=quotient, queue_dishonest_ratio=1.0,
            max_epochs=5000
        )
        breaches = sum(1 for s in range(10)
                      if run_simulation(config, seed=s).termination_reason == 'threshold_breached')
        print(f'N={n}, rate={rate}: {breaches}/10 breaches')
"
```

### Finding 2: Max dishonest probability for quotient=512

```bash
uv run python main.py --mode monte_carlo --quotient 512 --queue-dishonest 0.48 --runs 50
uv run python main.py --mode monte_carlo --quotient 512 --queue-dishonest 0.50 --runs 50
```

### Finding 3: Parameter change comparison

```bash
uv run python main.py --mode compare --validators 800 --honest-ratio 0.95 --runs 100
uv run python main.py --mode compare_quotient --validators 1024 --honest-ratio 0.90 --runs 100
```
