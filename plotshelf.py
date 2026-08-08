"""plotshelf -- save a final plot once, find it later.

    from plotshelf import save_plot
    save_plot(fig, name="accuracy vs training size", note="...", tags="accuracy, baseline")

Each plot gets its own folder under ./plots, holding every file for that one
plot:

    plots/accuracy_vs_training_size/accuracy_vs_training_size.pdf
                                   /accuracy_vs_training_size.png
                                   /accuracy_vs_training_size.json

Same name twice overwrites that folder; use a different name to keep both.
Pass html=True to also (re)build plots/gallery.html.
"""
from pathlib import Path
import datetime, html as _html, inspect, json, re

__all__ = ["save_plot", "gallery", "help"]

_HELP = """\
plotshelf -- save a final plot once, find it later.

  save_plot(fig, *, name, note="", tags="", source=None,
            dir="plots", pdf=True, png=True, html=False) -> Path
      fig     matplotlib Figure                        required
      name    title; names the folder and the files    required, keyword-only
      note    one line: dataset, cuts, sample size     optional
      tags    "accuracy, baseline", or a list          optional
      source  script that made it                      auto-detected
      dir     where the plot folders live              "plots"
      pdf     vector master, the one for slides        True
      png     dpi=200 raster copy                      True
      html    also rebuild <dir>/gallery.html          False
      Returns plots/<name>/, holding <name>.pdf, <name>.png and <name>.json.

  gallery(dir="plots") -> Path
      Build <dir>/gallery.html from the folders on disk. Open it and type in
      the filter box: it matches name, note, tags and source all at once.

  help()
      This.

  from plotshelf import save_plot
  save_plot(fig, name="Accuracy vs training set size",
            note="held-out test set, 5 seeds averaged", tags="accuracy, baseline")

Same name overwrites that plot's folder; use a different name to keep both.
Per-argument detail: help(plotshelf.save_plot).  python -m plotshelf prints this.
"""


def help():   # ponytail: shadows the builtin inside this module only; nothing here calls it
    """Print the plotshelf cheatsheet."""
    print(_HELP)


def _slug(name):
    """'Accuracy vs. training-set size' -> 'accuracy_vs_training_set_size'."""
    s = re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", name.lower())).strip("_")
    return s or "plot"   # a name of pure punctuation would give files called ".pdf"


def _tags(tags):
    """Accept 'a, b' or ('a','b') -> ['a','b']."""
    if isinstance(tags, str):
        tags = tags.split(",")
    return [t.strip() for t in tags if t.strip()]


def save_plot(fig, *, name, note="", tags="", source=None, dir="plots",
              pdf=True, png=True, html=False):
    """Save `fig` into its own folder under ./plots. Returns that folder.

    fig    : matplotlib Figure
    name   : required. Human title; also names the folder and the files in it.
    note   : one line -- dataset, cuts, sample size, what it shows
    tags   : "accuracy, baseline"  (or a list)
    source : script that made it; auto-detected from the caller if omitted
    pdf    : write the vector master (default on -- this is the one for slides)
    png    : write a raster copy at dpi=200 (default on)
    html   : also rebuild <dir>/gallery.html (default off)
    """
    if not (pdf or png):
        raise ValueError("pdf=False and png=False would save no plot at all")

    if source is None:
        f = inspect.stack()[1].filename
        source = "notebook" if f.startswith("<") or "ipykernel" in f else Path(f).name

    stem = _slug(name)
    d = Path(dir) / stem                 # one folder per plot, named after the plot
    d.mkdir(parents=True, exist_ok=True)

    if pdf:
        fig.savefig(d / f"{stem}.pdf", bbox_inches="tight")           # vector master
    if png:
        fig.savefig(d / f"{stem}.png", dpi=200, bbox_inches="tight")  # preview
    (d / f"{stem}.json").write_text(json.dumps({
        "name": name,
        "note": note,
        "tags": _tags(tags),
        "source": str(source),
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
    }, indent=2))

    if html:
        gallery(dir)
    return d


_CARD = """<div class=c data-s="{search}">
 <a href="{href}">{thumb}</a>
 <h3>{name}</h3><p>{note}</p>
 <div class=m>{date} &middot; {source}{tags}</div></div>"""

_DEFAULTS = {"name": "", "note": "", "tags": [], "source": "", "date": ""}


def gallery(dir="plots"):
    """Rebuild <dir>/gallery.html from the per-plot folders. Returns its path."""
    root = Path(dir)
    root.mkdir(parents=True, exist_ok=True)
    metas = []
    for j in root.glob("*/*.json"):
        stem = j.parent.name
        have = {x: (j.parent / f"{stem}.{x}").exists() for x in ("pdf", "png")}
        if not any(have.values()):       # folder whose plot files were deleted
            continue
        try:                             # one bad sidecar must not kill the rebuild
            metas.append((stem, have, {**_DEFAULTS, "name": stem} | json.loads(j.read_text())))
        except (ValueError, TypeError):
            continue
    metas.sort(key=lambda t: t[2]["date"], reverse=True)

    e = _html.escape
    cards = "\n".join(
        _CARD.format(
            href=e(f"{stem}/{stem}." + ("pdf" if have["pdf"] else "png")),
            thumb=f'<img src="{e(stem)}/{e(stem)}.png">' if have["png"] else "<div class=np>PDF</div>",
            name=e(m["name"]), note=e(m["note"]),
            date=e(m["date"][:10]), source=e(m["source"]),
            tags="".join(f" <b>#{e(t)}</b>" for t in m["tags"]),
            search=e(" ".join([stem, m["name"], m["note"], m["source"], *m["tags"]]).lower()),
        )
        for stem, have, m in metas
    )
    out = root / "gallery.html"
    out.write_text(f"""<!doctype html><meta charset=utf-8><title>plots</title><style>
body{{font:15px/1.4 -apple-system,sans-serif;margin:2rem;max-width:1500px}}
#q{{width:100%;padding:.6rem;font-size:17px;margin:1rem 0 1.5rem}}
#g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:1.5rem}}
.c img{{width:100%;border:1px solid #ddd;background:#fff}}
.np{{border:1px solid #ddd;padding:3rem 0;text-align:center;color:#888}}
.c h3{{margin:.5rem 0 .2rem;font-size:15px}} .c p{{margin:.2rem 0;color:#333}}
.m{{color:#888;font-size:12.5px}} b{{color:#06c;font-weight:600}}
</style><h1>plots <span class=m>({len(metas)})</span></h1>
<input id=q autofocus placeholder="filter by name, note, tag, source...">
<div id=g>{cards}</div><script>
q.oninput=()=>{{let v=q.value.toLowerCase();
for(let c of document.querySelectorAll('.c'))c.hidden=!c.dataset.s.includes(v)}}
</script>""")
    return out


if __name__ == "__main__":
    import sys
    if "--test" not in sys.argv:
        help(); sys.exit()

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, tempfile, os

    os.chdir(tempfile.mkdtemp())
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1]); ax.set_xlabel("training set size"); ax.set_ylabel("accuracy")

    try:
        save_plot(fig, "Accuracy")                      # name must be keyword
    except TypeError:
        pass
    else:
        raise AssertionError("name must be a required keyword argument")

    save_plot(fig, name="Accuracy vs. training-set size", note="v1", tags="accuracy, baseline")
    d = save_plot(fig, name="accuracy vs training set size", note="v2", tags="accuracy")

    assert d == Path("plots/accuracy_vs_training_set_size"), d
    assert sorted(x.name for x in d.iterdir()) == [
        "accuracy_vs_training_set_size.json", "accuracy_vs_training_set_size.pdf",
        "accuracy_vs_training_set_size.png"], "one folder per plot, named after the plot"
    assert len(list(Path("plots").iterdir())) == 1, "same name should overwrite, not duplicate"
    assert not Path("plots/gallery.html").exists(), "html must be off by default"
    assert json.loads((d / f"{d.name}.json").read_text())["note"] == "v2", "sidecar stale"
    assert json.loads((d / f"{d.name}.json").read_text())["source"] == "plotshelf.py"

    p = save_plot(fig, name="pdf only", png=False)
    assert sorted(x.suffix for x in p.iterdir()) == [".json", ".pdf"], "png=False still wrote a png"
    try:
        save_plot(fig, name="nothing", pdf=False, png=False)
    except ValueError:
        pass
    else:
        raise AssertionError("pdf=False png=False must be refused")

    assert _slug("???") == "plot", "punctuation-only name must not give files called '.pdf'"
    (Path("plots/accuracy_vs_training_set_size/junk.json")).write_text("{oops")  # truncated sidecar
    g = gallery()
    assert "#accuracy" in g.read_text(), "tag missing from gallery"
    assert "pdf only" in g.read_text(), "png-less plot missing from gallery"

    for n in __all__:                      # cheatsheet must not drift from the API
        assert n + "(" in _HELP, f"{n}() missing from help()"
    print("ok ->", g.resolve())
