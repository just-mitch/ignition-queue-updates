"""CLI entry point for the queue security simulation."""

import argparse
from dataclasses import replace

from models import SimulationConfig
from simulation import run_simulation
from analysis import (
    print_summary,
    print_monte_carlo_summary,
    plot_honest_ratio,
    plot_monte_carlo_results,
    plot_parameter_sweep,
    export_results_csv,
)


def config_label(config: SimulationConfig) -> str:
    """Generate a label for a config."""
    return f"min{config.normal_flush_size_min}_q{config.normal_flush_size_quotient}"


def run_single(config: SimulationConfig, seed: int | None = None, plot: bool = True, export: bool = False):
    """Run a single simulation."""
    print(f"\nRunning single simulation with normalFlushSizeMin={config.normal_flush_size_min}, quotient={config.normal_flush_size_quotient}...")
    result = run_simulation(config, seed=seed)
    print_summary(result)

    if plot:
        plot_honest_ratio(result, save_path=f"honest_ratio_{config_label(config)}.png")

    if export:
        export_results_csv(result, f"results_{config_label(config)}.csv")

    return result


def run_monte_carlo(config: SimulationConfig, num_runs: int = 100, plot: bool = True, label: str | None = None):
    """Run Monte Carlo simulation."""
    print(f"\nRunning Monte Carlo simulation (n={num_runs}) with normalFlushSizeMin={config.normal_flush_size_min}, quotient={config.normal_flush_size_quotient}...")
    results = []

    for i in range(num_runs):
        if (i + 1) % 10 == 0:
            print(f"  Run {i + 1}/{num_runs}...")
        result = run_simulation(config, seed=i)
        results.append(result)

    print_monte_carlo_summary(results, config)

    if plot:
        save_label = label or config_label(config)
        plot_monte_carlo_results(results, config, save_path=f"monte_carlo_{save_label}.png")

    return results


def run_parameter_sweep(base_config: SimulationConfig, param_values: list[int], num_runs: int = 50, plot: bool = True):
    """Run parameter sweep across different normalFlushSizeMin values."""
    print(f"\nRunning parameter sweep for normalFlushSizeMin in {param_values}...")
    all_results = {}

    for param in param_values:
        config = replace(base_config, normal_flush_size_min=param)
        print(f"\n--- normalFlushSizeMin = {param} ---")
        results = []
        for i in range(num_runs):
            result = run_simulation(config, seed=i)
            results.append(result)
        all_results[param] = results
        print_monte_carlo_summary(results, config)

    if plot:
        plot_parameter_sweep(all_results, save_path="parameter_sweep.png")

    return all_results


def run_comparison(base_config: SimulationConfig, num_runs: int = 100):
    """Run comparison between baseline (min=1) and proposed (min=3) configurations."""
    print("\n" + "=" * 60)
    print("COMPARISON: Baseline (min=1) vs Proposed (min=3)")
    print("=" * 60)

    # Baseline
    baseline_config = replace(base_config, normal_flush_size_min=1)
    baseline_results = run_monte_carlo(baseline_config, num_runs=num_runs, plot=True, label="baseline_min1")

    # Proposed
    proposed_config = replace(base_config, normal_flush_size_min=3)
    proposed_results = run_monte_carlo(proposed_config, num_runs=num_runs, plot=True, label="proposed_min3")

    # Summary comparison
    baseline_breaches = sum(1 for r in baseline_results if r.termination_reason == "threshold_breached")
    proposed_breaches = sum(1 for r in proposed_results if r.termination_reason == "threshold_breached")

    print("\n" + "=" * 60)
    print("COMPARISON SUMMARY")
    print("=" * 60)
    print(f"Baseline (min=1): {baseline_breaches}/{num_runs} breaches ({baseline_breaches/num_runs:.1%})")
    print(f"Proposed (min=3): {proposed_breaches}/{num_runs} breaches ({proposed_breaches/num_runs:.1%})")

    baseline_min = min(r.min_honest_ratio for r in baseline_results)
    proposed_min = min(r.min_honest_ratio for r in proposed_results)
    print(f"\nWorst-case minimum honest ratio:")
    print(f"  Baseline: {baseline_min:.4%}")
    print(f"  Proposed: {proposed_min:.4%}")

    if proposed_breaches > baseline_breaches:
        print("\nCONCLUSION: Proposed change INCREASES risk")
    elif proposed_breaches < baseline_breaches:
        print("\nCONCLUSION: Proposed change DECREASES risk")
    else:
        print("\nCONCLUSION: No significant difference in breach rate")


def run_quotient_comparison(base_config: SimulationConfig, num_runs: int = 100):
    """Run comparison between baseline quotient (2048) and reduced quotient (512), both with min=1."""
    print("\n" + "=" * 60)
    print("COMPARISON: Quotient=2048 vs Quotient=512 (both with min=1)")
    print(f"Initial: {base_config.initial_validators} validators, {base_config.initial_honest_ratio:.0%} honest")
    print("=" * 60)

    # Calculate expected entry rates
    baseline_rate = max(1, base_config.initial_validators // 2048)
    proposed_rate = max(1, base_config.initial_validators // 512)
    print(f"\nExpected entry rates at {base_config.initial_validators} validators:")
    print(f"  Quotient=2048: {baseline_rate} per epoch")
    print(f"  Quotient=512:  {proposed_rate} per epoch")

    # Baseline (quotient=2048)
    baseline_config = replace(base_config, normal_flush_size_min=1, normal_flush_size_quotient=2048)
    baseline_results = run_monte_carlo(baseline_config, num_runs=num_runs, plot=True, label="q2048")

    # Proposed (quotient=512)
    proposed_config = replace(base_config, normal_flush_size_min=1, normal_flush_size_quotient=512)
    proposed_results = run_monte_carlo(proposed_config, num_runs=num_runs, plot=True, label="q512")

    # Summary comparison
    baseline_breaches = sum(1 for r in baseline_results if r.termination_reason == "threshold_breached")
    proposed_breaches = sum(1 for r in proposed_results if r.termination_reason == "threshold_breached")

    print("\n" + "=" * 60)
    print("COMPARISON SUMMARY")
    print("=" * 60)
    print(f"Quotient=2048 (min=1): {baseline_breaches}/{num_runs} breaches ({baseline_breaches/num_runs:.1%})")
    print(f"Quotient=512  (min=1): {proposed_breaches}/{num_runs} breaches ({proposed_breaches/num_runs:.1%})")

    baseline_min = min(r.min_honest_ratio for r in baseline_results)
    proposed_min = min(r.min_honest_ratio for r in proposed_results)
    print(f"\nWorst-case minimum honest ratio:")
    print(f"  Quotient=2048: {baseline_min:.4%}")
    print(f"  Quotient=512:  {proposed_min:.4%}")

    import statistics
    baseline_mean = statistics.mean(r.min_honest_ratio for r in baseline_results)
    proposed_mean = statistics.mean(r.min_honest_ratio for r in proposed_results)
    print(f"\nMean minimum honest ratio:")
    print(f"  Quotient=2048: {baseline_mean:.4%}")
    print(f"  Quotient=512:  {proposed_mean:.4%}")

    if proposed_breaches > baseline_breaches:
        print("\nCONCLUSION: Reducing quotient to 512 INCREASES risk")
    elif proposed_breaches < baseline_breaches:
        print("\nCONCLUSION: Reducing quotient to 512 DECREASES risk")
    else:
        if proposed_min < baseline_min:
            print("\nCONCLUSION: Same breach rate, but quotient=512 has lower worst-case ratio")
        elif proposed_min > baseline_min:
            print("\nCONCLUSION: Same breach rate, quotient=512 has better worst-case ratio")
        else:
            print("\nCONCLUSION: No significant difference")


def main():
    parser = argparse.ArgumentParser(description="Queue Security Simulation")
    parser.add_argument("--mode", choices=["single", "monte_carlo", "sweep", "compare", "compare_quotient"], default="compare_quotient",
                        help="Simulation mode (default: compare_quotient)")
    parser.add_argument("--min", type=int, default=1, dest="flush_min",
                        help="normalFlushSizeMin value (default: 1)")
    parser.add_argument("--quotient", type=int, default=2048,
                        help="normalFlushSizeQuotient value (default: 2048)")
    parser.add_argument("--runs", type=int, default=100,
                        help="Number of Monte Carlo runs (default: 100)")
    parser.add_argument("--epochs", type=int, default=10000,
                        help="Maximum epochs per simulation (default: 10000)")
    parser.add_argument("--seed", type=int, default=None,
                        help="Random seed for single run (default: None)")
    parser.add_argument("--no-plot", action="store_true",
                        help="Disable plotting")
    parser.add_argument("--export", action="store_true",
                        help="Export results to CSV")
    parser.add_argument("--validators", type=int, default=1024,
                        help="Initial validator count (default: 1024)")
    parser.add_argument("--honest-ratio", type=float, default=0.90,
                        help="Initial honest ratio (default: 0.90)")
    parser.add_argument("--queue-dishonest", type=float, default=1.0,
                        help="Probability that joining validators are dishonest (default: 1.0 = worst case)")
    parser.add_argument("--max-flush", type=int, default=8,
                        help="Maximum queue flush size per epoch (default: 8)")

    args = parser.parse_args()

    # Build config
    config = SimulationConfig(
        normal_flush_size_min=args.flush_min,
        normal_flush_size_quotient=args.quotient,
        max_queue_flush_size=args.max_flush,
        max_epochs=args.epochs,
        initial_validators=args.validators,
        initial_honest_ratio=args.honest_ratio,
        queue_dishonest_ratio=args.queue_dishonest,
    )

    print("Queue Security Simulation")
    print(f"Initial: {config.initial_validators} validators, {config.initial_honest_ratio:.0%} honest")
    print(f"Queue composition: {config.queue_dishonest_ratio:.0%} dishonest, {1-config.queue_dishonest_ratio:.0%} honest")

    if args.mode == "single":
        run_single(config, seed=args.seed, plot=not args.no_plot, export=args.export)
    elif args.mode == "monte_carlo":
        run_monte_carlo(config, num_runs=args.runs, plot=not args.no_plot)
    elif args.mode == "sweep":
        run_parameter_sweep(config, param_values=[1, 2, 3, 4, 5, 6, 7, 8], num_runs=args.runs, plot=not args.no_plot)
    elif args.mode == "compare":
        run_comparison(config, num_runs=args.runs)
    elif args.mode == "compare_quotient":
        run_quotient_comparison(config, num_runs=args.runs)


if __name__ == "__main__":
    main()
