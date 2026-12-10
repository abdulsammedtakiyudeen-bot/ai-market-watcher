# AI Market Watcher — Version 2 (educational, read-only)

This project periodically collects public market observations for:

- EUR/USD
- GBP/USD
- USD/JPY
- AUD/USD
- BTC/USD

It runs as a scheduled GitHub Actions workflow, by default every 15 minutes.

## Version 2 additions

The report now includes a descriptive analysis section:

- **Trend description:** upward, downward, sideways, or insufficient history, based on up to the last eight fresh observations.
- **Volatility description:** standard deviation of interval percentage changes, based on up to the last eight observations.
- **Movement flag:** checks whether the latest interval change crossed a configured observation threshold.
- **Data-quality status:** identifies whether the current provider timestamp is recent and valid.
- **History:** stores up to 96 fresh observations per instrument (approximately 24 hours at a 15-minute schedule).

The first few runs will build the history. Trend descriptions need at least four fresh observations. Repeated provider timestamps are not added twice.

## Important limitations

- This is an educational observation tool, not a trading system.
- It does not generate buy/sell instructions, entries, stop-losses, take-profits, forecasts, or place orders.
- Yahoo Finance chart data may be delayed, incomplete, or unavailable. It is not an exchange-grade guaranteed real-time feed.
- A scheduled GitHub Actions job is not a continuously running server. GitHub may delay scheduled runs.
- The trend and volatility values are descriptive summaries of the stored observations, not predictions.
- Do not use the output to make financial decisions.

## Install in a private GitHub repository

1. Extract the ZIP on your device.
2. Upload the extracted project files and folders to the root of your existing `ai-market-watcher` repository.
3. Allow replacing the existing project files when GitHub asks.
4. In GitHub, open **Settings → Actions → General**.
5. Under Workflow permissions, allow read and write permissions.
6. Open **Actions**, select **Educational Market Watch**, and use **Run workflow** to test it manually.

The project writes `history.json`, `state.json`, and `latest_report.json`. The workflow commits those generated files. Changes to those three generated files do not trigger another run.

## Optional Telegram notifications

Do not put bot tokens in source files or commit them.

1. Install Telegram if you choose to use this delivery method.
2. Create a Telegram bot using Telegram's official BotFather and keep its token private.
3. Send the bot a message from your Telegram account.
4. Obtain your chat ID using a trusted Telegram bot-management method.
5. In your GitHub repository, open **Settings → Secrets and variables → Actions**.
6. Add repository secrets named `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
7. Run the workflow manually and check your phone.

If the secrets are absent, the script still creates the report but sends no Telegram message.

## Files

- `market_data.py`: fetches quotes and checks timestamps.
- `app.py`: compares observations and creates descriptive analysis.
- `notifications.py`: optional Telegram delivery.
- `.github/workflows/monitor.yml`: scheduled GitHub Actions workflow.
- `state.json`: previous successful prices used for comparison.
- `history.json`: recent fresh observations used for trend and volatility descriptions.
- `latest_report.json`: latest observation and analysis report.

## Observation thresholds

The configured interval observation thresholds are 0.25% for the four FX pairs and 1.00% for BTC/USD between successful observations. These thresholds only flag a movement for review; they are not trade recommendations.

## Troubleshooting

- If an instrument has no quote, check the workflow log; the provider may be unavailable.
- If quote age is high or timestamp status is not valid, treat the observation as stale or uncertain.
- If trend is `insufficient_history`, allow more fresh scheduled observations to accumulate.
- If scheduled runs do not start on time, use the manual workflow trigger to test.
- Never share repository secrets, bot tokens, or passwords in chat.


## Mobile dashboard (Version 3)

The repository now includes `index.html`, a responsive dashboard that reads `latest_report.json` and `history.json`. It displays the latest collected prices, freshness labels, descriptive analysis, history sparklines, alerts, and report details. It refreshes the page data every 60 seconds, but does not trigger a new data collection.

### Publish the dashboard with GitHub Pages

1. Upload all files from this ZIP to the root of the existing repository, replacing the older files. Keep `.github/workflows/monitor.yml` in its folder.
2. Commit the changes to the `main` branch.
3. Open the repository's **Settings → Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Select branch **main** and folder **/(root)**, then save.
6. Wait for GitHub Pages to publish the site. The Pages section will show the published URL.
7. Open that URL on your Android phone. In Chrome, use the browser menu and choose **Add to Home screen** if you want a home-screen shortcut.

If the repository is private, Pages availability depends on the GitHub plan and repository settings. Do not make the repository public if it contains secrets or private information. Never place API keys, bot tokens, or passwords in `index.html`, JSON reports, or committed files.

The dashboard is a static read-only view. It does not send push notifications and a browser refresh does not force GitHub Actions to fetch new prices.
