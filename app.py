"""Educational market watcher: read-only observations and optional alerts."""
from datetime import datetime, timezone
from pathlib import Path
import json

from market_data import fetch_all
from notifications import send_telegram

STATE_FILE = Path("state.json")
REPORT_FILE = Path("latest_report.json")
THRESHOLDS = {"EUR/USD": 0.25, "GBP/USD": 0.25, "USD/JPY": 0.25, "AUD/USD": 0.25, "BTC/USD": 1.00}


def read_state():
    if not STATE_FILE.exists():
        return {}
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        print("Previous state could not be read; starting with an empty comparison.")
        return {}


def main():
    previous = read_state()
    observations = fetch_all()
    now = datetime.now(timezone.utc).isoformat()
    # Keep prior successful values unless a fresh usable quote replaces them.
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
                if old_price > 0:
                    change_pct = ((price - old_price) / old_price) * 100
                    item["change_since_previous_check_pct"] = round(change_pct, 4)
                    threshold = THRESHOLDS.get(name)
                    if threshold is not None and abs(change_pct) >= threshold:
                        direction = "rose" if change_pct > 0 else "fell"
                        alerts.append(f"{name}: observed {direction} {abs(change_pct):.3f}% since the previous successful observation. Observation threshold: {threshold:.2f}%. Not a trading signal.")
                else:
                    item["change_since_previous_check_pct"] = None
                    item["comparison_note"] = "Previous saved price was invalid; baseline reset."
            except (TypeError, ValueError):
                item["change_since_previous_check_pct"] = None
                item["comparison_note"] = "Previous saved price was invalid; baseline reset."
        else:
            item["change_since_previous_check_pct"] = None
            item["comparison_note"] = "No previous successful observation."

        if item.get("freshness") != "recent":
            alerts.append(f"{name}: quote is not confirmed recent (quote age {item.get('age_minutes')} minutes).")

    report = {
        "generated_at_utc": now,
        "purpose": "Educational market observation only; no trading instructions.",
        "session_windows": "The workflow runs on its schedule throughout the day; London and New York session context is not yet used to filter runs.",
        "data_quality_warning": "Yahoo Finance chart data may be delayed, incomplete, or unavailable. Freshness checks use provider timestamps and do not guarantee real-time accuracy.",
        "observations": observations,
        "alerts": alerts,
    }
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    STATE_FILE.write_text(json.dumps(current_state, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if alerts:
        message = "EDUCATIONAL MARKET WATCH\n\n" + "\n".join(f"• {a}" for a in alerts)
        message += "\n\nInformational observations only. Not financial advice or trading signals."
        send_telegram(message)


if __name__ == "__main__":
    main()
