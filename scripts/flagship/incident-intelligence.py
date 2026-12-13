"""Seeded local incident experiment: aggregate volume + synthetic error tickets."""

from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import random
import statistics
import sys

SEED = 1729
START = datetime(2026, 11, 21, tzinfo=timezone.utc)


def generate(seed=SEED):
    rng = random.Random(seed)
    windows = []
    tickets = []
    for h in range(72):
        for feature in ["exports", "login", "low_volume"]:
            volume = (
                max(
                    1,
                    int(90 + 30 * math.sin(h * 2 * math.pi / 24) + rng.randint(-5, 5)),
                )
                if feature != "low_volume"
                else 4
            )
            if 30 <= h <= 33:
                volume *= 8
            if h >= 54:
                volume = int(volume * 1.4)
            rate = 0.01 if feature == "exports" else 0.02
            if feature == "exports" and 40 <= h <= 45:
                rate = 0.3
            errors = (
                min(volume, max(0, round(volume * rate) + rng.choice([0, 0, 0, 1, -1])))
                if feature != "low_volume"
                else rng.choice([0, 0, 1, 2])
            )
            missing = h == 19
            ids = []
            for i in range(0 if missing else errors):
                ident = f"SYN-{feature}-{h:02d}-{i:03d}"
                ids.append(ident)
                tickets.append(
                    {
                        "id": ident,
                        "feature": feature,
                        "time": (START + timedelta(hours=h)).isoformat(),
                        "summary": f"Synthetic {feature} failure report",
                        "synthetic": True,
                    }
                )
            windows.append(
                {
                    "hour": h,
                    "time": (START + timedelta(hours=h)).isoformat(),
                    "feature": feature,
                    "volume": None if missing else volume,
                    "errors": None if missing else errors,
                    "ticket_ids": ids,
                }
            )
    return {
        "seed": seed,
        "hours": 72,
        "windows": windows,
        "tickets": tickets,
        "truth": [
            {"id": "incident-exports", "feature": "exports", "start": 40, "end": 45}
        ],
        "ordinary_spike": [30, 33],
        "release": {
            "id": "fixture-release-1",
            "hour": 39,
            "causality": "temporal proximity only; no causal attribution",
        },
    }


def detect(data, method="rate"):
    alerts = []
    series = []
    for feature in ["exports", "login", "low_volume"]:
        history = []
        streak = 0
        last = -100
        for w in [r for r in data["windows"] if r["feature"] == feature]:
            if w["volume"] is None:
                streak = 0
                series.append(
                    {**w, "baseline": None, "threshold": None, "alert": False}
                )
                continue
            rate = w["errors"] / w["volume"]
            past = history[-12:]
            median = statistics.median(past) if past else 0
            mad = statistics.median([abs(x - median) for x in past]) if past else 0
            threshold = median + max(0.03, 6 * mad)
            elevated = (
                len(past) >= 12
                and w["volume"] >= 30
                and w["errors"] >= 6
                and (rate > threshold if method == "rate" else True)
            )
            streak = streak + 1 if elevated else 0
            triggered = streak >= 2 and w["hour"] - last >= 6
            if triggered:
                last = w["hour"]
                alerts.append(
                    {
                        "id": f"{method}-{feature}-{last}",
                        "feature": feature,
                        "hour": last,
                        "time": w["time"],
                        "severity": "review suggested",
                        "ticket_ids": w["ticket_ids"][:3],
                        "release_correlation": "near fixture-release-1; non-causal"
                        if abs(last - data["release"]["hour"]) <= 6
                        else "none claimed",
                        "status": "suspected",
                    }
                )
            series.append(
                {
                    **w,
                    "rate": rate,
                    "baseline": median,
                    "threshold": threshold,
                    "alert": triggered,
                }
            )
            history.append(rate)
    return {"alerts": alerts, "series": series}


def metrics(data, alerts):
    matched = set()
    tp = 0
    delays = []
    for a in alerts:
        match = next(
            (
                t
                for t in data["truth"]
                if t["id"] not in matched
                and t["feature"] == a["feature"]
                and t["start"] <= a["hour"] <= t["end"] + 3
            ),
            None,
        )
        if match:
            matched.add(match["id"])
            tp += 1
            delays.append(a["hour"] - match["start"])
    fp = len(alerts) - tp
    return {
        "true_positive_events": tp,
        "false_positive_events": fp,
        "truth_events": len(data["truth"]),
        "alert_events": len(alerts),
        "precision": tp / len(alerts) if alerts else None,
        "recall": tp / len(data["truth"]) if data["truth"] else None,
        "false_alerts_per_day": fp / (data["hours"] / 24),
        "detection_delay_hours": delays,
        "match_window": "same feature, start through end+3 hours; one-to-one chronological matching",
    }


def main():
    data = generate()
    runs = {method: detect(data, method) for method in ["fixed", "rate"]}
    artifact = {
        "version": 1,
        "provenance": "seeded synthetic fixture, not real customer incidents",
        "stream": data,
        "methods": {
            m: {**r, "metrics": metrics(data, r["alerts"])} for m, r in runs.items()
        },
        "parameters": {
            "history": 12,
            "minimum_volume": 30,
            "minimum_errors": 6,
            "persistence": 2,
            "cooldown_hours": 6,
            "rate_threshold": "rolling median + max(0.03, 6*MAD)",
            "grouping": "explicit synthetic feature taxonomy; not learned semantic clustering",
        },
        "notice_gate": "local simulated verification and approval only; no publication or runtime integration",
        "provider_calls": 0,
        "operational_writes": 0,
    }
    p = Path(sys.argv[1])
    assert not p.exists()
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(artifact, sort_keys=True, indent=2) + "\n")
    print(json.dumps({m: r["metrics"] for m, r in artifact["methods"].items()}))


if __name__ == "__main__":
    main()
