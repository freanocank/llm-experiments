"""Post hoc Monte Carlo check for the paired destination contrast.

Run 'python -B exact_destination.py' beside outcomes.csv. Uses the standard
library only. Prints JSON to stdout. No resampling, model calls or file writes.

For each eligible headword let q count switched G queries with strictly
ordered B2 ranks through rank 4. Let d count B2 runner-up hits minus
third-rank hits on those same queries. The statistic is sum(d) / sum(q).
Each cluster draw selects one eligible headword uniformly, including those
contributing (0, 0). All observations for a selected headword travel together.

The calculation gives the conditional quantiles of the finite empirical
bootstrap distribution, not an exact confidence procedure or a hypothesis
test. It complements the planned 10,000 draws in analyze.py.
"""
import csv
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path


def atoms_for(rows):
    """Map a single draw's (q, d) to the number of headwords yielding it."""
    clusters = {}
    for row in rows:
        if row["reason"] != "eligible" or row["clear"] not in {"True", "False"}:
            raise ValueError("Unexpected eligibility or rank-separation flag")
        pair = clusters.setdefault(row["term"], [0, 0])
        if row["clear"] == "False":
            continue
        for pack in ("G1", "G2", "G3"):
            token = row[pack + "_id"]
            if token != row["first"]:
                pair[0] += 1
                pair[1] += (token == row["second"]) - (token == row["third"])
    return Counter(map(tuple, clusters.values()))


def exact_mass(atoms):
    """Count ordered samples with integer polynomial coefficients.

    P(x,y) = sum a[q,d] x**q y**d counts the ways to draw one headword.
    F = P**n counts n independent draws, with one draw per eligible headword.
    Negative powers of y are allowed. To avoid n long convolutions, differentiate
    with respect to x and use P * F' = n * P' * F. For each total Q > 0,

      Q a[0,0] F[Q,D] =
        sum_{q>0,d} ((n+1) q - Q) a[q,d] F[Q-q,D-d].

    The constant term in x is a[0,0] because q = 0 implies d = 0.
    If every cluster has events, use ordinary repeated convolution instead.
    """
    n = sum(atoms.values())
    empty = atoms[0, 0]
    if not empty:
        states = {(0, 0): 1}
        for _ in range(n):
            updated = Counter()
            for (s, t), count in states.items():
                for (q, d), a in atoms.items():
                    updated[s + q, t + d] += count * a
            states = updated
        return states

    # coefficient[Q] maps D to the count F[Q,D].
    coefficient = [{0: empty**n}]
    for total in range(1, n * max(q for q, d in atoms) + 1):
        acc = Counter()
        for (q, d), a in atoms.items():
            if not 0 < q <= total:
                continue
            scale = ((n + 1) * q - total) * a
            for prior, count in coefficient[total - q].items():
                acc[prior + d] += scale * count
        current = {}
        for diff, value in acc.items():
            if value:
                count, remainder = divmod(value, total * empty)
                if remainder or count < 0 or abs(diff) > total:
                    raise ArithmeticError("Invalid convolution coefficient")
                current[diff] = count
        coefficient.append(current)
    return {(q, d): w for q, terms in enumerate(coefficient) for d, w in terms.items()}


def summarize(rows):
    atoms = atoms_for(rows)
    n = sum(atoms.values())
    joint = exact_mass(atoms)
    if sum(joint.values()) != n**n or joint.get((0, 0), 0) != atoms[0, 0]**n:
        raise ArithmeticError("Incorrect sample count")
    if atoms[0, 0] == n:
        raise ValueError("No eligible switches")
    mass = Counter()
    for (q, d), count in joint.items():
        if q:
            mass[Fraction(d, q)] += count
    defined = sum(mass.values())
    ordered = sorted(mass)

    def quantile(p):
        cumulative = 0
        for x in ordered:
            before = cumulative
            cumulative += mass[x]
            if cumulative * p.denominator >= defined * p.numerator:
                return dict(fraction=str(x), value=float(x), cdf_below=before / defined,
                            cdf_inclusive=cumulative / defined)
        raise ArithmeticError("Quantile not found")

    den = sum(q * k for (q, d), k in atoms.items())
    num = sum(d * k for (q, d), k in atoms.items())
    return dict(
        eligible_headwords=n,
        contributing_headwords=n - atoms[0, 0],
        contributing_switches=den,
        second_minus_third_hits=num,
        observed_difference=num / den,
        probability_undefined=atoms[0, 0]**n / n**n,
        conditional_probability_zero=mass[0] / defined,
        conditional_probability_nonpositive=sum(w for v, w in mass.items() if v <= 0) / defined,
        conditional_q025=quantile(Fraction(1, 40)),
        conditional_q975=quantile(Fraction(39, 40)),
    )


def main():
    with Path(__file__).with_name("outcomes.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {model: summarize([r for r in rows if r["model"] == model])
              for model in sorted({r["model"] for r in rows})}
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
