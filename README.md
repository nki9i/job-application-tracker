# 📊 Job Application Tracker

Automatically tracks your job applications by scanning your Gmail inbox and organizing everything into a live Streamlit dashboard.

## Features

- 🔍 **Auto-scan Gmail** for job-related emails (applications, confirmations, interviews, rejections, offers)
- 🗄️ **SQLite storage** — no external DB needed
- 📈 **Streamlit dashboard** with status breakdown, timeline, and company list
- 🏷️ **Smart classification** — detects status from email content (Applied / Interview / Rejected / Offer)
- 🔄 **Incremental sync** — only fetches new emails on each run

## Setup

```bash
git clone https://github.com/nki9i/job-application-tracker
cd job-application-tracker
pip install -r requirements.txt
```

### Gmail API credentials
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the **Gmail API**
3. Create OAuth 2.0 credentials → download as `credentials.json` → place in project root

```bash
python tracker.py        # sync emails → DB
streamlit run dashboard.py  # launch dashboard
```

## Tech Stack

- Python · Gmail API · SQLite · Streamlit · Pandas
