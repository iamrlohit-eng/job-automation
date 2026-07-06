# Job Automation Project

This project automates a ToS-safe, human-in-the-loop job application workflow using Python 3.12, Playwright, and the Gmail API.

## Overview

The script performs four steps in order:

1. Opens a Playwright Chromium session and asks the user to log in to LinkedIn manually.
2. Searches LinkedIn Jobs using the public visible interface and saves discovered jobs to CSV.
3. Builds a templated email body and attaches the local resume PDF.
4. Sends the email through the Gmail API when the workflow is run without `--dry-run`.

## ToS compliance disclaimer

This project only automates actions a real user could perform manually. It does not bypass logins, CAPTCHA, or rate limits. It only reads publicly visible job information and it pauses for manual human login rather than attempting to enter credentials automatically. LinkedIn automation must comply with LinkedIn's User Agreement.

## Google Cloud setup

1. Create a Google Cloud project.
2. Enable the Gmail API from the Google Cloud Console.
3. Create an OAuth 2.0 Client ID of type "Desktop app".
4. Download the client secret JSON file and place it at `credentials/credentials.json`.
5. Run the script once to complete the OAuth consent flow and generate `credentials/token.json`.

## First-run OAuth flow

On the first run, the script opens a browser window for Google consent. After approval, Google stores the refresh token in `credentials/token.json`.

## Playwright setup

Install the Chromium browser runtime:

```bash
playwright install chromium
```

## Running from VS Code

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and adjust values as needed.

### 3. Example launch configuration

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Run Job Automation",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/job_automation/main.py",
      "console": "integratedTerminal",
      "args": ["--dry-run"]
    }
  ]
}
```

## How the code works

The workflow runs in four short steps:

1. The script opens a Chromium browser and waits for you to complete LinkedIn login manually. It uses a saved browser session so future runs can reuse the same login state.
2. It opens the LinkedIn Jobs search page for your keywords and date filter, scrolls through visible public results, and extracts job title, company, location, and job URL.
3. For each discovered job, it opens the public job page and looks for visible recruiter email addresses if they are available.
4. It composes a formal email, attaches the resume PDF, and sends it through Gmail using OAuth2.

## Time estimate

The full run usually takes around 3 to 10 minutes depending on:
- how quickly you complete LinkedIn login,
- how many jobs are found,
- how many emails are sent,
- and how responsive the websites are.

Each job search step includes small random delays to avoid hammering LinkedIn and to behave more like a normal user.

## Customizing the workflow

- Edit `SEARCH_KEYWORDS` and `LOCATION_FILTER` in `.env` to control job searches.
- Update `data/recipients.json` with recipient names and email addresses.
- Replace `resume.pdf` with your real resume before running the email step.
