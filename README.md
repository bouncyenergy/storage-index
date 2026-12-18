# Storage Index – market comparison (Bouncy Energy Development)

Static web page (`docs/`) built on the Clean Horizon Storage Index (monthly data, 26 zones).

* `scripts/fetch_data.py` – fetches and **strictly validates** the data, writes `data/*.csv` and `docs/data.js`. Exits with an error if the page structure or data looks different.
* `.github/workflows/update.yml` – runs every Monday (and manually via *Actions → Run workflow*). If the fetch fails the run turns red **and an issue is opened** → e-mail.
* `docs/index.html` – the page (Chart.js, no build step). Open locally by double-clicking, or publish with GitHub Pages (*Settings → Pages → Branch: main, folder /docs*).

## E-mail when the fetch fails
GitHub e-mails you when a scheduled workflow fails (*GitHub → Settings → Notifications → Actions: "Send notifications for failed workflows only"*, e-mail ticked). The workflow also opens an issue; make sure you are **Watching** the repo (*Watch → All activity*) so the issue e-mails you too.

## Run locally
```
pip install requests
python scripts/fetch_data.py
```

## PDF for Clean Horizon
Open `docs/index.html?print=1` in Chrome → Print → Save as PDF (background graphics on).

Source: Clean Horizon – https://www.cleanhorizon.com/battery-index/ . Check Clean Horizon's terms before publishing publicly.
