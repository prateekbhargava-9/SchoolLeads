# SchoolLeads

AI-powered school lead generation, outreach, and follow-up agent for the **Mindler Career Guidance Program**.

## Overview

This project uses a [CrewAI](https://github.com/joaomdmoura/crewAI) multi-agent system to automate the full sales pipeline for pitching Mindler's Career Guidance Program to schools:

| Agent | Role |
|-------|------|
| **Lead Generator** | Searches the web for CBSE / ICSE / IB and state-board schools in a target city, collects contact details, and saves them to a CSV database |
| **Outreach Agent** | Reads new leads and generates personalised first-touch pitch emails, then marks leads as *contacted* |
| **Follow-Up Agent** | Reads all *contacted* leads and generates polite follow-up emails, then marks them as *followed_up* |

## Project Structure

```
SchoolLeads/
├── main.py          # CLI entry point
├── crew.py          # CrewAI Crew assembly and orchestration
├── agents.py        # Agent definitions (Lead Generator, Outreach, Follow-Up)
├── tasks.py         # Task definitions for each agent
├── tools.py         # Custom tools: search, CSV storage, email templates, email log
├── requirements.txt # Python dependencies
├── .env.example     # Environment variable template
└── tests/
    └── test_tools.py  # Unit tests for all tools
```

## Setup

### 1. Clone and install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key and (optional) rep details
```

`.env` variables:

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key used by the LLM agents | ✅ Yes |
| `OPENAI_MODEL_NAME` | Model to use (default: `gpt-4o-mini`) | No |
| `MINDLER_REP_NAME` | Your name (appears in email templates) | No |
| `MINDLER_REP_EMAIL` | Your email address (appears in templates) | No |
| `MINDLER_REP_PHONE` | Your phone number (appears in templates) | No |

## Usage

### Run the full pipeline (find leads → outreach → follow-up)

```bash
python main.py --city "Bangalore"
```

### Run individual stages

```bash
# 1. Generate leads only
python main.py --city "Mumbai" --mode leads

# 2. Send outreach emails to all new leads
python main.py --mode outreach

# 3. Follow up with all contacted leads
python main.py --mode followup
```

### View the current leads database

```bash
python main.py --list
```

## Data Files

The system creates these CSV files in the project root:

| File | Description |
|------|-------------|
| `leads_data.csv` | Master leads database with status tracking |
| `outreach_log.csv` | Audit log of all outreach emails sent |
| `followup_log.csv` | Audit log of all follow-up emails sent |

### Lead Status Flow

```
new → contacted → followed_up → converted / not_interested
```

## Running Tests

```bash
python -m pytest tests/test_tools.py -v
```
