#!/usr/bin/env python3
"""Builds the Highlights section of the profile README: the card SVGs and the markup that shows them.

To change a card, edit PROJECTS or replace its image in previews/ (16:10, named after the repo,
.webp, .jpg or .png, about 560x350), then run:  python3 highlights/build.py
It replaces everything between the highlights:start / highlights:end comments in README.md and
all of cards/, so do not edit either by hand. Standard library only.
"""
import base64
import re
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent

# name (same as the repo and the preview file), language, description (*text* is italic), live site (or None)
PROJECTS = [
    ("haveiseenit", "JavaScript", "have i seen it (or should we watch it) - browse your Letterboxd watchlist, one film at a time.", "https://ritapatacas.github.io/haveiseenit/"),
    ("fiction-faith", "TypeScript", "a tarot card bible app", "https://ritapatacas.github.io/fiction-faith/"),
    ("pandora", "JavaScript", "a non-intellectual home enlightenment app", None),
    ("tumo-jslab", "HTML", "a js library with a very vanilla ide, with friendly errors and tutorial guides to learn by making a game", "https://ritapatacas.github.io/tumo-jslab/"),
    ("queen-skin", "TypeScript", "wiki skin", "https://ritapatacas.github.io/queen-skin/"),
    ("spotidal", "Python", "sync spotify playlists to tidal and download tracks", None),
    ("veender", "Python", "a video finder of your face - for when you have *been there*. python tool to detect a face in a video, locally or from youtube", None),
]

LANGUAGES = {"JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572A5", "HTML": "#e34c26"}

# GitHub's own (Primer) colours
THEMES = {
    "light": {"border": "#d1d9e0", "title": "#0969da", "text": "#59636e"},
    "dark": {"border": "#3d444d", "title": "#4493f8", "text": "#9198a1"},
}

REPO_ICON = "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"

# Every card has the same fixed size, in two designs:
#   narrow: name, thumbnail, description stacked (-> repo), then link and language below (-> site)
#   wide:   name and thumbnail on the left half (-> repo), description, link and language on the right (-> site)
# An image can only have one destination, hence the two images per card. Each image is as wide as its
# share of the column (README.md gives it a percentage), so the layout wraps where it should, and draws
# its part of the card at a fixed size inside, centred; the spare width goes around the cards.
# The layout is chosen by the width of the column: one column narrow, one column wide, two columns
# narrow, two columns wide.
# card width in px per layout: (columns, design). Layouts with the same design and width share files.
SIZES = {(1, "narrow"): 230, (1, "wide"): 350, (2, "narrow"): 194, (3, "narrow"): 194, (2, "wide"): 403}
GAP = 8  # least space between cards
SAFETY = 8  # spare width before a layout is used: the real column can be a little narrower
WINDOWS = range(320, 1281)  # the window widths the layouts are worked out for
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
# Embedded, because an SVG shown in a README cannot fetch fonts. Mona Sans (SIL OFL, see fonts/LICENSE) cut
# down to printable ASCII and renamed, which halves every card:
#   pyftsubset mona-sans-latin-400.woff2 --unicodes=U+0020-007E --layout-features=kern,liga --flavor=woff2
MONA_SANS = base64.b64encode((ROOT / "fonts" / "highlights-sans-400.woff2").read_bytes()).decode()
FONT_CHARS = {chr(c) for c in range(0x20, 0x7F)}
TITLE = 48  # height of the name row: margin, border, padding and the name


def column(window, scrollbar=True):
    """Width of the profile README column (measured on github.com). GitHub's breakpoints go by the window
    width, the column by the page width: a classic scrollbar takes 15px of it, an overlay one none."""
    page = window - 15 if scrollbar else window
    if window >= 1280:
        return min(846, page - 434)
    if window >= 1012:
        return page - 434
    if window >= 768:
        return page - 370
    return page - 82


ORDER = [(1, "narrow"), (1, "wide"), (2, "narrow"), (3, "narrow"), (2, "wide")]  # smallest to largest
# Below this window width the layouts are set by hand: (first window, layout). GitHub's column narrows
# again at 768px, when its sidebar appears, so one column wide comes back there.
FIXED = [(0, (1, "narrow")), (450, (1, "wide")), (550, (2, "narrow")), (768, (1, "wide"))]
FIXED_END = 861  # from here: the largest layout that fits


def fits(window):
    """The largest layout the column has room for at a window width."""
    width = column(window) - SAFETY
    best = ORDER[0]
    for columns, design in ORDER:
        if width >= columns * (SIZES[columns, design] + GAP):
            best = (columns, design)
    return best


def layout(window):
    """(columns, design) at a window width."""
    if window >= FIXED_END:  # the largest that also fits every wider window, so it never steps back
        return min((fits(wider) for wider in range(window, WINDOWS[-1] + 1)), key=ORDER.index)
    return [key for first, key in FIXED if window >= first][-1]


def lines(description, width):
    """Lines a description takes at a width in px (5.9px per character, on the generous side)."""
    return len(textwrap.wrap(description, int(width / 5.9)))


def most_lines(width):
    return max(lines(description, width) for _, _, description, _ in PROJECTS)


def narrow_heights(width):
    """(top, bottom, thumbnail) heights of a narrow card: the thumbnail is 16:10 of the card's inside."""
    image = round((width - 26) * 0.625)
    top = TITLE + image + 10 + most_lines(width - 26) * 18
    return top, 8 + 18 + 8 + 18 + 12 + 1 + 4, image  # bottom: link, language, padding, border, margin


def wide_heights(width):
    """(height, thumbnail) of a wide card: the thumbnail is 16:10 of the left half's inside, and the
    card is as tall as the taller of it and the text beside it."""
    image = round((width // 2 - 19) * 0.625)
    text = most_lines(width // 2 - 19) * 18 + 26 + 26
    return TITLE + max(image, text) + 12 + 1 + 4, image


def svg(height, css, content, font=True):
    """An SVG of any width holding HTML."""
    css = (
        (f"@font-face{{font-family:'Mona Sans VF';src:url(data:font/woff2;base64,{MONA_SANS}) format('woff2')}}" if font else "")
        + "*{box-sizing:border-box;margin:0;padding:0}"
        + f".card{{font-family:{FONT};overflow:hidden}}"
        + f"p{{font-family:'Mona Sans VF',{FONT};font-size:12px;line-height:18px}}"
        + "u{text-underline-offset:2px}.live{margin-top:8px}"
        + "footer{display:flex;align-items:center;gap:6px;margin-top:auto;padding-top:8px;font-size:13px;line-height:18px}"
        + "i{width:12px;height:12px;border-radius:6px}"
        + css
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="{height}">'
        '<foreignObject width="100%" height="100%"><div xmlns="http://www.w3.org/1999/xhtml">'
        f"<style>{css}</style>{content}</div></foreignObject></svg>\n"
    )


def thumbnail(name):
    for suffix, kind in ((".webp", "webp"), (".jpg", "jpeg"), (".png", "png")):
        path = ROOT / "previews" / (name + suffix)
        if path.exists():
            return f'<img alt="" src="data:image/{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"/>'
    raise SystemExit(f"missing preview image: previews/{name}.webp")


def common(c):
    return (
        f".card{{color:{c['text']};border:1px solid {c['border']}}}"
        f"h3 svg{{flex:none}}h3{{display:flex;align-items:center;gap:8px;height:20px;margin-bottom:10px;font-size:16px;"
        f"line-height:20px;white-space:nowrap;color:{c['title']}}}"
        f"img{{display:block;width:100%;object-fit:cover;object-position:center;"
        f"border:1px solid {c['border']};border-radius:4px}}"
    )


def title(name, c):
    return (
        f'<h3><svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="{c["text"]}">'
        f'<path d="{REPO_ICON}"/></svg>{escape(name)}</h3>'
    )


def text(description):
    """A description as HTML: escaped, with *text* in italics as on GitHub."""
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escape(description))


def extras(name, language, live):
    link = f'<p class="live">live at <u>{escape(name)}</u> ↗</p>' if live else ""
    return link + f'<footer><i style="background:{LANGUAGES[language]}"></i>{language}</footer>'


def narrow_top(name, description, theme, width):
    c = THEMES[theme]
    top, _, image = narrow_heights(width)
    css = common(c) + (
        f".card{{width:{width}px;height:{top - 4}px;margin:4px auto 0;padding:14px 12px 0;"
        f"border-bottom:0;border-radius:6px 6px 0 0}}img{{height:{image}px}}p{{margin-top:10px}}"
    )
    content = f'<div class="card">{title(name, c)}{thumbnail(name)}<p>{text(description)}</p></div>'
    return svg(top, css, content)


def narrow_bottom(name, language, theme, live, width):
    c = THEMES[theme]
    bottom = narrow_heights(width)[1]
    css = common(c) + (
        f".card{{width:{width}px;height:{bottom - 4}px;margin:0 auto;padding:0 12px 12px;"
        f"display:flex;flex-direction:column;border-top:0;border-radius:0 0 6px 6px}}"
    )
    return svg(bottom, css, f'<div class="card">{extras(name, language, live)}</div>')


def wide_left(name, theme, width):
    c = THEMES[theme]
    height, image = wide_heights(width)
    css = common(c) + (
        f".card{{width:{width // 2}px;height:{height - 8}px;margin:4px 0 0 auto;padding:14px 6px 0 12px;"
        f"border-right:0;border-radius:6px 0 0 6px}}img{{height:{image}px}}"
    )
    return svg(height, css, f'<div class="card">{title(name, c)}{thumbnail(name)}</div>', font=False)


def wide_right(name, language, description, theme, live, width):
    c = THEMES[theme]
    height = wide_heights(width)[0]
    css = common(c) + (
        f".card{{width:{width - width // 2}px;height:{height - 8}px;margin-top:4px;"
        f"padding:{TITLE - 5}px 12px 12px 6px;display:flex;flex-direction:column;"
        f"border-left:0;border-radius:0 6px 6px 0}}"
    )
    content = f'<div class="card"><p>{text(description)}</p>{extras(name, language, live)}</div>'
    return svg(height, css, content)


def picture(alt, *rules):
    """An image per theme. Each rule is (media query or None for the default, file, width);
    the first that matches wins, and a file of None shows nothing."""
    sources, fallback, fallback_width = "", "highlights/cards/empty.svg", "0"
    for media, stem, width in rules:
        light, dark = ((f"highlights/cards/{stem}-light.svg", f"highlights/cards/{stem}-dark.svg")
                       if stem else ("highlights/cards/empty.svg",) * 2)
        if media:
            sources += (f'<source media="{media} and (prefers-color-scheme: dark)" srcset="{dark}" width="{width}">'
                        f'<source media="{media}" srcset="{light}" width="{width}">')
        else:
            sources += f'<source media="(prefers-color-scheme: dark)" srcset="{dark}" width="{width}">'
            fallback, fallback_width = light, width
    return f'<picture>{sources}<img align="top" alt="{alt}" src="{fallback}" width="{fallback_width}"></picture>'


def media():
    """layout -> media query of the windows that use it."""
    runs = []
    for window in WINDOWS:
        if runs and runs[-1][2] == layout(window):
            runs[-1][1] = window
        else:
            runs.append([window, window, layout(window)])
    queries = {}
    for first, last, key in runs:
        parts = ([f"(min-width: {first}px)"] if first > WINDOWS[0] else []) + (
            [f"(max-width: {last + 0.9}px)"] if last < WINDOWS[-1] else [])  # no gap for fractional widths (zoom); .99 is rounded up by Chrome
        queries.setdefault(key, []).append(" and ".join(parts))
    return queries


def readme_block():
    # No tables (GitHub sizes them to their content). No spaces between links, so the widths add up.
    # Each row holds the pieces of every layout, in that layout's order; the others are empty there.
    # All in one paragraph, so the space between cards is the same everywhere (the cards' own margin).
    link = lambda href, image: f'<a href="{href}">{image}</a>'
    queries = media()

    def shown(pieces, default=False):
        """A piece shown in some layouts, pieces: layout -> (file, width in %); hidden in the others."""
        # hiding rules are only needed where the default shows the piece
        rules = [(query, *(pieces[key] if key in pieces else (None, "0")))
                 for key, found in queries.items() for query in found if default or key in pieces]
        return [*rules, (None, *pieces[1, "narrow"]) if default else (None, None, "0")]

    def file(name, key, part):
        return f"{name}-{key[1]}{SIZES[key]}-{part}"

    def piece(key, half=False):
        """Width in px of a card's image: the card and its margins (half of it for a wide card)."""
        return str((SIZES[key] + GAP) // (2 if half else 1))

    def filler(key):
        """An empty image put on both sides of a line of narrow cards: it keeps the line centred and makes
        the next line start below. Its width (a share of the column) is worked out for each run of window
        widths where the cards would not wrap on their own; returns "" where they always do."""
        count = key[0]
        size = SIZES[key] + GAP
        runs = []  # [first window, last window, least share, most share] of the two fillers together
        for window in WINDOWS:
            if layout(window) != key:
                continue
            low, high = column(window), column(window, scrollbar=False)
            spare = high - count * size
            # the next piece must not fit after the line: its leading filler (half) must not fit either
            least = 0.0 if spare + 2 < size else (spare + 2) / (1.5 * high)
            most = 1 - (count * size + 2) / low  # the fillers must fit beside the cards
            if runs and runs[-1][1] == window - 1 and max(runs[-1][2], least) < min(runs[-1][3], most):
                runs[-1][1:] = [window, max(runs[-1][2], least), min(runs[-1][3], most)]
            else:
                assert least < most, (key, window)
                runs.append([window, window, least, most])
        rules = []
        for first, last, least, most in runs:
            if least == 0:
                continue
            query = " and ".join(([f"(min-width: {first}px)"] if first > WINDOWS[0] else [])
                                 + ([f"(max-width: {last + 0.9}px)"] if last < WINDOWS[-1] else []))
            rules.append((query, "empty", f"{100 * (least + most) / 4:.2f}%"))
        return picture("", *rules, (None, None, "0")) if rules else ""

    def gap(key, pieces):
        """An empty image as wide as `pieces` cards, to complete a short last row so it lines up."""
        width = (SIZES[key] + GAP) * pieces
        return picture("", *shown({key: ("empty", str(width))})) if pieces else ""

    one_n, one_w, two_w = (1, "narrow"), (1, "wide"), (2, "wide")
    one, columns, wide = "", "", ""
    for name, _, _, live in PROJECTS:
        repo = f"https://github.com/ritapatacas/{name}"
        site = live or repo
        alt = f"live at {name}" if live else f"{name} language"
        # one column narrow: name, thumbnail and description, then link and language, card after card
        one += (link(repo, picture(f"{name} repository", *shown({one_n: (file(name, one_n, "top"), piece(one_n))}, True)))
                + link(site, picture(alt, *shown({one_n: (file(name, one_n, "bottom"), piece(one_n))}, True))))
        # wide: the left and right halves of each card; they wrap on their own
        wide += (link(repo, picture(f"{name} repository", *shown(
            {key: (file(name, key, "left"), piece(key, half=True)) for key in (one_w, two_w)})))
                 + link(site, picture(alt, *shown(
                     {key: (file(name, key, "right"), piece(key, half=True)) for key in (one_w, two_w)}))))
    # two and three columns narrow: the tops of a row, then its bottoms
    for count in (2, 3):
        key = (count, "narrow")
        for i in range(0, len(PROJECTS), count):
            row = PROJECTS[i:i + count]
            tops = bottoms = ""
            for name, _, _, live in row:
                repo = f"https://github.com/ritapatacas/{name}"
                alt = f"live at {name}" if live else f"{name} language"
                tops += link(repo, picture(f"{name} repository", *shown({key: (file(name, key, "top"), piece(key))})))
                bottoms += link(live or repo, picture(alt, *shown({key: (file(name, key, "bottom"), piece(key))})))
            side = filler(key)
            rest = gap(key, count - len(row))
            columns += side + tops + rest + side + side + bottoms + rest + side
    if len(PROJECTS) % 2:  # complete the last row of two wide cards
        wide += gap(two_w, 1)
    rows = [one, columns, wide]
    # One tag per line, for readable diffs. The line break goes inside the tag before (`<source ...\n><img`),
    # never between two tags, where it would be a space and move the cards.
    html = re.sub(r"><(?=a |picture|source|img)", "\n><", "".join(rows))
    return "\n<p align=\"center\">" + html + "</p>\n\n"


EMAIL = "rita.patacas@gmail.com"  # the address at the end of the README, drawn like the cards' links


def email(theme):
    """The e-mail address as an image, in the cards' link style (GitHub strips colour from README text)."""
    css = f"p{{font-size:14px;line-height:20px;text-align:right;color:{THEMES[theme]['text']}}}"
    return svg(24, css, f"<p><u>{escape(EMAIL)}</u></p>").replace('width="100%"', 'width="190"', 1)


def cards():
    """Every file of cards/, as name -> content."""
    files = {"empty-light.svg": '<svg xmlns="http://www.w3.org/2000/svg" width="0" height="0"/>\n'}
    files["empty-dark.svg"] = files["empty.svg"] = files["empty-light.svg"]
    files.update({f"email-{theme}.svg": email(theme) for theme in THEMES})
    for theme in THEMES:
        for name, language, description, live in PROJECTS:
            for design, width in set((design, width) for (_, design), width in SIZES.items()):
                stem = f"{name}-{design}{width}"
                if design == "narrow":
                    files[f"{stem}-top-{theme}.svg"] = narrow_top(name, description, theme, width)
                    files[f"{stem}-bottom-{theme}.svg"] = narrow_bottom(name, language, theme, live, width)
                else:
                    files[f"{stem}-left-{theme}.svg"] = wide_left(name, theme, width)
                    files[f"{stem}-right-{theme}.svg"] = wide_right(name, language, description, theme, live, width)
    return files


def main():
    for project in PROJECTS:
        if missing := set("".join(project[:3])) - FONT_CHARS:
            raise SystemExit(f"{project[0]}: {''.join(sorted(missing))} not in the font, see MONA_SANS")
    # build everything before touching any file, so a mistake leaves the old cards in place
    readme = ROOT.parent / "README.md"
    text = readme.read_text()
    start, end = "<!-- highlights:start -->\n", "<!-- highlights:end -->"
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise SystemExit("README.md needs one highlights:start line followed by one highlights:end comment")
    files = cards()
    block = readme_block()

    out = ROOT / "cards"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        if old.name not in files:
            old.unlink()
    for name, content in files.items():
        (out / name).write_text(content)
    readme.write_text(text.split(start)[0] + start + block + end + text.split(end)[1])


if __name__ == "__main__":
    main()
