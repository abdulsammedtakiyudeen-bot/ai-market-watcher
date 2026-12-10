"""Educational market watcher: read-only prices, observations, and optional alerts."""
from datetime import datetime, timezone
from pathlib import Path
import json

from market_data import fetch_all
from notifications import send_telegram

STATE_FILE = Path("state.json")
REPORT_FILE = Path("latest_report.json")

# Observation thresholds, not trading signals:
# FX: 0.25% change between scheduled checks; BTC: 1.00%.
THRESHOLDS = {
    "EUR/USD": 0.25,
    "GBP/USD": 0.25,
    "USD/JPY": 0.25,
    "AUD/USD": 0.25,
    "BTC/USD": 1.00,
}


def read_state():
    if not STATE_FILE.exists():
        return {}
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def main():
    previous = read_state()
    observations = fetch_all()
    now = datetime.now(timezone.utc).isoformat()
    current_state = {}
    alerts = []

    for item in observations:
        name = item["instrument"]
        if "price" not in item:
            alerts.append(f"{name}: quote unavailable ({item.get('error', 'unknown error')}).")
            continue

        price = item["price"]
        current_state[name] = price
        old_price = previous.get(name)
        if old_price:
            change_pct = ((price - float(old_price)) / float(old_price)) * 100
            item["change_since_previous_check_pct"] = round(change_pct, 4)
            threshold = THRESHOLDS[name]
            if abs(change_pct) >= threshold:
                direction = "rose" if change_pct > 0 else "fell"
                alerts.append(
                    f"{name}: observed {direction} {abs(change_pct):.3f}% "
                    f"since the previous scheduled check. Observation threshold: "
                    f"{threshold:.2f}%. This is not a trading signal."
                )
        else:
            item["change_since_previous_check_pct"] = None

        if item.get("freshness") != "recent":
            alerts.append(
                f"{name}: latest quote may be delayed or stale "
                f"(quote age {item.get('age_minutes')} minutes)."
            )

    report = {
        "generated_at_utc": now,
        "purpose": "Educational market observation only; no trading instructions.",
        "session_windows": "London and New York, interpreted in Ghana time (UTC+0); "
                           "session hours shift with daylight-saving changes.",
        "data_quality_warning": "Yahoo Finance chart data may be delayed, incomplete, "
                                "or unavailable. Verify timestamps and provider terms.",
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
