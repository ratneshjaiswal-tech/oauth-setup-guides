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

- Whether the providers' screens match their docs. This needs a real registration.
- Any actual review or approval time.
- How well the agent does on a real app. Its tests use made-up pages and replies.
- Whether using Composio's approved Slack app covers a customer's own commercial product.
