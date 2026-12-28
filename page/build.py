# page/build.py
"""
Put the page together: page/template.html and page/digest.json, the posts that
were read and what each rule kept of them. Writes index.html: one file, that
asks nothing of any other site.

It refuses to build when something doesn't hold: a date that isn't the one
written in the post's own number, a rule that keeps more than five posts, a
post kept that was never read, a sentence too long to be read at a glance.

Run from the repository's folder:
    python3 page/build.py                              index.html, the page anyone opens
    python3 page/build.py --live ../server/repo/dist   the same page, with a field for another account

--digest and --output choose other files. The visitor's own words get their field once digest.json has the
address of the server that reads them ("words").
"""

import argparse
import html
import json
import os
import re
from datetime import datetime, timedelta, timezone

ADDRESS = "https://ulyssegagne.github.io/x-digest/"
MOST = 5            # posts a digest may hold, whatever the rule
LONGEST = 190       # characters in a sentence
STOPS = (5, 3, 1)
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
QUEBEC = timezone(timedelta(hours=-5))

ACCOUNT_FIELD = """      <form class="account" action="" novalidate>
        <fieldset>
          <legend>Quel compte lire?</legend>
          <div class="field"><input name="account" type="text" inputmode="url" autocapitalize="none" autocorrect="off" autocomplete="off" spellcheck="false" maxlength="200" placeholder="x.com/AnthropicAI" aria-label="L’adresse d’un compte X"><button>Lire</button></div>
          <p class="note" role="status"></p>
        </fieldset>
      </form>
"""
WORDS_FIELD = """      <form class="words" action="" novalidate>
        <div class="field"><input name="words" type="text" maxlength="120" autocomplete="off" placeholder="ou dites-le dans vos mots" aria-label="Ce qui vaut votre temps, dans vos mots"><button>Relire</button></div>
        <p class="note" role="status"></p>
      </form>
"""


def posted(post_id):
    """The day a post went out, in Quebec: its number holds the time, to the millisecond."""
    seconds = ((int(post_id) >> 22) + 1288834974657) / 1000
    return datetime.fromtimestamp(seconds, QUEBEC).date()


def day(date):
    return f"{'1er' if date.day == 1 else date.day} {MONTHS[date.month - 1]}"


def french(text):
    """Plain text to HTML: ==words== highlighted, [words](address) linked, French spaces that never break."""
    text = html.escape(text, quote=False).replace("'", "’")
    text = re.sub(r"« ", "«\u00a0", text)
    text = re.sub(r" ([»:%$])(?!//)", "\u00a0\\1", text)
    text = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00a0", text)
    text = re.sub(r"==(.+?)==", r"<mark>\1</mark>", text)
    text = re.sub(r"\[(.+?)\]\((https://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', text)
    return text.replace("\u00a0", "&nbsp;")


def count(n):
    return "aucune gardée" if n == 0 else "1 gardée" if n == 1 else f"{n} gardées"


def check(digest):
    read = [post["id"] for post in digest["read"]]
    assert len(read) == len(set(read)), "a post is there twice"
    assert read == sorted(read, key=int), "the posts aren't in the order they went out"
    for post in digest["read"]:
        assert post["date"] == posted(post["id"]).isoformat(), f"{post['id']}: {post['date']}, but its number says {posted(post['id'])}"
    for rule in digest["rules"]:
        ids = [kept["id"] for kept in rule["kept"]]
        assert len(ids) <= MOST, f"{rule['key']} keeps {len(ids)} posts"
        assert len(ids) == len(set(ids)), f"{rule['key']} keeps a post twice"
        for kept in rule["kept"]:
            assert kept["id"] in read, f"{kept['id']} was never read"
            assert kept["id"] in digest["sentences"], f"{kept['id']} has no sentence"
            assert kept["why"].count("==") == 2, f"{rule['key']}, {kept['id']}: one highlight, no more, no less"
            for text in digest["sentences"][kept["id"]], kept["why"]:
                assert len(text) <= LONGEST, f"{len(text)} characters: {text}"
                assert "—" not in text and "–" not in text, f"a dash: {text}"


def post_html(digest, kept):
    post_id = kept["id"]
    link = f"https://x.com/{digest['account']}/status/{post_id}"
    return (
        f'<li data-id="{post_id}"><p class="says">{french(digest["sentences"][post_id])}</p>'
        f'<p class="why">{french(kept["why"])}</p>'
        f'<p class="from">{day(posted(post_id))} · <a href="{link}" rel="noopener">la publication, sur&nbsp;X</a>&nbsp;↗</p></li>'
    )


def main():
    options = argparse.ArgumentParser()
    options.add_argument("--digest", default="page/digest.json")
    options.add_argument("--output", default="index.html")
    options.add_argument("--live", metavar="FOLDER")
    options = options.parse_args()
    output = os.path.join(options.live, "index.html") if options.live else options.output
    with open(options.digest, encoding="utf-8") as f:
        digest = json.load(f)
    check(digest)
    with open("page/regles.txt", encoding="utf-8") as f:
        text = f.read().strip()
    words = "/digest" if options.live else digest.get("words", "")

    rules = {
        rule["key"]: {
            "asks": french(rule["asks"]).replace("&nbsp;", "\u00a0"),
            "kept": [{"id": kept["id"], "html": post_html(digest, kept)} for kept in rule["kept"]],
        }
        for rule in digest["rules"]
    }
    first = digest["rules"][0]
    shown = {kept["id"] for kept in first["kept"]}

    def choices(name, options, picked):
        return "".join(
            f'<label><input type="radio" name="{name}" value="{value}" autocomplete="off"{" checked" if value == picked else ""}><span>{label}</span></label>'
            for value, label in options
        )

    with open("page/template.html", encoding="utf-8") as f:
        page = f.read()
    for name, value in {
        "TITLE": french(digest["title"]).replace("&nbsp;", " "),
        "HEADING": french(digest["title"]),
        "DESCRIPTION": french(digest["description"]).replace("&nbsp;", " "),
        "ADDRESS": ADDRESS,
        "READ": str(len(digest["read"])),
        "WHOSE": french(digest["whose"]),
        "KEPT": count(len(first["kept"])).replace(" ", "&nbsp;"),
        "STRIP": "".join(f'<i class="{"kept" if post["id"] in shown else ""}" style="--i:{i}"></i>' for i, post in enumerate(digest["read"])),
        "CHOICES": choices("what", [(rule["key"], french(rule["label"])) for rule in digest["rules"]], first["key"]),
        "POSTS": "".join(post["html"] for post in rules[first["key"]]["kept"]),
        "STOPS": choices("when", [(n, n) for n in STOPS], STOPS[0]),
        "PUNCH": french(digest["punch"]),
        "ALWAYS": french(digest["always"]),
        "RULES": french(text),
        "RULE_NOW": french(first["asks"]),
        "ACCOUNT_FIELD": ACCOUNT_FIELD if options.live else "",
        "WORDS_FIELD": WORDS_FIELD if words else "",
        "WORDS": words,
        "FURTHER": f'      <p><a href="{digest["live"]}">Essayer avec un autre compte</a>&nbsp;↗</p>\n' if digest.get("live") and not options.live else "",
        "FOOTER": "".join(f"<p>{french(line)}</p>" for line in digest["footer"]),
        "DATA": json.dumps({"account": digest["account"], "read": [post["id"] for post in digest["read"]], "rules": rules}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }.items():
        page = page.replace(f"%%{name}%%", value)
    assert "%%" not in page, "a blank wasn't filled: " + re.search(r"%%\w*", page).group()
    with open(output, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"{output}: {len(page.encode()) / 1024:.0f} KB, {len(digest['read'])} posts read, " + ", ".join(f"{r['key']} {len(r['kept'])}" for r in digest["rules"]))


if __name__ == "__main__":
    main()
