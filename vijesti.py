import os
import re
import sys
import time
import json
import html as htmllib
import urllib.request
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta

MAX_PO_IZVORU = 10
MAX_BEZ_DATUMA = 8
IZLAZ = "vijesti.html"
ARHIVA = "vijesti_arhiva.json"
ZADRZI_DANA = 7
if "--izlaz" in sys.argv:
    IZLAZ = sys.argv[sys.argv.index("--izlaz") + 1]

STRANICA = r"""<!doctype html>
<html lang="hr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Mostar vijesti</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,500;8..60,700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#EDF0EE; --paper:#F9FAF9; --ink:#11211D; --muted:#566762; --line:#D3DBD8;
  --accent:#0B6E66; --accent-ink:#FFFFFF; --amber:#B8750A; --amber-tint:#FBF1DC;
  --serif:"Source Serif 4",Georgia,"Times New Roman",serif;
  --sans:"Public Sans",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  color-scheme:light;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){ --bg:#0E1715; --paper:#131F1C; --ink:#E6EEEB; --muted:#8FA39D; --line:#243632;
    --accent:#4FC3B6; --accent-ink:#06201C; --amber:#E0A33A; --amber-tint:#2A2312; color-scheme:dark; }
}
:root[data-theme="dark"]{ --bg:#0E1715; --paper:#131F1C; --ink:#E6EEEB; --muted:#8FA39D; --line:#243632;
  --accent:#4FC3B6; --accent-ink:#06201C; --amber:#E0A33A; --amber-tint:#2A2312; color-scheme:dark; }
*{box-sizing:border-box}
html{background:var(--bg)}
body{margin:0;font-family:var(--sans);color:var(--ink);background:var(--bg);line-height:1.5}
.wrap{max-width:760px;margin:0 auto;padding:2.5rem 1.25rem 4rem}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:1rem}
header h1{font-family:var(--serif);font-weight:700;font-size:clamp(2rem,6vw,2.75rem);line-height:1.1;margin:0 0 .35rem;letter-spacing:-.01em}
.status{color:var(--muted);font-size:.9rem;margin:0}
.controls{display:flex;flex-wrap:wrap;gap:.75rem;margin:1.5rem 0 .5rem;align-items:center}
.search{flex:1 1 220px;min-width:0}
.search input{width:100%;font:inherit;padding:.6rem .85rem;border:1px solid var(--line);border-radius:8px;background:var(--paper);color:var(--ink)}
.search input::placeholder{color:var(--muted)}
.chips{display:flex;gap:.4rem;flex-wrap:wrap}
.chip{font:inherit;font-size:.9rem;padding:.5rem .85rem;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer}
.chip[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.chip .n{opacity:.7;margin-left:.3rem}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.day{margin-top:2.25rem}
.day h2{font-family:var(--serif);font-size:1.15rem;font-weight:700;margin:0 0 .25rem;padding-bottom:.5rem;border-bottom:1px solid var(--line)}
.note{color:var(--muted);font-size:.85rem;margin:.5rem 0 0}
.item{display:grid;grid-template-columns:3.6rem 1fr;gap:.25rem .75rem;padding:.95rem 0 .95rem .75rem;border-bottom:1px solid var(--line);border-left:3px solid transparent}
.item.small{border-left-color:var(--amber);background:linear-gradient(90deg,var(--amber-tint),transparent 70%)}
.time{font-size:.85rem;color:var(--muted);font-variant-numeric:tabular-nums;padding-top:.25rem}
.title{font-family:var(--serif);font-weight:500;font-size:1.15rem;line-height:1.3;color:var(--ink);text-decoration:none;display:block}
.title:hover{color:var(--accent);text-decoration:underline;text-underline-offset:3px}
.title:visited{color:var(--muted)}
.meta{display:flex;flex-wrap:wrap;gap:.2rem .75rem;margin-top:.3rem;font-size:.82rem;color:var(--muted)}
.badge{color:var(--amber);font-weight:600}
#empty{margin-top:2.5rem;color:var(--muted)}
details{margin-top:3rem;color:var(--muted);font-size:.9rem}
summary{cursor:pointer}
details ul{margin:.75rem 0 0;padding-left:1.1rem;word-break:break-word}
@media (max-width:520px){
  .item{grid-template-columns:1fr}
  .time{padding-top:0}
}
</style>
<script>try{var t=localStorage.getItem("tema");if(t)document.documentElement.dataset.theme=t}catch(e){}</script>
</head>
<body>
<div class="wrap">
  <header>
    <div class="top">
      <h1>Mostar vijesti</h1>
      <button class="chip" id="theme" type="button" aria-label="Promijeni svijetli ili tamni prikaz"></button>
    </div>
    <p class="status" id="status"></p>
  </header>
  <div class="controls">
    <div class="search"><input id="q" type="search" placeholder="Traži po naslovu ili izvoru" aria-label="Traži vijesti"></div>
    <div class="chips" id="chips" role="group" aria-label="Prikaz izvora"></div>
  </div>
  <main id="list"></main>
  <p id="empty" hidden>Nema vijesti za ovaj prikaz. Obrišite pretragu ili izaberite „Svi izvori“.</p>
  <details id="errors" hidden>
    <summary id="errors-title"></summary>
    <ul id="errors-list"></ul>
    <p>Ove izvore možete ukloniti iz datoteke feeds.txt ili ispraviti njihovu adresu.</p>
  </details>
</div>
<script>
const DATA = __PODACI__;
const $ = s => document.querySelector(s);
let filter = "svi", query = "";

function el(tag, cls, text){
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
const fmtTime = iso => new Date(iso).toLocaleTimeString("hr-HR", {hour:"2-digit", minute:"2-digit"});
const dayKey = d => d.getFullYear() + "-" + d.getMonth() + "-" + d.getDate();
function dayLabel(d){
  const today = new Date(), y = new Date();
  y.setDate(today.getDate() - 1);
  if (dayKey(d) === dayKey(today)) return "Danas";
  if (dayKey(d) === dayKey(y)) return "Jučer";
  const t = d.toLocaleDateString("hr-HR", {weekday:"long", day:"numeric", month:"long"});
  return t.charAt(0).toUpperCase() + t.slice(1);
}
function match(it){
  if (filter === "mali" && it.k !== "mali") return false;
  if (filter === "veliki" && it.k !== "veliki") return false;
  if (query && !(it.n + " " + it.s).toLowerCase().includes(query)) return false;
  return true;
}
function itemNode(it, withTime){
  const row = el("article", "item" + (it.k === "mali" ? " small" : ""));
  row.appendChild(el("div", "time", withTime ? fmtTime(it.t) : ""));
  const body = el("div", "body");
  const a = el("a", "title", it.n);
  a.href = it.l; a.target = "_blank"; a.rel = "noopener";
  body.appendChild(a);
  const meta = el("div", "meta");
  meta.appendChild(el("span", "src", it.s));
  if (it.k === "mali") meta.appendChild(el("span", "badge", "★ Mali izvor"));
  body.appendChild(meta);
  row.appendChild(body);
  return row;
}
function render(){
  const root = $("#list");
  root.replaceChildren();
  const dated = DATA.items.filter(i => i.t && match(i)).sort((a, b) => new Date(b.t) - new Date(a.t));
  const undated = DATA.items.filter(i => !i.t && match(i));
  let last = null, section = null;
  for (const it of dated){
    const d = new Date(it.t), k = dayKey(d);
    if (k !== last){
      section = el("section", "day");
      section.appendChild(el("h2", null, dayLabel(d)));
      root.appendChild(section);
      last = k;
    }
    section.appendChild(itemNode(it, true));
  }
  if (undated.length){
    const s = el("section", "day");
    s.appendChild(el("h2", null, "Bez datuma"));
    s.appendChild(el("p", "note", "Naslovi s portala koji nemaju RSS, redoslijed kao na njihovoj naslovnici."));
    undated.forEach(it => s.appendChild(itemNode(it, false)));
    root.appendChild(s);
  }
  $("#empty").hidden = dated.length + undated.length > 0;
}
function buildChips(){
  const count = f => DATA.items.filter(i => f === "svi" || i.k === f).length;
  const defs = [["svi", "Svi izvori"], ["mali", "★ Mali izvori"], ["veliki", "Veliki portali"]];
  const box = $("#chips");
  box.replaceChildren();
  for (const [key, label] of defs){
    const b = el("button", "chip", label);
    b.type = "button";
    b.setAttribute("aria-pressed", String(filter === key));
    b.appendChild(el("span", "n", String(count(key))));
    b.addEventListener("click", () => { filter = key; buildChips(); render(); });
    box.appendChild(b);
  }
}
const gen = new Date(DATA.generated);
$("#status").textContent = "Osvježeno u " + fmtTime(DATA.generated) + ", " +
  DATA.items.length + " vijesti iz zadnjih " + DATA.dana + " dana, " + DATA.izvora + " izvora radi";
$("#q").addEventListener("input", e => { query = e.target.value.trim().toLowerCase(); render(); });
if (DATA.errors.length){
  $("#errors").hidden = false;
  $("#errors-title").textContent = "Izvori koji nisu radili (" + DATA.errors.length + ")";
  DATA.errors.forEach(t => $("#errors-list").appendChild(el("li", null, t)));
}
function currentTheme(){
  return document.documentElement.dataset.theme ||
    (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}
function applyTheme(t){
  document.documentElement.dataset.theme = t;
  $("#theme").textContent = t === "dark" ? "Svijetli prikaz" : "Tamni prikaz";
}
applyTheme(currentTheme());
$("#theme").addEventListener("click", () => {
  const n = currentTheme() === "dark" ? "light" : "dark";
  applyTheme(n);
  try { localStorage.setItem("tema", n); } catch (e) {}
});
buildChips();
render();
setInterval(() => { if (!query) location.reload(); }, 5 * 60 * 1000);
</script>
</body>
</html>
"""


def ucitaj(putanja="feeds.txt"):
    izvori, kljucne = [], []
    with open(putanja, encoding="utf-8") as f:
        for red in f:
            red = red.strip()
            if not red:
                continue
            if red.upper().startswith("#KLJUCNE:"):
                kljucne = [k.strip().lower() for k in red.split(":", 1)[1].split(",") if k.strip()]
                continue
            if red.startswith("#"):
                continue
            if "|" in red:
                tip, url = [x.strip() for x in red.split("|", 1)]
            else:
                tip, url = "SVE", red
            izvori.append((tip.upper(), url))
    return izvori, kljucne


def preuzmi(url, pokusaja=1):
    zadnja = None
    for _ in range(pokusaja):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()
        except Exception as e:
            zadnja = e
    raise zadnja


def je_feed(sadrzaj):
    try:
        root = ET.fromstring(sadrzaj)
    except ET.ParseError:
        return None
    tag = root.tag.lower()
    if tag.endswith("rss") or tag.endswith("feed") or tag.endswith("rdf"):
        return root
    return None


def feed_iz_stranice(url, sadrzaj):
    html = sadrzaj.decode("utf-8", errors="replace")
    kandidati = []
    for tag in re.findall(r"<link[^>]+>", html, flags=re.I):
        if re.search(r"application/(rss|atom)\+xml", tag, re.I):
            m = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
            if m and "comment" not in m.group(1).lower():
                kandidati.append(urljoin(url, m.group(1)))
    base = url.rstrip("/")
    kandidati += [base + "/feed", base + "/rss", base + "/rss.xml"]
    for k in kandidati:
        try:
            root = je_feed(preuzmi(k))
            if root is not None:
                return root
        except Exception:
            continue
    return None


def naslovi_sa_stranice(url, sadrzaj):
    """Rezervni nacin: izvuci duge linkove (naslove vijesti) sa naslovnice."""
    html = sadrzaj.decode("utf-8", errors="replace")
    domena = urlparse(url).netloc.lower().replace("www.", "")
    vidjeno, rez = set(), []
    for href, unutra in re.findall(r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, flags=re.I | re.S):
        tekst = htmllib.unescape(re.sub(r"<[^>]+>", " ", unutra))
        tekst = re.sub(r"\s+", " ", tekst).strip()
        if len(tekst) < 30 or len(tekst.split()) < 4:
            continue
        link = urljoin(url, href)
        p = urlparse(link)
        if not p.netloc.lower().replace("www.", "").endswith(domena):
            continue
        if link in vidjeno or p.path in ("", "/"):
            continue
        vidjeno.add(link)
        rez.append((None, tekst, link, ""))
    return rez


def datum(tekst):
    try:
        d = parsedate_to_datetime(tekst)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        try:
            d = datetime.fromisoformat(tekst.replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except Exception:
            return None


def stavke(root):
    rez = []
    for item in root.iter("item"):
        rez.append((
            datum(item.findtext("pubDate", "") or item.findtext("{http://purl.org/dc/elements/1.1/}date", "")),
            htmllib.unescape((item.findtext("title") or "").strip()),
            (item.findtext("link") or "").strip(),
            item.findtext("description") or "",
        ))
    ns = "{http://www.w3.org/2005/Atom}"
    for e in root.iter(ns + "entry"):
        link = e.find(ns + "link")
        rez.append((
            datum(e.findtext(ns + "updated", "")),
            htmllib.unescape((e.findtext(ns + "title") or "").strip()),
            link.get("href") if link is not None else "",
            e.findtext(ns + "summary") or "",
        ))
    return rez


def dohvati(url):
    sadrzaj = preuzmi(url, pokusaja=2)
    root = je_feed(sadrzaj)
    if root is None:
        root = feed_iz_stranice(url, sadrzaj)
    if root is not None:
        return stavke(root), "rss"
    lista = naslovi_sa_stranice(url, sadrzaj)
    if not lista:
        raise ValueError("nema RSS-a ni naslova na stranici (vjerovatno JavaScript stranica)")
    return lista, "html"


def ucitaj_arhivu():
    try:
        with open(ARHIVA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def osvjezi():
    sad = datetime.now(timezone.utc)
    granica = sad - timedelta(days=ZADRZI_DANA)
    izvori, kljucne = ucitaj()
    nove, greske, radilo = [], [], 0
    for tip, url in izvori:
        ime = urlparse(url).netloc.replace("www.", "") or url
        kat = "mali" if tip == "MALI" else "veliki"
        try:
            lista, nacin = dohvati(url)
        except Exception as e:
            greske.append(f"{url}: {e}")
            continue
        if tip == "VELIKI" and kljucne:
            lista = [x for x in lista if any(k in (x[1] + " " + x[3]).lower() for k in kljucne)]
        radilo += 1
        f = sad.isoformat()
        if nacin == "rss":
            datirane = sorted([x for x in lista if x[0]], key=lambda x: x[0], reverse=True)
            bez = [x for x in lista if not x[0]]
            for d, n, l, _ in datirane[:MAX_PO_IZVORU]:
                nove.append({"t": d.astimezone(timezone.utc).isoformat(), "n": n, "l": l, "s": ime, "k": kat, "f": f})
            for d, n, l, _ in bez[:MAX_BEZ_DATUMA]:
                nove.append({"t": None, "n": n, "l": l, "s": ime, "k": kat, "f": f})
        else:
            for _, n, l, _ in lista[:MAX_BEZ_DATUMA]:
                nove.append({"t": None, "n": n, "l": l, "s": ime, "k": kat, "f": f})

    arhiva = {(i["l"] or i["n"]): i for i in ucitaj_arhivu()}
    for i in nove:
        kljuc = i["l"] or i["n"]
        if kljuc in arhiva:
            i["f"] = arhiva[kljuc].get("f", i["f"])  # zadrzi prvi put vidjeno
        arhiva[kljuc] = i

    zadrzano = []
    for i in arhiva.values():
        try:
            ref = datetime.fromisoformat(i.get("t") or i["f"])
        except Exception:
            continue
        if ref >= granica:
            zadrzano.append(i)
    obrisano = len(arhiva) - len(zadrzano)

    with open(ARHIVA, "w", encoding="utf-8") as fh:
        json.dump(zadrzano, fh, ensure_ascii=False)

    podaci = {
        "generated": sad.isoformat(),
        "izvora": radilo,
        "dana": ZADRZI_DANA,
        "items": zadrzano,
        "errors": greske,
    }
    js = json.dumps(podaci, ensure_ascii=False).replace("</", "<\\/")
    mapa = os.path.dirname(IZLAZ)
    if mapa:
        os.makedirs(mapa, exist_ok=True)
    with open(IZLAZ, "w", encoding="utf-8") as fh:
        fh.write(STRANICA.replace("__PODACI__", js))
    print(f"[{sad:%d.%m. %H:%M} UTC] {len(zadrzano)} vijesti u arhivi, {len(nove)} preuzeto, "
          f"{obrisano} starijih od {ZADRZI_DANA} dana obrisano, {len(greske)} izvora nije radilo.", flush=True)


def main():
    if "--petlja" in sys.argv:
        k = sys.argv.index("--petlja")
        minute = int(sys.argv[k + 1]) if len(sys.argv) > k + 1 else 30
        while True:
            try:
                osvjezi()
            except Exception as e:
                print("Greska u ciklusu:", e, flush=True)
            print(f"Sljedece osvjezavanje za {minute} min.", flush=True)
            time.sleep(minute * 60)
    else:
        osvjezi()


main()
