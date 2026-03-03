#!/usr/bin/env python3
"""
ToTo Number Generator — Statistically Filtered (Improvised)

Improves set quality by:
  1. Weighting picks by historical draw frequencies computed from real results
  2. Rejecting sets that fall outside patterns seen in real winning combinations

Usage:
  python genToTo3_filtered_improvised.py [num_sets] [--data-file ToTo_historial_result.csv]

Accepts two CSV formats automatically:
  A) Singapore Pools results format (Draw, Date, WN1, WN2, WN3, WN4, WN5, WN6, Additional, ...)
  B) Pre-computed frequency format (number, frequency)
"""

import random
import sys
import csv
import argparse
from collections import Counter

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

# --- Configuration ---
NUMBERS_PER_SET = 6
MIN_NUMBER      = 1
MAX_NUMBER      = 49
TOP_N           = 8
LATEST_SETS     = 5

# --- Statistical Filters ---
# Based on patterns observed in Singapore Pools ToTo winning combinations:
#   - Sums of winning sets cluster between 100 and 176
#   - Balanced odd/even: typically 2–4 odd numbers
#   - Balanced low/high: typically 2–4 "low" numbers (1–24)
#   - Rarely more than 2 consecutive numbers in a row
SUM_MIN         = 100
SUM_MAX         = 176
MIN_ODD         = 2     # min odd numbers per set
MAX_ODD         = 4     # max odd numbers per set
MIN_LOW         = 2     # min numbers in range 1–24
MAX_LOW         = 4     # max numbers in range 1–24
MAX_CONSECUTIVE = 2     # longest allowed run of consecutive numbers


# ---------------------------------------------------------------------------
# Frequency loading
# ---------------------------------------------------------------------------

def _is_results_format(header):
    """Detect Singapore Pools results CSV by its header."""
    if not header:
        return False
    joined = ','.join(header).lower()
    return 'draw' in joined and 'winning' in joined


def load_frequencies(filepath):
    """
    Load historical draw frequencies from CSV.

    Auto-detects format:
      A) Singapore Pools results  → counts how often each number 1-49 appeared
         as a winning number across all draws (additional number excluded).
      B) Pre-computed frequencies → expects columns: number, frequency
    """
    try:
        with open(filepath, newline='') as f:
            reader = csv.reader(f)
            header = next(reader, None)

            if _is_results_format(header):
                # Format A: parse winning numbers from columns 2-7 (0-indexed)
                counts = Counter()
                draws  = 0
                for row in reader:
                    if len(row) < 8:
                        continue
                    try:
                        for col in range(2, 8):          # WN1..WN6
                            n = int(row[col].strip())
                            if MIN_NUMBER <= n <= MAX_NUMBER:
                                counts[n] += 1
                        draws += 1
                    except ValueError:
                        pass
                if counts:
                    print(f"  Parsed {draws:,} draws → counted frequencies for "
                          f"{len(counts)} numbers from '{filepath}'")
                    return dict(counts)

            else:
                # Format B: number,frequency
                frequencies = {}
                if header:
                    try:
                        frequencies[int(header[0])] = int(header[1])
                    except (ValueError, IndexError):
                        pass
                for row in reader:
                    if len(row) >= 2:
                        try:
                            frequencies[int(row[0])] = int(row[1])
                        except ValueError:
                            pass
                if frequencies:
                    print(f"  Loaded pre-computed frequencies for "
                          f"{len(frequencies)} numbers from '{filepath}'")
                    return frequencies

    except FileNotFoundError:
        print(f"  Warning: '{filepath}' not found. Using uniform weights.")
    except Exception as e:
        print(f"  Warning: Could not parse '{filepath}' ({e}). Using uniform weights.")
    return None


def uniform_frequencies():
    """Equal weight for every number — purely random baseline."""
    return {n: 1 for n in range(MIN_NUMBER, MAX_NUMBER + 1)}


# ---------------------------------------------------------------------------
# Statistical filter
# ---------------------------------------------------------------------------

def is_valid(nums):
    """Return True if the sorted 6-number list passes all statistical filters."""
    # 1. Sum range
    if not (SUM_MIN <= sum(nums) <= SUM_MAX):
        return False

    # 2. Odd / even balance
    odd = sum(1 for n in nums if n % 2 != 0)
    if not (MIN_ODD <= odd <= MAX_ODD):
        return False

    # 3. Low / high balance  (low = 1–24, high = 25–49)
    low = sum(1 for n in nums if n <= 24)
    if not (MIN_LOW <= low <= MAX_LOW):
        return False

    # 4. Consecutive run length
    run = max_run = 1
    for i in range(1, len(nums)):
        if nums[i] == nums[i - 1] + 1:
            run += 1
            if run > max_run:
                max_run = run
        else:
            run = 1
    if max_run > MAX_CONSECUTIVE:
        return False

    return True


# ---------------------------------------------------------------------------
# Weighted sampling without replacement (pure Python)
# ---------------------------------------------------------------------------

def _sample_one(numbers, weights):
    """Pick NUMBERS_PER_SET unique items using weights, without replacement."""
    pop = list(numbers)
    wts = list(weights)
    selected = []
    for _ in range(NUMBERS_PER_SET):
        total = sum(wts)
        r = random.uniform(0, total)
        cum = 0.0
        for i, (item, w) in enumerate(zip(pop, wts)):
            cum += w
            if cum >= r:
                selected.append(item)
                pop.pop(i)
                wts.pop(i)
                break
    return sorted(selected)


def generate_sets_pure(num_sets, numbers, weights):
    """Generate valid sets using rejection sampling (pure Python)."""
    valid    = []
    attempts = 0
    while len(valid) < num_sets:
        attempts += 1
        candidate = _sample_one(numbers, weights)
        if is_valid(candidate):
            valid.append(candidate)
    return valid, attempts


# ---------------------------------------------------------------------------
# NumPy-accelerated generation (used automatically if numpy is installed)
# ---------------------------------------------------------------------------

def generate_sets_numpy(num_sets, numbers, weights):
    """Generate valid sets in batches using NumPy for speed."""
    arr   = np.array(numbers)
    probs = np.array(weights, dtype=float)
    probs /= probs.sum()

    valid    = []
    attempts = 0
    batch    = max(num_sets * 3, 50_000)

    while len(valid) < num_sets:
        # Generate a batch of candidate sets
        candidates = np.array([
            np.sort(np.random.choice(arr, size=NUMBERS_PER_SET, replace=False, p=probs))
            for _ in range(batch)
        ])
        attempts += batch

        # Vectorised filter 1: sum range
        sums    = candidates.sum(axis=1)
        sum_ok  = (sums >= SUM_MIN) & (sums <= SUM_MAX)

        # Vectorised filter 2: odd/even balance
        odds    = (candidates % 2 != 0).sum(axis=1)
        odd_ok  = (odds >= MIN_ODD) & (odds <= MAX_ODD)

        # Vectorised filter 3: low/high balance
        lows    = (candidates <= 24).sum(axis=1)
        low_ok  = (lows >= MIN_LOW) & (lows <= MAX_LOW)

        # Vectorised filter 4: no run of 3+ consecutive numbers
        diffs      = np.diff(candidates, axis=1)           # shape (batch, 5)
        triple_run = (diffs[:, :-1] == 1) & (diffs[:, 1:] == 1)  # any 3-in-a-row
        consec_ok  = ~triple_run.any(axis=1)

        mask = sum_ok & odd_ok & low_ok & consec_ok
        valid.extend(candidates[mask].tolist())

    return valid[:num_sets], attempts


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def get_num_sets(args):
    if args.sets:
        return args.sets
    while True:
        try:
            n = int(input("How many sets do you want to generate? "))
            if n > 0:
                return n
            print("Please enter a positive number.")
        except ValueError:
            print("Invalid input. Please enter a valid integer.")


def main():
    parser = argparse.ArgumentParser(
        description="Statistically filtered ToTo number generator"
    )
    parser.add_argument(
        "sets", nargs="?", type=int,
        help="Number of sets to generate"
    )
    parser.add_argument(
        "--data-file", "-d", metavar="CSV",
        help="CSV with historical results or pre-computed frequencies"
    )
    args = parser.parse_args()

    # Resolve frequencies
    freq_data = None
    if args.data_file:
        freq_data = load_frequencies(args.data_file)

    if freq_data is None:
        freq_data = uniform_frequencies()
        source = "uniform (provide --data-file for historical weighting)"
    else:
        source = args.data_file

    numbers  = list(freq_data.keys())
    weights  = list(freq_data.values())
    num_sets = get_num_sets(args)

    print(f"\nGenerating {num_sets:,} statistically filtered sets...")
    print(f"  Weights  : {source}")
    print(f"  Engine   : {'NumPy' if HAS_NUMPY else 'pure Python'}")
    print(f"  Filters  : sum {SUM_MIN}–{SUM_MAX} | "
          f"odd {MIN_ODD}–{MAX_ODD} | "
          f"low(1-24) {MIN_LOW}–{MAX_LOW} | "
          f"max consecutive {MAX_CONSECUTIVE}")

    if HAS_NUMPY:
        valid_sets, attempts = generate_sets_numpy(num_sets, numbers, weights)
    else:
        valid_sets, attempts = generate_sets_pure(num_sets, numbers, weights)

    acceptance = num_sets / attempts * 100
    print(f"\nDone — acceptance rate: {acceptance:.1f}%  "
          f"({num_sets:,} valid out of {attempts:,} attempts)\n")

    # Frequency analysis of generated sets
    all_numbers = [n for s in valid_sets for n in s]
    freq        = Counter(all_numbers)
    top         = freq.most_common(TOP_N)

    print(f"Top {TOP_N} numbers across all generated sets:")
    for number, count in top:
        pct = count / len(all_numbers) * 100
        bar = '█' * int(pct * 2)
        print(f"  {number:2d} : {bar:<12} {count:,} ({pct:.2f}%)")

    print(f"\nLast {LATEST_SETS} generated sets:")
    print(f"  {'Numbers':<30}  sum   odd  low(1-24)")
    print(f"  {'-'*53}")
    for s in valid_sets[-LATEST_SETS:]:
        nums_str = str(s)
        total    = sum(s)
        odd      = sum(1 for n in s if n % 2 != 0)
        low      = sum(1 for n in s if n <= 24)
        print(f"  {nums_str:<30}  {total:<5} {odd:<4} {low}")


if __name__ == "__main__":
    main()
