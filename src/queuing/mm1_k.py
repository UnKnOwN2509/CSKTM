"""FCFS M/M/1/K. K includes the packet in service. Rates in packets/s."""
import argparse
import csv
import math
import random
import statistics
from collections import deque
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "results/tv3_queuing/mm1k_comparison.csv"


def validate(rho, mu, K):
    if K < 1 or not all(math.isfinite(x) and x > 0 for x in (rho, mu, rho * mu)):
        raise ValueError("K >= 1 and finite positive rates required")


def theory(rho, mu, K):
    validate(rho, mu, K)
    # Stationary weights scaled by the largest one, also valid at rho = 1.
    shift = K if rho > 1 else 0
    weights = [rho ** (i - shift) for i in range(K + 1)]
    pb = weights[K] / math.fsum(weights)
    # PASTA: an admitted arrival sees i < K packets and waits i/mu seconds.
    admitted = weights[:-1]
    ahead = math.fsum(i * w for i, w in enumerate(admitted)) / math.fsum(admitted)
    return 1000 * ahead / mu, pb


def simulate(rho, mu, K, n, warmup, seed):
    validate(rho, mu, K)
    if n < 1 or warmup < 0:
        raise ValueError("n > 0 and warmup >= 0 required")
    rng = random.Random(seed)
    lam = rho * mu
    departures = deque()
    arrival = wait_sum = 0.0
    dropped = 0
    for i in range(-warmup, n):
        arrival += rng.expovariate(lam)
        while departures and departures[0] <= arrival:
            departures.popleft()
        if len(departures) == K:
            if i >= 0:
                dropped += 1
            continue
        start = departures[-1] if departures else arrival
        departures.append(start + rng.expovariate(mu))
        if i >= 0:
            wait_sum += start - arrival
    if dropped == n:
        raise ValueError("No admitted arrivals in measurement window. Increase --n.")
    return 1000 * wait_sum / (n - dropped), dropped / n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--K", type=int, nargs="+", default=[10, 20, 50])
    parser.add_argument("--rho", type=float, nargs="+", default=[i / 10 for i in range(2, 13)])
    parser.add_argument("--mu", type=float, default=1000.0)
    parser.add_argument("--n", type=int, default=100000)
    parser.add_argument("--warmup", type=int, default=10000)
    parser.add_argument("--reps", type=int, default=5)
    parser.add_argument("--seed", type=int, default=100)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.reps < 2:
        parser.error("At least two replications required")
    rows = []
    seeds = random.Random(args.seed)
    try:
        for K in args.K:
            for rho in args.rho:
                wq, pb = theory(rho, args.mu, K)
                runs = [simulate(rho, args.mu, K, args.n, args.warmup, seeds.getrandbits(64))
                        for _ in range(args.reps)]
                waits, losses = zip(*runs)
                rows.append([K, rho, statistics.fmean(waits), statistics.stdev(waits),
                             wq, statistics.fmean(losses), pb])
    except ValueError as error:
        parser.error(str(error))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["K", "rho", "sim_Wq_ms", "sd_Wq_ms", "theory_Wq_ms", "sim_PB", "theory_PB"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
