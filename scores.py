"""Task 2. Compute the mean and draw one bar per anonymous student."""

import argparse
import csv
import math
from io import StringIO
from statistics import fmean

from matplotlib.figure import Figure

from sources import OUT, SCORE_URL, fetch


def parse_scores(text):
    reader = csv.DictReader(StringIO(text, newline=""), strict=True)
    if (reader.fieldnames or []).count("Scores") != 1:
        raise ValueError("Expected one Scores column")
    values = []
    for row in reader:
        try:
            value = float(row["Scores"])
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid score at line {reader.line_num}") from error
        if None in row or not math.isfinite(value) or not 0 <= value <= 100:
            raise ValueError(
                f"Expected a score from 0 to 100 at line {reader.line_num}"
            )
        values.append(value)
    if not values:
        raise ValueError("No scores to average")
    return values


def plot_scores(values, dest):
    average = fmean(values)
    ids = range(1, len(values) + 1)
    fig = Figure(figsize=(max(8, len(values) * 0.46), 4.45), layout="constrained")
    ax = fig.subplots()
    ink, teal, accent = "#142E46", "#137773", "#BA481C"
    ax.set_title(
        "Test scores by student", loc="left", color=ink, size=16, weight="bold", pad=18
    )
    ax.set_title(
        f"Mean   {average:.2f} / 100", loc="right", color=accent, size=14, pad=18
    )
    ax.set(ylim=(0, 108), xlim=(0.35, len(values) + 0.65), xticks=list(ids))
    ax.set_xlabel("Student number (source order)", color=ink, labelpad=10, fontsize=12)
    ax.set_ylabel("Score out of 100", color=ink, labelpad=10, fontsize=12)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors=ink, labelsize=11)
    ax.grid(axis="y", color="#DDE6ED")
    ax.set_axisbelow(True)
    bars = ax.bar(ids, values, width=0.68, color=teal)
    ax.axhline(average, linestyle=(0, (5, 3)), color=accent, linewidth=1.8)
    ax.bar_label(
        bars,
        fmt="%g",
        padding=4,
        fontsize=10,
        color=ink,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5},
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=180)
    return average


def run(offline=False):
    values = parse_scores(fetch(SCORE_URL, "scores.csv", offline))
    average = plot_scores(values, OUT / "scores.png")
    print(f"Mean of {len(values)} scores: {average:.2f}/100. Chart: output/scores.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    run(parser.parse_args().offline)
