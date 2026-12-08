"""
Plot the greenhouse log (CSV from the Wokwi Serial Monitor or from the Java simulator).

Usage:
    pip install matplotlib
    python python/plot.py                       # uses data/log.csv
    python python/plot.py data/java_sim_log.csv # any other log

Saves the graph next to the CSV as <name>.png and opens a window.
"""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt

DRY_LIMIT = 30
WET_LIMIT = 60


def read_log(path):
    rows = {"t": [], "temp": [], "hum": [], "soil": [], "pump": [], "state": []}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                rows["t"].append(int(r["time_s"]))
                rows["temp"].append(float(r["temp_c"]))
                rows["hum"].append(float(r["humidity_pct"]))
                rows["soil"].append(int(r["soil_pct"]))
                rows["pump"].append(int(r["pump"]))
                rows["state"].append(r["state"].strip())
            except (KeyError, ValueError):
                continue  # skip broken / non-CSV lines copied from the monitor
    return rows


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/log.csv")
    d = read_log(path)
    if not d["t"]:
        sys.exit(f"No data in {path}")

    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, sharex=True, figsize=(10, 8))
    fig.suptitle(f"Smart Greenhouse — {path.name}")

    ax1.plot(d["t"], d["soil"], color="tab:brown", label="Soil moisture, %")
    ax1.axhline(DRY_LIMIT, ls="--", color="tab:red", label=f"Dry limit {DRY_LIMIT}%")
    ax1.axhline(WET_LIMIT, ls="--", color="tab:green", label=f"Wet limit {WET_LIMIT}%")
    for t, s in zip(d["t"], d["state"]):
        if s == "FAULT":
            ax1.axvspan(t - 0.5, t + 0.5, color="red", alpha=0.25, lw=0)
        elif s == "REST":
            ax1.axvspan(t - 0.5, t + 0.5, color="orange", alpha=0.15, lw=0)
    ax1.set_ylabel("%")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.set_title("orange = REST (pump timeout), red = SENSOR FAULT", fontsize=9)

    ax2.plot(d["t"], d["temp"], color="tab:orange", label="Temperature, °C")
    ax2b = ax2.twinx()
    ax2b.plot(d["t"], d["hum"], color="tab:blue", label="Air humidity, %")
    ax2.set_ylabel("°C")
    ax2b.set_ylabel("%")
    ax2.legend(loc="upper left", fontsize=8)
    ax2b.legend(loc="upper right", fontsize=8)

    ax3.step(d["t"], d["pump"], where="post", color="tab:blue")
    ax3.set_yticks([0, 1], ["OFF", "ON"])
    ax3.set_ylabel("Pump")
    ax3.set_xlabel("Time, s")

    plt.tight_layout()
    out = path.with_suffix(".png")
    plt.savefig(out, dpi=120)
    print(f"Saved: {out}")
    plt.show()


if __name__ == "__main__":
    main()
