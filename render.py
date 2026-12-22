"""HTML for the library page and the guide pages. All guide text is escaped."""
import html
import re

TAGS = {
    "tested": '<span class="tag tst">Tested</span>',
    "source": '<span class="tag src">Source</span>',
    "estimate": '<span class="tag est">Estimate</span>',
    "unconfirmed": '<span class="tag unk">Unconfirmed</span>',
}


def fmt(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def page(title, body, script=""):
    tag = f'<script src="{script}"></script>' if script else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="/static/style.css">
</head>
<body>
<main>
{body}
</main>
{tag}
</body>
</html>
"""


def difficulty(guide):
    return next((f["text"] for f in guide["facts"] if f["label"] == "Difficulty"), "")


LIVE = "If we don't have it, an agent reads the provider's docs and writes one. This can take a few minutes."
DEMO = "This copy only opens the guides below. To have the agent research another app, use the <a href='https://oauth-setup-guides-jt1l.onrender.com/'>live site</a>. The agent wrote the Calendly and Notion guides live."


def home_page(library, generated, demo=False):
    def rows(guides):
        return "\n".join(
            f'<li><a href="/guide/{g["slug"]}">{html.escape(g["name"])}</a><p>{fmt(g["lead"])}</p>'
            f'<p class="soft">Difficulty: {fmt(difficulty(g))}</p></li>'
            for g in guides
        )

    recent = ""
    if generated:
        recent = f"""<h2>Written by the agent</h2>
<p class="soft">Nobody has reviewed these yet. Check the sources before you rely on them.</p>
<ul class="guides">{rows(generated)}</ul>"""
    body = f"""<h1>How hard is it to get your OAuth app approved?</h1>
<p class="lead">Before users can connect an app to your product, you may need to register with its provider and wait for a review. Look up the app to see the steps, the wait and what could block you.</p>
<form id="search">
<label for="app">App name or website</label>
<div class="row"><input id="app" name="app" maxlength="80" autocomplete="off" required placeholder="Slack, or slack.com"><button>Get the guide</button></div>
<p class="soft">{DEMO if demo else LIVE}</p>
</form>
<section id="progress" hidden aria-live="polite">
<h2 id="status"></h2>
<ol id="log"></ol>
</section>
<h2>Ready guides</h2>
<ul class="guides">{rows(library)}</ul>
{recent}"""
    return page("OAuth app setup guides", body, "/static/home.js")


def origin(guide):
    made = guide.get("generated")
    sample = guide.get("sample")
    if sample:
        return (
            f"Sample prepared on {guide['checked']} with an AI assistant. The website's live agent did not write it. "
            f"The agent's checking code matched {sample['matched']} of {sample['claimed']} sourced statements to text on "
            f"{sample['pages_read']} saved pages. No step has been tested."
        )
    if guide.get("tested"):
        return f"Sources read on {guide['checked']}. {guide['tested']}"
    if not made:
        return (
            f"Sources read on {guide['checked']}. We have not registered a real app yet, "
            "so no step here is marked as tested."
        )
    text = (
        f"An agent wrote this on {guide['checked']}. Nobody has reviewed it, and no step has been tested. "
        f"The agent opened {made['pages_read']} pages. "
        f"{made['matched']} of {made['claimed']} sourced statements were matched to text on the page they cite."
    )
    if made["matched"] < made["claimed"]:
        text += " The rest are marked Unconfirmed."
    return text


def guide_page(guide):
    def links(keys):
        # A missing key raises KeyError, so a guide can't cite an unknown source.
        found = (guide["sources"][k] for k in keys)
        return ", ".join(f'<a href="{html.escape(url)}">{html.escape(label)}</a>' for label, url in found)

    def proof(item):
        keys = item.get("src", [])
        if item["status"] == "source" and not keys:
            raise ValueError(f"{guide['slug']}: sourced claim without a source: {item}")
        return f'{TAGS[item["status"]]} {links(keys)}'

    name = html.escape(guide["name"])
    tested = f'{TAGS["tested"]} we did this &nbsp; ' if guide.get("tested") else ""
    facts = "\n".join(f'<dt>{fmt(f["label"])}</dt><dd>{fmt(f["text"])} {proof(f)}</dd>' for f in guide["facts"])
    alert = ""
    if guide["alert"]["items"]:
        items = "\n".join(f"<p>{fmt(a['text'])} {proof(a)}</p>" for a in guide["alert"]["items"])
        alert = f'<div class="alert"><h3>{fmt(guide["alert"]["title"])}</h3>{items}</div>'
    choose = "\n".join(f"<li>{fmt(c['text'])} {proof(c)}</li>" for c in guide["choose"])
    steps = "\n".join(
        f'<li><input type="checkbox" id="s{n}"><div><h3><label for="s{n}">{n}. {fmt(s["title"])}</label></h3>'
        + "".join(f"<p>{fmt(p)}</p>" for p in s["body"])
        + f"{proof(s)}</div></li>"
        for n, s in enumerate(guide["steps"], 1)
    )
    stuck = "\n".join(
        f'<tr><td>{fmt(r["see"])}</td><td>{fmt(r["why"])}</td><td>{fmt(r["do"])} '
        + (links(r["src"]) if r["src"] else TAGS["tested" if r.get("tested") else "unconfirmed"])
        + "</td></tr>"
        for r in guide["stuck"]
    )
    roles = "\n".join(f"<tr><td>{fmt(a)}</td><td>{fmt(b)}</td></tr>" for a, b in guide["roles"])
    unknown = "\n".join(f"<li>{fmt(u)}</li>" for u in guide["unknown"])
    body = f"""<nav><a href="/">All guides</a><button type="button" id="copy">Copy link</button></nav>
<article data-slug="{guide["slug"]}">
<h1>Set up an OAuth app for {name}</h1>
<p class="lead">{fmt(guide["lead"])}</p>
<p class="soft">{html.escape(origin(guide))}</p>
<p>{tested}{TAGS["source"]} stated in the linked page &nbsp; {TAGS["estimate"]} our judgment &nbsp; {TAGS["unconfirmed"]} not proven</p>
<dl>
{facts}
</dl>
{alert}
<h2>First, do you need your own app?</h2>
<ul>
{choose}
</ul>
<h2>Steps</h2>
<p class="soft">Ticks are saved in this browser only.</p>
<ol class="steps">
{steps}
</ol>
<h2>If you get stuck</h2>
<div class="scroll"><table>
<tr><th>What you see</th><th>Why</th><th>What to do</th></tr>
{stuck}
</table></div>
<h3 class="gap">{fmt(guide["message"]["title"])}</h3>
<p>"{fmt(guide["message"]["text"])}"</p>
<h2>Who does what</h2>
<div class="scroll"><table>
<tr><th>An agent can</th><th>You need to</th></tr>
{roles}
</table></div>
<p class="soft gap">This split is our recommendation. We have not tested an agent on {name}'s setup screens.</p>
<h2>What we still don't know</h2>
<ul>
{unknown}
</ul>
</article>"""
    return page(f"{guide['name']} OAuth app setup guide", body, "/static/guide.js")


def missing_page():
    body = """<h1>We don't have that guide</h1>
<p class="lead">Generated guides can disappear when the server restarts.</p>
<p><a href="/">Search for the app again</a></p>"""
    return page("Guide not found", body)
