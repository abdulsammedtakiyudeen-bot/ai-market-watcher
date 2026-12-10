# AI Market Watcher — educational, read-only

This project periodically collects public market observations for:

- EUR/USD
- GBP/USD
- USD/JPY
- AUD/USD
- BTC/USD

It runs as a scheduled GitHub Actions workflow, by default every 15 minutes.

## Important limitations

- This is an educational observation tool, not a trading system.
- It does not generate buy/sell instructions, entries, stop-losses, take-profits, or place orders.
- Yahoo Finance chart data may be delayed, incomplete, or unavailable. It is not an exchange-grade guaranteed real-time feed.
- A scheduled GitHub Actions job is not a continuously running server. GitHub may delay scheduled runs.
- Future-dated provider timestamps are not labelled recent. If a quote fails, the last successful comparison price is retained.
- Do not use the output to make financial decisions.

## Install in a private GitHub repository

1. Extract the ZIP on your device.
2. Upload the extracted files and folders to the root of your private GitHub repository.
3. In GitHub, open **Settings → Actions → General**.
4. Under Workflow permissions, allow read and write permissions.
5. Open **Actions**, select **Educational Market Watch**, and enable workflows if prompted.
6. Choose **Run workflow** to test it manually.

## Optional Telegram notifications

Do not put bot tokens in source files or commit them.

1. Create a Telegram bot using Telegram's official BotFather and keep its token private.
2. Send the bot a message from your Telegram account.
3. Obtain your chat ID using a trusted Telegram bot-management method.
4. In your GitHub repository, open **Settings → Secrets and variables → Actions**.
5. Add repository secrets named `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
6. Run the workflow manually and check your phone.

If the secrets are absent, the script still creates the report but sends no Telegram message.

## Files

- `market_data.py`: fetches quotes and checks timestamps.
- `app.py`: creates the report and compares consecutive observations.
- `notifications.py`: optional Telegram delivery.
- `.github/workflows/monitor.yml`: scheduled GitHub Actions workflow.
- `state.json`: previous successful prices used for comparison.
- `latest_report.json`: latest observation report.

## Data and thresholds

The configured observation thresholds are 0.25% for the four FX pairs and 1.00% for BTC/USD between scheduled checks. They are only alert thresholds for noteworthy movement, not trade recommendations.

## Troubleshooting

- If a symbol has no quote, check the workflow log; the provider may be unavailable.
- If quote age is high, treat the observation as stale.
- If scheduled runs do not start on time, use the manual workflow trigger to test.
- Never share repository secrets, bot tokens, or passwords in chat.
