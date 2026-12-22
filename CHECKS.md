# What we checked

Checked on 22 December 2026. The ready guides were researched and written with an AI assistant, using the providers' own pages. All source links opened when they were checked.

## Statements compared with their source again

| Guide | Statement | Result |
|---|---|---|
| Slack | First check up to 10 business days, then up to 10 weeks | Matches the review guide |
| Slack | 10 active workspaces needed before submitting | **Updated.** The review guide asks for 10 workspaces, but the Marketplace rules also mention 20 monthly active users. The guide now shows this disagreement and the 28-day meaning of "active". |
| Slack | `search:read` is not accepted in the Marketplace | Matches the rules and the review guide |
| Slack | Unlisted apps get at most 15 messages per request | Matches the rate limits page |
| Gmail | Restricted review takes 6 weeks | Google's pages disagree: 6 weeks, several weeks and several months. The guide lists all three. |
| LinkedIn | A rejected Community Management app can't reapply | Matches the review page |
| LinkedIn | Access tokens last 60 days | Matches the OAuth and refresh token pages |

## Real test: GitHub

We registered a test OAuth app from a personal account and opened its permission screen.

| What the guide said | What happened | Change |
|---|---|---|
| Review step: Unconfirmed | The app was created immediately, with no review | Now marked Tested |
| Enter a callback URL | The form calls it "Redirect URI", allows up to 10 and has a wildcard option | **Corrected** |
| Keep token expiry on | "Expire user access tokens" was already ticked | Added |
| No scope means public information only | The permission screen said "Public data only" | Added |
| Nothing about how a new app looks to users | The screen showed "Created less than a day ago" and "Fewer than 10 GitHub users" | **Added.** We had not found this in the docs |

We did not create a client secret, authorize the app, exchange a code or test an organization account.

## Live agent runs

We ran the agent with Gemini's free plan on 22 December 2026.

| App typed | Result |
|---|---|
| Calendly | Guide written. All 15 sourced statements matched a page the agent opened. An earlier run took about 80 seconds. |
| Notion | Guide written. All 16 sourced statements matched. |
| hubspot.com | Guide written in under 2 minutes by a fallback model, because the main one had reached its daily limit. All 15 sourced statements matched, but it did not find HubSpot's marketplace review page. |
| Asana | Guide written in just over 2 minutes by a fallback model, started from the website's search box. All 14 sourced statements matched, and it found the review time. |
| Dropbox, on the live site | Guide written in under 2 minutes. All 13 sourced statements matched, but the agent read only 4 of Dropbox's pages and missed its main approval rule: after 50 users, an app has two weeks to get production approval. The guide did say it could not find the review process. |
| Dropbox again, after the fix below | Guide written in about 2 minutes. The agent read 6 pages, all 14 sourced statements matched, and it found the 50-user rule. |
| Spotify, on the live site | Guide written. All 18 sourced statements matched. |
| Trello, on the live site | Guide written, but it took about 7 minutes because the AI service was busy. All 12 sourced statements matched. |
| Zzqflorbix (made up) | The agent said it could not tell which app was meant |

For Calendly and Notion we compared some main statements with the pages ourselves: single redirect address, credentials shown once, the limit of 8 token requests a minute, single-use refresh tokens, installation scope that can't be changed, and the 5 to 10 business day Marketplace reply. They matched.

On 23 December we did the same for the Dropbox, Spotify and Trello guides before adding them to the library. We compared Dropbox's 50-user rule and `token_access_type`, Spotify's Premium requirement, five-user limit, 6-month refresh tokens and new policy date, and Trello's review time, `offline_access` and workspace restriction. They matched.

What we corrected after these runs:

- The agent wrote about a deadline of 31 August 2026 as if it were still ahead. It is now told today's date.
- It used internal page codes such as `p7` in the text. It now uses page titles.
- For HubSpot it stopped before looking for the marketplace review page. It is now told to try each topic before stopping.
- For Dropbox it stopped after four pages. The code now makes it keep looking until at least six pages are open, starting with approval and review pages.
- One Gemini model often gave no answer, so the first attempts were slow or failed. We removed that model and added others to fall back on.
- A slow run still said that most guides take about 2 minutes. After two and a half minutes the page now says the service is slow.
- A shared link to an agent's guide failed once the free server had slept. It now offers to write the guide again.

## Zoom sample

We saved nine Zoom and Composio pages and ran the agent's quote-checking code on the guide. All 16 sourced statements matched text on the page they cite. This tests the checking code on real pages. It does not test the live agent.

- Zoom's only published response time we found, 5 business days, is from a 2022 blog post. The current review page gives no number, so the guide says both.
- Sharing a beta outside your own Zoom account needs security scan results and other documents. This is easy to miss, because the review page only says that beta apps do not require review.

## What we learned

- **Permissions can matter more than the provider.** Gmail's estimate goes from 10 business days for sending to 6 weeks for reading.
- **Default scopes can cause trouble.** Composio's Slack defaults include `search:read`, which the Marketplace does not accept. Its Gmail default is full mailbox access, which needs Google's longest review.
- **Setup docs can miss a step.** Composio's LinkedIn steps don't mention the Products tab, although its default scopes depend on it.
- **Rules change.** GitHub has two changes coming, on 5 January and 1 February 2027, so every guide shows the date it was checked.

## What we have not verified

- Whether the Slack, Gmail, LinkedIn and Zoom screens match their docs. We have registered an app only on GitHub.
- GitHub's sign-in after the permission screen, and approval by an organization.
- Any actual review or approval time.
- Most of what the agent writes. We compared only some statements in five of its guides, and tried none of the steps on a real account.
- Whether using Composio's approved Slack app covers a customer's own commercial product.
