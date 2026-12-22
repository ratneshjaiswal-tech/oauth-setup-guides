# OAuth app setup guides

A website that tells developers how to set up a provider's OAuth app and get it approved: how hard it is, how long it takes, what can block them, and which steps need a person.

**Demo:** https://ratneshjaiswal-tech.github.io/oauth-setup-guides/

It has ready guides for GitHub, Slack, Gmail, LinkedIn and Zoom. For any other app, the full version has an AI agent that researches it and writes a guide with its own link.

**Status:** the ready guides work. **Live research is turned off in the demo**, because it needs a paid AI API key. The agent's code is here, but it has been tested only with a stand-in for the AI, not with a live API call. The Zoom guide is a sample in the agent's format: it was prepared ahead of time with an AI assistant, then checked with the agent's own quote-checking code. We registered one real OAuth app, on GitHub, and stopped at its permission screen. No other guide has been tested on a real provider account.

## Run it

You need Python 3.12.

```
python -m venv .venv
.venv\Scripts\activate          # Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
ant auth login                  # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python server.py
```

Open http://127.0.0.1:8780. The ready guides work without signing in; only new guides need it, and each one uses paid API credits.

To run it without the paid agent, use `python server.py --demo`. The GitHub Pages demo is in `docs/`; run `python build_site.py` to rebuild it after changing a guide.

Run the tests with `python -m unittest`. They need no key and cost nothing.

To host it, set `HOST=0.0.0.0` and keep `ANTHROPIC_API_KEY` in the host's secret settings. `PORT` and `DAILY_LIMIT` (new guides per day, default 20) are optional.

## How it works

1. **Research:** Claude searches the web and opens the provider's pages. It takes notes with a short exact quote for each finding.
2. **Write:** Claude turns the notes into the same format the ready guides use.
3. **Check:** ordinary code looks for each quote in the page it cites. If the agent never opened that page, or the quote isn't there, the statement is marked Unconfirmed.

| File | What it does |
|---|---|
| `server.py` | Website, background jobs and limits |
| `agent.py` | Research, writing and quote checks |
| `render.py` | Page layout |
| `guides/data/` | Ready guides |
| `docs/` | The GitHub Pages demo |
| `CHECKS.md` | What was checked, corrected and not verified |

## Key decisions

- **Every statement shows how sure we are.** Tested, Source, Estimate or Unconfirmed. Tested appears only in the GitHub guide, on the parts we did ourselves.
- **The first four guides show different kinds of wait.** GitHub depends on customer approval, Slack on a marketplace, Gmail on the permission you choose, and LinkedIn on the product you request.
- **Code checks the agent, not another AI.** A quote is either on the page or it isn't.
- **Existing guides are reused.** The agent runs only for apps we don't have, which saves time and money.
- **Few parts.** There is no database or web framework, so it is easy to read and run.

The agent uses Claude Opus 5.6, which requires 30-day data retention. If the model declines a request, the API's default fallback model is used.

## Limitations

- A matching quote proves the words are on the page. It does not prove the agent understood them correctly.
- The agent can't read pages that need a login or JavaScript. Quotes from PDFs can't be checked, so they are marked Unconfirmed.
- Generated guides are stored as files. On a host that clears its disk, their links stop working after a restart.
- Guides do not update themselves. Each one shows the date its sources were read.
- Anyone who can open the site can start a new guide. Only two run at once, and there is a daily limit, but there are no user accounts.
- The cost and time of a live run have not been measured.
