# OAuth app setup guides

A website that tells developers how to set up a provider's OAuth app and get it approved: how hard it is, how long it takes, what can block them, and which steps need a person.

**Live site, with the agent:** https://oauth-setup-guides-jt1l.onrender.com

It runs on a free host and sleeps after 15 minutes without visitors, so the first page can take about a minute to open.

**Backup copy, ready guides only:** https://ratneshjaiswal-tech.github.io/oauth-setup-guides/

It has ready guides for GitHub, Slack, Gmail, LinkedIn and Zoom, plus Calendly, Notion, Dropbox, Spotify and Trello guides that the agent wrote live. For any other app, an AI agent researches it and writes a guide with its own link.

**Status:** the ready guides and live research both work. `CHECKS.md` has the results of the agent's runs. The Zoom guide is a sample in the agent's format: it was prepared ahead of time with an AI assistant, then checked with the agent's own quote-checking code. We registered one real OAuth app, on GitHub, and stopped at its permission screen. No other guide has been tested on a real provider account.

## Run it

You need Python 3.12 and nothing else to install.

```
python server.py --demo     # ready guides only, no key needed
```

To turn on live research, create a free Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey), set it as `GEMINI_API_KEY`, and run `python server.py`. Then open http://127.0.0.1:8780.

Run the tests with `python -m unittest`. They need no key. The GitHub Pages copy is in `docs/`; run `python build_site.py` to rebuild it after changing a guide.

To host it, set `HOST=0.0.0.0` and keep `GEMINI_API_KEY` in the host's secret settings. `PORT` and `DAILY_LIMIT` (new guides per day, default 20) are optional.

## How it works

1. **Research:** Gemini chooses which pages to open, starting from the provider's developer docs. Our code opens them and shows it the text and links, so it can follow the docs for up to four rounds.
2. **Write:** Gemini turns the pages into the same format the ready guides use, with a short exact quote for each sourced statement.
3. **Check:** ordinary code looks for each quote in the page it cites. If the agent never opened that page, or the quote isn't there, the statement is marked Unconfirmed.

| File | What it does |
|---|---|
| `server.py` | Website, background jobs and limits |
| `agent.py` | Research, writing and quote checks |
| `web.py` | Opens public web pages safely |
| `render.py` | Page layout |
| `static/scene.js` | The 3D picture on the home page, with no 3D library |
| `guides/data/` | Ready guides |
| `docs/` | The GitHub Pages copy |
| `CHECKS.md` | What was checked, corrected and not verified |

## Key decisions

- **Every statement shows how sure we are.** Tested, Source, Estimate or Unconfirmed. Tested appears only in the GitHub guide, on the parts we did ourselves.
- **The first four guides show different kinds of wait.** GitHub depends on customer approval, Slack on a marketplace, Gmail on the permission you choose, and LinkedIn on the product you request.
- **The 3D picture carries information.** One slab is one work week of provider review, using the longest time each provider publishes. A dashed block means no time is published. While the agent works, each page it opens becomes a slab. The same times are in the list below the picture, and visitors can pause the motion.
- **Code checks the agent, not another AI.** A quote is either on the page or it isn't.
- **Existing guides are reused.** The agent runs only for apps we don't have, which saves time and the free AI limit.
- **Free to run.** The agent uses Gemini's free plan, which doesn't include web search on these models. So the agent follows links from the provider's own docs instead. This also keeps it close to official sources.
- **Light models choose pages, stronger ones write.** On our free account, Gemini Helium allowed 20 requests a day and was sometimes busy. Splitting the work saves the stronger models for writing, and the agent moves to another model when one is busy or used up.
- **Few parts.** There is no database, web framework or package to install, so it is easy to read and run.

## Limitations

- A matching quote proves the words are on the page. It does not prove the agent understood them correctly.
- Without web search, the agent can miss pages that the provider's docs don't link to. It can't read PDFs or pages that need a login or JavaScript.
- The free AI limit allows only a limited number of new guides a day. When the service is busy, a guide can take several minutes (Trello took about 7) or fail with a message to try again.
- On Gemini's free plan, Google may use what is sent to it. The agent sends only the app name and public pages. Google's terms require a paid plan if the site is offered to users in the EEA, Switzerland or the UK.
- Generated guides are stored as files. The free host clears them when the site sleeps or restarts, so an old link then shows a page that offers to write the guide again. The ready guides stay.
- Guides do not update themselves. Each one shows the date its sources were read.
- Anyone who can open the site can start a new guide. Only two run at once, and there is a daily limit, but there are no user accounts.
