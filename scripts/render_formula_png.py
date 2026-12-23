#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def render_formula(latex: str, output: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(12, 2.5), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("white")
    ax.axis("off")
    ax.text(0.5, 0.5, f"${latex}$", ha="center", va="center", fontsize=34, color="black")
    fig.savefig(output, dpi=220, bbox_inches="tight", pad_inches=0.18, facecolor="white")
    plt.close(fig)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("latex")
    ap.add_argument("output")
    args = ap.parse_args()
    render_formula(args.latex, Path(args.output))
    print(args.output)

if __name__ == "__main__":
    main()
