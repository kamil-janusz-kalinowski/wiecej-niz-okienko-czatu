"""Wersje językowe prezentacji.

Źródłem jest polski index.html. Skrypt wyciąga z niego teksty (węzły HTML,
atrybuty, napisy w JavaScripcie) i składa en/index.html ze słownika
tools/en/*.json: "teksty" to {tekst polski: tekst angielski} (oba w surowej
postaci z pliku, całe węzły i całe napisy JS), "kod" to lista
[stary, nowy, ile razy] dokładnych podmian w kodzie (format liczb, fragmenty
szablonów HTML w JS).

  python tools/i18n.py extract   # lista tekstów -> tools/teksty.json
  python tools/i18n.py build     # en/index.html + raport braków
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
TOOLS = ROOT / "tools"

TEXT_ATTRS = {"aria-label", "title", "alt", "placeholder", "data-notes"}
HUMAN = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]")
POLISH = re.compile(r"[ĄĆĘŁŃÓŚŹŻąćęłńóśźż]")


def js_strings(code, base):
    """Zwraca (start, end, quote) dla statycznych fragmentów napisów w JS."""
    out, i, n = [], 0, len(code)
    stack = []  # głębokość nawiasów { w ${ } szablonów
    prev_sig = ""
    while i < n:
        c = code[i]
        if c == "/" and code.startswith("//", i):
            j = code.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and code.startswith("/*", i):
            j = code.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "/" and (prev_sig == "" or prev_sig in "(,=:[!&|?{};+-*%<>~^"):
            # literał wyrażenia regularnego
            j, cls = i + 1, False
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == "[":
                    cls = True
                elif code[j] == "]":
                    cls = False
                elif code[j] == "/" and not cls:
                    break
                elif code[j] == "\n":
                    break
                j += 1
            i = j + 1
            while i < n and code[i].isalpha():
                i += 1
            prev_sig = "x"
            continue
        if c in "'\"":
            j = i + 1
            while j < n and code[j] != c:
                j += 2 if code[j] == "\\" else 1
            out.append((base + i + 1, base + j, c))
            i = j + 1
            prev_sig = "x"
            continue
        if c == "`" or (c == "}" and stack and stack[-1] == 0):
            if c == "}":
                stack.pop()
            j = i + 1
            start = j
            while j < n:
                if code[j] == "\\":
                    j += 2
                    continue
                if code[j] == "`":
                    out.append((base + start, base + j, "`"))
                    i = j + 1
                    break
                if code.startswith("${", j):
                    out.append((base + start, base + j, "`"))
                    stack.append(0)
                    i = j + 2
                    break
                j += 1
            else:
                i = n
            prev_sig = "x" if code[i - 1] == "`" else "("
            continue
        if c == "{" and stack:
            stack[-1] += 1
        elif c == "}" and stack:
            stack[-1] -= 1
        if not c.isspace():
            prev_sig = c if not (c.isalnum() or c in "_$") else "x"
            # słowa kluczowe po których może stać regex
            if prev_sig == "x":
                m = re.match(r"[A-Za-z_$][\w$]*", code[i:])
                if m:
                    if m.group(0) in ("return", "typeof", "case", "in", "of"):
                        prev_sig = "("
                    i += len(m.group(0))
                    continue
        i += 1
    return out


def segments(s, all_js=False):
    """Lista (start, end, rodzaj, quote) wszystkich tekstów do tłumaczenia.

    all_js=True (przy budowaniu) bierze każdy napis w JS: tłumaczy się tylko
    ten, który jest w słowniku, więc identyfikatory zostają nietknięte."""
    segs = []
    pos = 0
    for m in re.finditer(r"(?s)<(script|style)\b[^>]*>(.*?)</\1>", s):
        segs += html_segments(s, pos, m.start())
        if m.group(1) == "script":
            for a, b, q in js_strings(m.group(2), m.start(2)):
                segs.append((a, b, "js", q))
        pos = m.end()
    segs += html_segments(s, pos, len(s))
    keep = []
    for a, b, kind, q in segs:
        t = s[a:b]
        if not HUMAN.search(t) or "base64," in t:
            continue
        if kind == "js" and not all_js and not (POLISH.search(t) or re.search(r"[a-zA-Z]{2,} [a-zA-Z]{2,}", t) or t.strip() in JS_WORDS):
            continue
        keep.append((a, b, kind, q))
    return keep


# pojedyncze słowa w JS, które trafiają na ekran (uzupełniane ręcznie)
JS_WORDS = set()


def html_segments(s, a, b):
    out = []
    chunk = s[a:b]
    for m in re.finditer(r"<[^>]*>|[^<]+", chunk):
        tok = m.group(0)
        off = a + m.start()
        if tok.startswith("<"):
            if tok.startswith("<!--"):
                continue
            for am in re.finditer(r'\s([a-zA-Z-]+)=("([^"]*)"|\'([^\']*)\')', tok):
                name = am.group(1)
                if name in TEXT_ATTRS or (name.startswith("data-") and POLISH.search(am.group(2))):
                    g = 3 if am.group(3) is not None else 4
                    out.append((off + am.start(g), off + am.end(g), "attr", am.group(2)[0]))
        else:
            lead = len(tok) - len(tok.lstrip())
            core = tok.strip()
            if core:
                out.append((off + lead, off + lead + len(core), "text", ""))
    return out


def load():
    return SRC.read_text(encoding="utf-8")


def extract():
    s = load()
    seen, rows = {}, []
    for a, b, kind, q in segments(s):
        t = s[a:b]
        if t in seen:
            continue
        seen[t] = 1
        rows.append({"pl": t, "kind": kind, "q": q})
    (TOOLS / "teksty.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(rows), "tekstów,", sum(len(r["pl"]) for r in rows), "znaków")


def check_quote(en, kind, q, pl):
    if kind == "js" and q in "'\"`":
        bad = re.search(r"(?<!\\)" + re.escape(q), en)
        if bad:
            raise SystemExit(f"Nieescapowany {q} w tłumaczeniu: {en[:80]!r}")
        if q == "`" and "${" in en:
            raise SystemExit(f"${{ w szablonie: {en[:80]!r}")
    if kind == "attr" and q in en:
        raise SystemExit(f"Cudzysłów {q} w atrybucie: {en[:80]!r}")


def build():
    s = load()
    tr, code = {}, []
    for f in sorted((TOOLS / "en").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for k, v in d.get("teksty", {}).items():
            if k in tr and tr[k] != v:
                raise SystemExit(f"Dwa tłumaczenia dla {k[:60]!r} ({f.name})")
            tr[k] = v
        code += d.get("kod", [])
    missing = []
    used = set()
    segs = segments(s, all_js=True)
    for a, b, kind, q in sorted(segs, reverse=True):
        t = s[a:b]
        if t in tr:
            en = tr[t]
            check_quote(en, kind, q, t)
            s = s[:a] + en + s[b:]
            used.add(t)
        elif POLISH.search(t):
            missing.append(t)
    unused = [k for k in tr if k not in used]
    for old, new, *cnt in POST_EN + [tuple(c) for c in code]:
        want = cnt[0] if cnt else 1
        if s.count(old) != want:
            raise SystemExit(f"Poprawka kodu: {old[:70]!r} występuje {s.count(old)} razy, oczekiwano {want}")
        s = s.replace(old, new)
    out = ROOT / "en" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(s, encoding="utf-8")
    left = sorted(set(re.findall(r"[^<>\"'`]*[ąćęłńśźżĄĆĘŁŃŚŹŻ][^<>\"'`]*", s)))
    print("zapisano", out.relative_to(ROOT))
    print("brak tłumaczenia:", len(set(missing)))
    for t in sorted(set(missing))[:40]:
        print("  -", t[:100])
    print("nieużyte wpisy słownika:", len(unused))
    for t in unused[:40]:
        print("  ?", t[:100])
    print("polskie znaki zostały w", len(left), "miejscach")
    for t in left[:40]:
        print("  ~", t.strip()[:100])


# zmiany w kodzie wersji angielskiej, które nie są tłumaczeniem tekstu
POST_EN = [
    ('<html lang="pl">', '<html lang="en">'),
    ('src="media/', 'src="../media/'),
    ('href="en/" hreflang="en" lang="en"', 'href="../" hreflang="pl" lang="pl"'),
    ('>EN</a>', '>PL</a>'),
]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"extract": extract, "build": build}[sys.argv[1]]()
