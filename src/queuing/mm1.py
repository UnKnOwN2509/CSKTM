#!/usr/bin/env python3
"""FCFS M/M/1 with a warm-up and independent replications.
CSV reports simulated waiting times and the analytical reference.
"""
import argparse
import csv
import random
import statistics
import sys


def simulate(lam, mu, n, warmup, seed):
    rng = random.Random(seed)
    arrival = departure = 0.0
    waits = []
    for i in range(n + warmup):
        arrival += rng.expovariate(lam)
        service = rng.expovariate(mu)
        start = max(arrival, departure)
        departure = start + service
        if i >= warmup:
            waits.append(start - arrival)
    return statistics.fmean(waits)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--n', type=int, default=200000)
    p.add_argument('--warmup', type=int, default=20000)
    p.add_argument('--reps', type=int, default=10)
    args = p.parse_args()
    if args.n < 1 or args.warmup < 0 or args.reps < 2:
        p.error('n > 0, warmup >= 0 and reps >= 2 required')
    writer = csv.writer(sys.stdout)
    writer.writerow(['rho', 'mean_Wq_ms', 'sd_across_runs_ms', 'theory_Wq_ms'])
    mu = 1000.0
    for rho in (0.2, 0.4, 0.6, 0.8, 0.9, 0.95):
        lam = rho * mu
        values = [1000*simulate(lam, mu, args.n, args.warmup, 100+r)
                  for r in range(args.reps)]
        writer.writerow([rho, statistics.fmean(values),
                         statistics.stdev(values), 1000*rho/(mu-lam)])


if __name__ == '__main__':
    main()
