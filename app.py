"""Educational market watcher: read-only observations and descriptive analysis."""
from datetime import datetime, timezone
from pathlib import Path
import json
import math

from market_data import fetch_all
from notifications import send_telegram

STATE_FILE = Path("state.json")
HISTORY_FILE = Path("history.json")
REPORT_FILE = Path("latest_report.json")

# Observation thresholds only; these do not indicate trade entries or exits.
THRESHOLDS = {
    "EUR/USD": 0.25,
    "GBP/USD": 0.25,
    "USD/JPY": 0.25,
    "AUD/USD": 0.25,
    "BTC/USD": 1.00,
}
HISTORY_LIMIT = 96  # At a 15-minute schedule, approximately 24 hours.


def read_json_dict(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        print(f"{path.name} could not be read; starting with an empty record.")
        return {}


def read_state() -> dict:
    return read_json_dict(STATE_FILE)


def read_history() -> dict:
    data = read_json_dict(HISTORY_FILE)
    return data if isinstance(data, dict) else {}


def pct_change(old: float, new: float):
    if old <= 0:
        return None
    return ((new - old) / old) * 100


def classify_trend(points: list[dict]) -> dict:
    """Describe direction across retained observations; never a forecast."""
    usable = points[-8:]
    if len(usable) < 4:
        return {
            "direction": "insufficient_history",
            "period_change_pct": None,
            "observations_used": len(usable),
            "note": "At least four fresh observations are needed for a trend description.",
        }

    start = float(usable[0]["price"])
    end = float(usable[-1]["price"])
    change = pct_change(start, end)
    if change is None:
        direction = "unavailable"
    elif change >= 0.05:
        direction = "upward"
    elif change <= -0.05:
        direction = "downward"
    else:
        direction = "sideways"

    return {
        "direction": direction,
        "period_change_pct": round(change, 4) if change is not None else None,
        "observations_used": len(usable),
        "note": "Describes the retained observation window; it is not a prediction.",
    }


def calculate_volatility(points: list[dict]) -> dict:
    """Calculate population standard deviation of adjacent percentage changes."""
    usable = points[-8:]
    returns = []
    for previous, current in zip(usable, usable[1:]):
        change = pct_change(float(previous["price"]), float(current["price"]))
        if change is not None:
            returns.append(change)

    if len(returns) < 2:
        return {
            "return_observations": len(returns),
            "stddev_of_interval_changes_pct": None,
            "label": "insufficient_history",
        }

    mean = sum(returns) / len(returns)
    variance = sum((value - mean) ** 2 for value in returns) / len(returns)
    stddev = math.sqrt(variance)
    return {
        "return_observations": len(returns),
        "stddev_of_interval_changes_pct": round(stddev, 5),
        "label": "descriptive_only",
    }


def update_history(history: dict, observations: list[dict]) -> dict:
    updated = dict(history)
    for item in observations:
        if (
            "price" not in item
            or item.get("freshness") != "recent"
            or item.get("timestamp_check") != "valid"
            or not item.get("quote_time_utc")
        ):
            continue

        name = item["instrument"]
        points = updated.get(name, [])
        if not isinstance(points, list):
            points = []

        timestamp = item["quote_time_utc"]
        # Avoid duplicate points when the provider repeats the same candle.
        if not any(p.get("quote_time_utc") == timestamp for p in points if isinstance(p, dict)):
            points.append({
                "quote_time_utc": timestamp,
                "price": float(item["price"]),
            })
        updated[name] = points[-HISTORY_LIMIT:]
    return updated


def build_analysis(item: dict, points: list[dict]) -> dict:
    name = item["instrument"]
    if "price" not in item:
        return {
            "instrument": name,
            "status": "unavailable",
            "trend": {"direction": "unavailable", "period_change_pct": None, "observations_used": 0},
            "volatility": {"return_observations": 0, "stddev_of_interval_changes_pct": None, "label": "unavailable"},
            "movement_flag": "not_assessed",
            "data_quality": "no_current_quote",
        }

    trend = classify_trend(points)
    volatility = calculate_volatility(points)
    current_change = item.get("change_since_previous_check_pct")
    threshold = THRESHOLDS.get(name)
    movement_flag = "not_assessed"
    if current_change is not None and threshold is not None:
        movement_flag = "notable_observation" if abs(float(current_change)) >= threshold else "within_observation_threshold"

    fresh = item.get("freshness") == "recent" and item.get("timestamp_check") == "valid"
    return {
        "instrument": name,
        "status": "available",
        "trend": trend,
        "volatility": volatility,
        "movement_flag": movement_flag,
        "observation_threshold_pct": threshold,
        "data_quality": "recent_timestamp" if fresh else "check_timestamp_before_interpreting",
        "history_points_retained": len(points),
    }


def main():
    previous = read_state()
    history = read_history()
    observations = fetch_all()
    now = datetime.now(timezone.utc).isoformat()
    current_state = dict(previous)
    alerts = []

    for item in observations:
        name = item["instrument"]
        if "price" not in item:
            item["change_since_previous_check_pct"] = None
            item["comparison_note"] = "Previous successful price retained; no new quote."
            alerts.append(f"{name}: quote unavailable ({item.get('error', 'unknown error')}).")
            continue

        price = float(item["price"])
        old_price = previous.get(name)
        current_state[name] = price
        if old_price is not None:
            try:
                old_price = float(old_price)
                change_pct = pct_change(old_price, price)
                item["change_since_previous_check_pct"] = round(change_pct, 4) if change_pct is not None else None
                threshold = THRESHOLDS.get(name)
                if change_pct is not None and threshold is not None and abs(change_pct) >= threshold:
                    direction = "rose" if change_pct > 0 else "fell"
                    alerts.append(
                        f"{name}: observed {direction} {abs(change_pct):.3f}% since the previous successful observation. "
                        f"Observation threshold: {threshold:.2f}%. Not a trading signal."
                    )
            except (TypeError, ValueError):
                item["change_since_previous_check_pct"] = None
                item["comparison_note"] = "Previous saved price was invalid; baseline reset."
        else:
            item["change_since_previous_check_pct"] = None
            item["comparison_note"] = "No previous successful observation."

        if item.get("freshness") != "recent" or item.get("timestamp_check") != "valid":
            alerts.append(
                f"{name}: quote timestamp is not confirmed recent "
                f"(age {item.get('age_minutes', 'unknown')} minutes; status {item.get('timestamp_check', 'unknown')})."
            )

    updated_history = update_history(history, observations)
    analysis = [
        build_analysis(item, updated_history.get(item["instrument"], []))
        for item in observations
    ]

    report = {
        "generated_at_utc": now,
        "purpose": "Educational market observation and descriptive analysis only; no trading instructions.",
        "session_windows": (
            "The workflow runs on its schedule throughout the day. "
            "London and New York session filtering is not yet implemented."
        ),
        "data_quality_warning": (
            "Yahoo Finance chart data may be delayed, incomplete, or unavailable. "
            "A recent provider timestamp does not guarantee real-time accuracy."
        ),
        "analysis_method": {
            "trend": "Direction is described from up to the last eight fresh observations; at least four are required.",
            "volatility": "Population standard deviation of adjacent percentage changes across up to eight observations.",
            "movement_flag": "Compares the latest interval change with configured observation thresholds only.",
            "limitations": "Descriptive indicators only. No forecasts, trade entries, stop-losses, take-profits, or order execution.",
        },
        "observations": observations,
        "analysis": analysis,
        "alerts": alerts,
    }

    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    STATE_FILE.write_text(json.dumps(current_state, indent=2), encoding="utf-8")
    HISTORY_FILE.write_text(json.dumps(updated_history, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

    if alerts:
        message = "EDUCATIONAL MARKET WATCH\n\n" + "\n".join(f"• {a}" for a in alerts)
        message += "\n\nInformational observations only. Not a trading signal or financial advice."
        send_telegram(message)


if __name__ == "__main__":
    main()
