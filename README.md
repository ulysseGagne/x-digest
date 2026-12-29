# Un fil d'actualité qui a une fin

A feed that ends. An AI reads an account's posts on X, keeps five at most by rules written in plain words, says why for each, then stops. Change what's worth your time, and the choice changes with it: **[try it](https://ulyssegagne.github.io/x-digest/)** (in French, nothing to install).

![The page: 44 posts read, 5 kept, then « C'est tout pour aujourd'hui. »](images/apercu.png)

## Why

X's own feed is ranked by an AI too, which predicts, among other things, [how long you'll spend on each post](https://github.com/xai-org/x-algorithm). This one works from the reader's rules instead, and the rule that matters most is the last one: stop.

## What's here

- `index.html` is the whole page: one file, no server, nothing loaded from another site.
- `page/regles.txt`: the rules, in French, exactly as the AI gets them. The page shows the same text.
- `page/digest.json`: the posts read (their numbers and dates), and what each rule kept: one sentence for what the post says, one for why it passed. All of it was written by Claude from the posts, on December 27, 2026, then checked against them.
- `page/template.html` and `page/build.py` make the page; `page/images.swift` draws the two images.
- `trier/index.html` is a second page, still being tried: the same posts as a feed that pours. Say what's worth your time, and it gets sorted in front of you, each post going out with its reason, until the feed ends.
- `page/feed.json`: for that page, one line for what each post says, and for each answer, the number of the rule it fails and that rule in a few words. `page/trier.html` and `page/build_trier.py` make it; `page/bench.html` plays it hundreds of times, at fourteen screen sizes, with silly moves, and says what broke.

```bash
python3 page/build.py       # index.html, from digest.json: no dependency
python3 page/build_trier.py # trier/index.html, from feed.json and digest.json
swift page/images.swift     # images/, on a Mac
python3 -m http.server 8437 --bind 127.0.0.1 # then localhost:8437/page/bench.html
```

The build refuses what doesn't hold: a date that isn't the one written in the post's own number, more than five posts for a rule, a post kept that was never read, a sentence too long to be read at a glance, a post let go without a reason.

## What it isn't

A way to read X. It shows no post, only what a few of them say, each with a link to the original. It has no next page, and it isn't connected to X or to Anthropic, whose account it reads.

By Ulysse Gagné, built with [Claude Code](https://claude.com/product/claude-code).
