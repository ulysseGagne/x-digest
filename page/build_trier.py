# page/build_trier.py
"""
Put the page that sorts together: page/trier.html, page/feed.json (what each
post says, and why each answer lets it go) and page/digest.json (what each
answer keeps, and why). Writes trier/index.html: one file, that asks nothing
of any other site.

It refuses to build when something doesn't hold: a post without a line, one
let go without a reason or kept with one, a reason too long to be read as it
goes by, « Cinq, pas plus » where five weren't kept, a dash.

Run from the repository's folder:
    python3 page/build_trier.py
"""

import json
import os
import re

from build import ADDRESS, check, day, french, posted

OUTPUT = "trier/index.html"
LINE, REASON, MORE = 86, 32, 170    # characters at most
RULES = 6                           # the five of regles.txt, then « cinq au plus, jamais de remplissage »

HEADING = "X, transformé en plateforme d'apprentissage"
PROBLEM = "Comment apprendre sur X sans y passer la soirée?"
FACTS = "une IA lit le fil et garde ce qui vaut la lecture, selon des règles écrites en mots simples · puis le fil se termine"
WHOSE = "Exemple : le fil d'Anthropic, une compagnie d'IA, résumé en français."
QUESTION = "Qu'est-ce qui vaut votre temps?"
AGAIN = "Le même fil, trié autrement"
STOP = "C'est tout pour aujourd'hui."
FEW = {5: "Cinq publications, la plus utile en premier.", 4: "S'il y en a quatre, c'est quatre.", 3: "S'il y en a trois, c'est trois.", 2: "S'il y en a deux, c'est deux."}
REAL = "De vraies publications, triées et résumées par une IA en décembre 2026. Cette page rejoue le tri."

TWO_SORTS = "Le tri de X, et celui-ci"
THEIRS = "Celui de X prédit vos gestes"
# https://github.com/xai-org/x-algorithm : what its model predicts for each post, and the sign of its weight
UP = ["aimer", "répondre", "republier", "citer", "partager", "cliquer", "suivre", "s'attarder"]
DOWN = ["« pas intéressé »", "masquer", "bloquer", "signaler"]
SOURCE = "Selon [le code publié par X](https://github.com/xai-org/x-algorithm)."
OURS = "Celui-ci suit votre réponse"
KEEPS = ["une idée, pas une réaction", "une source ou une vraie expérience", "rien pour choquer"]
STOPS = ["cinq, au plus"]
FOOTER = [
    "Les publications sont vraies : celles d'Anthropic sur X, du {first} au {last}, celles qui ont pu être lues. "
    "Claude les a lues et triées le 27 décembre 2026, puis a écrit, le 29, leurs résumés en français et la raison de celles qui partent. "
    "Cette page rejoue ce tri.",
    "Un projet d'Ulysse Gagné, sans lien avec X ni Anthropic. [Le code et les règles](https://github.com/ulysseGagne/x-digest)",
]


def in_feed_order(posts):
    """The latest day first, as a feed does; within a day, the order they were written in, so that a thread can be read."""
    return sorted(posts, key=lambda post: (-posted(post["id"]).toordinal(), int(post["id"])))


def why_out(post, answer):
    """The number of the rule it fails under this answer, and that rule in a few words."""
    return post["out"].get(answer) or post["out"]["*"]


def why_in(post, answer, digest):
    """Why it stays, in a few words: the highlight of its reason in digest.json, unless feed.json says it shorter."""
    kept = {rule["key"]: rule["kept"] for rule in digest["rules"]}[answer]
    highlight = next(re.search("==(.+?)==", one["why"]).group(1) for one in kept if one["id"] == post["id"])
    return post.get("stay", {}).get(answer) or highlight.rstrip(".")


def check_feed(feed, digest):
    assert [post["id"] for post in feed["feed"]] == [post["id"] for post in digest["read"]], "the feed isn't what was read"
    kept = {rule["key"]: [post["id"] for post in rule["kept"]] for rule in digest["rules"]}
    assert [answer["key"] for answer in feed["answers"]] == list(kept), "the answers aren't the digest's"
    for post in feed["feed"]:
        texts = [post["line"], post.get("more", "")]
        assert len(post["line"]) <= LINE and len(texts[1]) <= MORE, f"too long: {post['id']}"
        for answer, ids in kept.items():
            if post["id"] in ids:
                assert post.get("more"), f"{post['id']} stays, with nothing more to say"
                texts.append(why_in(post, answer, digest))
                assert len(texts[-1]) <= REASON, f"{len(texts[-1])} characters: {texts[-1]}"
                continue
            rule, reason = why_out(post, answer)
            texts.append(reason)
            assert 1 <= rule <= RULES, f"{post['id']}: no rule {rule}"
            assert len(reason) <= REASON, f"{len(reason)} characters: {reason}"
            assert reason != "Cinq, pas plus" or len(ids) == 5, f"{answer} keeps {len(ids)}: « {reason} » isn't why {post['id']} goes"
        for text in texts:
            assert "—" not in text and "–" not in text, f"a dash: {text}"


def card(post):
    date = posted(post["id"])
    short = f"{day(date).split()[0]} {'nov.' if date.month == 11 else 'déc.'}"
    return (
        f'      <div class="card"><p class="top"><i>A</i><b>Anthropic</b> @AnthropicAI · {short}</p>'
        f'<p class="reason"></p><p class="text">{french(post["line"])}</p></div>'
    )


def words(some):
    return "".join(f"<li>{french(word)}</li>" for word in some)


def main():
    with open("page/digest.json", encoding="utf-8") as f:
        digest = json.load(f)
    with open("page/feed.json", encoding="utf-8") as f:
        feed = json.load(f)
    with open("page/regles.txt", encoding="utf-8") as f:
        rules = f.read().strip()
    check(digest)
    check_feed(feed, digest)

    posts = in_feed_order(feed["feed"])
    place = {post["id"]: n for n, post in enumerate(posts)}
    kept = {rule["key"]: rule["kept"] for rule in digest["rules"]}
    asks = {rule["key"]: rule["asks"] for rule in digest["rules"]}
    stays = {key: {post["id"] for post in posts} for key, posts in kept.items()}
    dates = sorted(posted(post["id"]) for post in posts)
    assert all(date.year == 2026 and date.month in (11, 12) for date in dates), "the cards only know November and December 2026"

    data = {
        "posts": [
            {
                "text": french(post["line"]),
                "more": french(post.get("more", "")),
                "day": day(posted(post["id"])),
                "link": f"https://x.com/{digest['account']}/status/{post['id']}",
                "out": ["" if post["id"] in stays[key] else french(why_out(post, key)[1]) for key in kept],
            }
            for post in posts
        ],
        "answers": [
            {
                "label": answer["label"].replace("'", "’"),
                "asks": french(asks[answer["key"]]),
                "few": french(FEW[len(kept[answer["key"]])]),
                "kept": [
                    {
                        "post": place[one["id"]],
                        "why": french(one["why"]),
                        "short": french(f"=={why_in(posts[place[one['id']]], answer['key'], digest)}=="),
                    }
                    for one in kept[answer["key"]]
                ],
            }
            for answer in feed["answers"]
        ],
    }

    with open("page/trier.html", encoding="utf-8") as f:
        page = f.read()
    for name, value in {
        "TITLE": french(HEADING),
        "HEADING": french(HEADING),
        "DESCRIPTION": french(FACTS).replace("&nbsp;", " "),
        "ADDRESS": ADDRESS + "trier/",
        "PROBLEM": french(PROBLEM),
        "FACTS": french(FACTS),
        "WHOSE": french(WHOSE),
        "QUESTION": french(QUESTION),
        "AGAIN": french(AGAIN),
        "ANSWERS": "".join(f'<button type="button" aria-pressed="false" style="--i:{i}">{french(answer["label"])}</button>' for i, answer in enumerate(feed["answers"])),
        "CARDS": "\n".join(card(post) for post in posts),
        "STOP": french(STOP),
        "REAL": french(REAL),
        "TWO_SORTS": french(TWO_SORTS),
        "THEIRS": french(THEIRS),
        "UP": words(UP),
        "DOWN": words(DOWN),
        "SOURCE": french(SOURCE),
        "OURS": french(OURS),
        "KEEPS": words(KEEPS),
        "STOPS": words(STOPS),
        "RULES": french(rules.replace("==", "\0")).replace("\0", "=="),    # word for word: its own « == » isn't a highlight
        "FOOTER": "".join(f"<p>{french(line.format(first=day(dates[0]), last=day(dates[-1]) + ' 2026'))}</p>" for line in FOOTER),
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }.items():
        page = page.replace(f"%%{name}%%", value)
    assert "%%" not in page, "a blank wasn't filled: " + re.search(r"%%\w*", page).group()
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"{OUTPUT}: {len(page.encode()) / 1024:.0f} KB, " + ", ".join(f"{key} {len(posts)}" for key, posts in kept.items()))


if __name__ == "__main__":
    main()
