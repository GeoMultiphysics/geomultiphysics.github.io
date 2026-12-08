r"""Write the MathML of every formula on the pages. Needs pandoc (https://pandoc.org).

Formulas are kept in the HTML as LaTeX, in a data-tex attribute:

    display   <div class="eq" id="eq-3" data-no="3" data-tex="\frac{a}{b} = c"></div>
    inline    <span class="m" data-tex="\phi_f"></span>

After adding or changing a data-tex, run

    python tools/make_math.py              (all pages in the site folder)
    python tools/make_math.py theory.html  (one page)

The script asks pandoc to turn each formula into MathML and writes it inside the element
(for a display formula also its number, taken from data-no). The pages stay plain HTML:
browsers draw MathML themselves, no script or web font is loaded.

A display formula that is too wide for a phone can carry a second layout with more line
breaks in  data-tex-narrow="..."  ; it is shown below 900px and data-tex above.

Inside the attribute write  &amp;  for &  and  &lt;  for <  ; do not use a double quote.
Use \text{...} for a word in a subscript and \boldsymbol{...} for a vector.
"""
import glob
import html
import os
import re
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ELEMENT = re.compile(r'(<(div|span)\b[^>]*\bdata-tex="([^"]*)"[^>]*>)(.*?)(</\2>)', re.S)
NARROW = re.compile(r'\bdata-tex-narrow="([^"]*)"')
MATH = re.compile(r"<math\b[^>]*>(.*?)</math>", re.S)


def to_mathml(formulas):
    """formulas: list of (tex, is_display). Returns one <math> string per formula."""
    parts = []
    for k, (tex, display) in enumerate(formulas):
        tex = tex.strip()
        parts.append("EQMARK%d\n\n%s" % (k, "$$%s$$" % tex if display else "$%s$" % tex))
    try:
        run = subprocess.run(["pandoc", "-f", "markdown", "-t", "html", "--mathml", "--wrap=none"],
                             input="\n\n".join(parts).encode("utf-8"), capture_output=True)
    except FileNotFoundError:
        sys.exit("pandoc was not found. Install it from https://pandoc.org and run this again.")
    if run.returncode:
        sys.exit(run.stderr.decode("utf-8", "replace"))
    out = run.stdout.decode("utf-8")
    result = []
    for k, (tex, display) in enumerate(formulas):
        start = out.find("EQMARK%d<" % k)
        end = out.find("EQMARK%d<" % (k + 1)) if k + 1 < len(formulas) else len(out)
        found = MATH.search(out, start, end) if start >= 0 else None
        if not found:
            sys.exit("pandoc could not read this formula:\n  %s" % tex)
        body = found.group(1)
        body = re.sub(r"<annotation\b.*?</annotation>", "", body, flags=re.S)
        body = re.sub(r"</?semantics>", "", body)
        if display:   # rows of a multi-line formula keep full-size fractions
            body = body.replace("<mtable", '<mtable displaystyle="true"')
        result.append('<math display="block">%s</math>' % body if display else "<math>%s</math>" % body)
    return result


def process(path):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    found = list(ELEMENT.finditer(text))
    if not found:
        return 0
    formulas, narrow_at = [], {}
    for k, m in enumerate(found):
        formulas.append((html.unescape(m.group(3)), m.group(2) == "div"))
        narrow = NARROW.search(m.group(1))
        if narrow:
            narrow_at[k] = len(formulas)
            formulas.append((html.unescape(narrow.group(1)), True))
    mathml = to_mathml(formulas)
    wide = [math for k, math in enumerate(mathml) if k not in narrow_at.values()]
    pieces, pos = [], 0
    for k, (m, math) in enumerate(zip(found, wide)):
        if k in narrow_at:   # two layouts of one formula; the stylesheet shows one of them
            math = (math.replace("<math ", '<math class="eq-wide" ', 1)
                    + mathml[narrow_at[k]].replace("<math ", '<math class="eq-narrow" ', 1))
        number = re.search(r'\bdata-no="([^"]*)"', m.group(1))
        inner = math + ('<span class="eq-no">(%s)</span>' % number.group(1) if number else "")
        pieces += [text[pos:m.start()], m.group(1), inner, m.group(5)]
        pos = m.end()
    pieces.append(text[pos:])
    new = "".join(pieces)
    if new != text:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    return len(found)


def main():
    pages = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "*.html")))
    for page in pages:
        if not os.path.isabs(page) and not os.path.exists(page):
            page = os.path.join(ROOT, page)
        n = process(page)
        if n:
            print("%s: %d formulas" % (os.path.basename(page), n))


if __name__ == "__main__":
    main()
