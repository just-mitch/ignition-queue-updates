"""Analysis and visualization for simulation results."""

import statistics
from typing import List, Optional

from models import SimulationConfig, SimulationResult


def print_summary(result: SimulationResult):
    """Print a summary of simulation results to console."""
    print("\n" + "=" * 60)
    print("SIMULATION RESULTS")
    print("=" * 60)
    print(f"normalFlushSizeMin: {result.config.normal_flush_size_min}")
    print(f"normalFlushSizeQuotient: {result.config.normal_flush_size_quotient}")
    print(f"Initial validators: {result.config.initial_validators}")
    print(f"Initial honest ratio: {result.config.initial_honest_ratio:.1%}")
    print(f"Queue dishonest ratio: {result.config.queue_dishonest_ratio:.1%}")
    # Calculate entry rate
    entry_rate = min(
        result.config.max_queue_flush_size,
        max(result.config.normal_flush_size_min, result.config.initial_validators // result.config.normal_flush_size_quotient)
    )
    print(f"Entry rate per epoch: {entry_rate}")
    print("-" * 60)
    print(f"Epochs elapsed: {result.epochs_elapsed}")
    print(f"Rounds elapsed: {result.epochs_elapsed // 4}")
    print(f"Termination reason: {result.termination_reason}")
    print("-" * 60)
    print(f"Final honest ratio: {result.honest_ratio_over_time[-1]:.4%}")
    print(f"Minimum honest ratio: {result.min_honest_ratio:.4%}")
    print(f"Security threshold: {result.config.honest_threshold:.4%}")
    print("-" * 60)
    print(f"Dishonest validators joined: {result.dishonest_joined}")
    print(f"Dishonest validators removed: {result.dishonest_removed}")
    print(f"Net dishonest change: {result.dishonest_joined - result.dishonest_removed:+d}")
    print(f"Quorum failures: {result.quorum_failures}")
    print("=" * 60)

    if result.min_honest_ratio < result.config.honest_threshold:
        print("STATUS: FAILED - Honest ratio dropped below 2/3")
    else:
        print("STATUS: SECURE - Honest ratio maintained above 2/3")


def print_monte_carlo_summary(results: List[SimulationResult], config: SimulationConfig):
    """Print summary statistics from Monte Carlo runs."""
    min_ratios = [r.min_honest_ratio for r in results]
    final_ratios = [r.honest_ratio_over_time[-1] for r in results]
    epochs = [r.epochs_elapsed for r in results]
    breached_count = sum(1 for r in results if r.termination_reason == "threshold_breached")

    # Calculate entry rate
    entry_rate = min(
        config.max_queue_flush_size,
        max(config.normal_flush_size_min, config.initial_validators // config.normal_flush_size_quotient)
    )

    print("\n" + "=" * 60)
    print(f"MONTE CARLO RESULTS (n={len(results)})")
    print(f"normalFlushSizeMin = {config.normal_flush_size_min}, quotient = {config.normal_flush_size_quotient}")
    print(f"Entry rate: {entry_rate} per epoch")
    print("=" * 60)

    print("\nMinimum Honest Ratio Statistics:")
    print(f"  Mean: {statistics.mean(min_ratios):.4%}")
    print(f"  StdDev: {statistics.stdev(min_ratios):.4%}" if len(min_ratios) > 1 else "  StdDev: N/A")
    print(f"  Min: {min(min_ratios):.4%}")
    print(f"  Max: {max(min_ratios):.4%}")

    print("\nFinal Honest Ratio Statistics:")
    print(f"  Mean: {statistics.mean(final_ratios):.4%}")
    print(f"  Min: {min(final_ratios):.4%}")
    print(f"  Max: {max(final_ratios):.4%}")

    print("\nEpochs Elapsed:")
    print(f"  Mean: {statistics.mean(epochs):.0f}")
    print(f"  Min: {min(epochs)}")
    print(f"  Max: {max(epochs)}")

    print(f"\nThreshold Breaches: {breached_count}/{len(results)} ({breached_count/len(results):.1%})")
    print("=" * 60)

    if breached_count > 0:
        print("STATUS: VULNERABLE - Some runs breached security threshold")
    else:
        print("STATUS: SECURE - All runs maintained 2/3 honest ratio")


def plot_honest_ratio(result: SimulationResult, save_path: Optional[str] = None):
    """Plot honest ratio over time with total validator count."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping plot")
        return

    epochs = list(range(len(result.honest_ratio_over_time)))

    fig, ax1 = plt.subplots(figsize=(12, 6))

    # Plot honest ratio on primary y-axis
    ax1.plot(epochs, result.honest_ratio_over_time, 'b-', linewidth=1, label='Honest Ratio')
    ax1.axhline(y=result.config.honest_threshold, color='r', linestyle='--', label='Security Threshold (2/3)')
    ax1.axhline(y=result.min_honest_ratio, color='orange', linestyle=':', label=f'Min Ratio ({result.min_honest_ratio:.2%})')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Honest Validator Ratio', color='b')
    ax1.tick_params(axis='y', labelcolor='b')
    ax1.set_ylim(0.5, 1.0)
    ax1.grid(True, alpha=0.3)

    # Plot total validators on secondary y-axis
    ax2 = ax1.twinx()
    ax2.plot(epochs, result.total_validators_over_time, 'g-', linewidth=1, alpha=0.7, label='Total Validators')
    ax2.set_ylabel('Total Validators', color='g')
    ax2.tick_params(axis='y', labelcolor='g')

    # Combine legends
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='lower left')

    ax1.set_title(f'Honest Ratio Over Time (normalFlushSizeMin={result.config.normal_flush_size_min}, quotient={result.config.normal_flush_size_quotient})')

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Plot saved to {save_path}")
    else:
        plt.show()

    plt.close()


def plot_monte_carlo_results(results: List[SimulationResult], config: SimulationConfig, save_path: Optional[str] = None):
    """Plot Monte Carlo results showing distribution of minimum honest ratios."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping plot")
        return

    min_ratios = [r.min_honest_ratio for r in results]

    fig, axes = plt.subplots(1, 3, figsize=(18, 5))

    # Histogram of minimum ratios
    ax1 = axes[0]
    ax1.hist(min_ratios, bins=30, edgecolor='black', alpha=0.7)
    ax1.axvline(x=config.honest_threshold, color='r', linestyle='--', label='Security Threshold')
    ax1.set_xlabel('Minimum Honest Ratio')
    ax1.set_ylabel('Frequency')
    ax1.set_title(f'Distribution of Minimum Honest Ratios\n(n={len(results)}, normalFlushSizeMin={config.normal_flush_size_min})')
    ax1.legend()

    # Time series of honest ratio (sample of runs)
    ax2 = axes[1]
    for result in results[:20]:  # Plot first 20 runs
        ax2.plot(result.honest_ratio_over_time, alpha=0.3, linewidth=0.5)
    ax2.axhline(y=config.honest_threshold, color='r', linestyle='--', label='Security Threshold')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Honest Ratio')
    ax2.set_title('Honest Ratio Over Time (sample of runs)')
    ax2.set_ylim(0.5, 1.0)
    ax2.legend()

    # Time series of total validators (sample of runs)
    ax3 = axes[2]
    for result in results[:20]:  # Plot first 20 runs
        ax3.plot(result.total_validators_over_time, alpha=0.3, linewidth=0.5)
    ax3.set_xlabel('Epoch')
    ax3.set_ylabel('Total Validators')
    ax3.set_title('Total Validators Over Time (sample of runs)')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Plot saved to {save_path}")
    else:
        plt.show()

    plt.close()


def plot_parameter_sweep(sweep_results: dict, save_path: Optional[str] = None):
    """Plot results from parameter sweep.

    Args:
        sweep_results: Dict mapping normalFlushSizeMin -> list of SimulationResult
    """
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed, skipping plot")
        return

    params = sorted(sweep_results.keys())
    mean_min_ratios = []
    min_min_ratios = []
    breach_rates = []

    for param in params:
        results = sweep_results[param]
        min_ratios = [r.min_honest_ratio for r in results]
        mean_min_ratios.append(statistics.mean(min_ratios))
        min_min_ratios.append(min(min_ratios))
        breach_count = sum(1 for r in results if r.termination_reason == "threshold_breached")
        breach_rates.append(breach_count / len(results))

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Plot 1: Min ratios by parameter
    ax1 = axes[0]
    ax1.plot(params, mean_min_ratios, 'b-o', label='Mean Min Ratio')
    ax1.plot(params, min_min_ratios, 'g-^', label='Worst Case Min Ratio')
    ax1.axhline(y=2/3, color='r', linestyle='--', label='Security Threshold')
    ax1.set_xlabel('normalFlushSizeMin')
    ax1.set_ylabel('Honest Ratio')
    ax1.set_title('Minimum Honest Ratio by Parameter Value')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    ax1.set_xticks(params)

    # Plot 2: Breach rate by parameter
    ax2 = axes[1]
    ax2.bar(params, [r * 100 for r in breach_rates], color='coral', edgecolor='black')
    ax2.set_xlabel('normalFlushSizeMin')
    ax2.set_ylabel('Breach Rate (%)')
    ax2.set_title('Security Threshold Breach Rate by Parameter Value')
    ax2.set_xticks(params)
    ax2.set_ylim(0, 100)
    ax2.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Plot saved to {save_path}")
    else:
        plt.show()

    plt.close()


def export_results_csv(result: SimulationResult, path: str):
    """Export results to CSV file."""
    with open(path, 'w') as f:
        f.write("epoch,honest_ratio,total_validators\n")
        for i, (ratio, total) in enumerate(zip(result.honest_ratio_over_time, result.total_validators_over_time)):
            f.write(f"{i},{ratio},{total}\n")
    print(f"Results exported to {path}")
