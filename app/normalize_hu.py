"""Magyar szövegelőkészítés TTS-hez: számok, dátumok, rövidítések, mértékegységek,
mondatokra bontás. A cél: a modell csak olyan szöveget kapjon, amit helyesen ki tud ejteni."""
import re

try:
    from num2words import num2words
except Exception:  # pragma: no cover
    num2words = None

LETTERS = "A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű"
LOWER = "a-záéíóöőúüű"
UPPER = "A-ZÁÉÍÓÖŐÚÜŰ"
MONTHS = ["január", "február", "március", "április", "május", "június", "július",
          "augusztus", "szeptember", "október", "november", "december"]
MONTH_RE = "|".join(MONTHS)

ABBR = {
    "pl": "például", "stb": "és így tovább", "kb": "körülbelül", "ún": "úgynevezett",
    "ill": "illetve", "ld": "lásd", "vö": "vesd össze", "dr": "doktor", "prof": "professzor",
    "id": "idősebb", "ifj": "ifjabb", "özv": "özvegy", "ca": "körülbelül", "cca": "körülbelül",
    "kft": "korlátolt felelősségű társaság", "zrt": "zártkörűen működő részvénytársaság",
    "nyrt": "nyilvánosan működő részvénytársaság", "bt": "betéti társaság",
    "ker": "kerület", "tel": "telefon", "sz": "szám", "hrsz": "helyrajzi szám",
    "fszt": "földszint", "em": "emelet", "db": "darab", "min": "minimum", "max": "maximum",
    "évf": "évfolyam", "old": "oldal", "kb": "körülbelül", "ui": "ugyanis", "ill": "illetve",
    "u": "utca", "ul": "utca", "krt": "körút", "tér": "tér", "hu": "hu", "ált": "általában",
    "nov": "november", "dec": "december", "jan": "január", "febr": "február", "szept": "szeptember",
    "okt": "október",
}
# Mondathatár-védelem: ezek után a pont nem mondatvég
SPLIT_PROTECT = set(ABBR) | {"vm", "kk", "mr", "mrs", "st", "no", "nr"}

UNITS = {
    "km/h": "kilométer per óra", "m/s": "méter per másodperc", "km": "kilométer", "cm": "centiméter",
    "mm": "milliméter", "m": "méter", "kg": "kilogramm", "dkg": "dekagramm", "mg": "milligramm",
    "g": "gramm", "dl": "deciliter", "ml": "milliliter", "l": "liter", "kWh": "kilowattóra",
    "kW": "kilowatt", "MW": "megawatt", "W": "watt", "MHz": "megahertz", "GHz": "gigahertz",
    "kHz": "kilohertz", "Hz": "hertz", "TB": "terabájt", "GB": "gigabájt", "MB": "megabájt",
    "KB": "kilobájt", "kB": "kilobájt", "Ft": "forint", "HUF": "forint", "EUR": "euró",
    "USD": "dollár", "GBP": "font", "°C": "Celsius-fok", "°": "fok", "V": "volt", "A": "amper",
    "t": "tonna", "ha": "hektár", "perc": "perc", "db": "darab", "mp": "másodperc", "óra": "óra",
}
UNIT_RE = "|".join(sorted((re.escape(u) for u in UNITS), key=len, reverse=True))
CURRENCY_SYM = {"€": "euró", "$": "dollár", "£": "font"}

SUFFIXES = ["én", "án", "ig", "tól", "től", "ra", "re", "nak", "nek", "val", "vel", "as", "es", "os", "ös",
            "ban", "ben", "ba", "be", "hoz", "hez", "höz", "kor", "ként", "ért", "ről", "ról", "ből", "ból",
            "ik", "ai", "ei", "ot", "et", "at", "öt", "ta", "te", "e", "a", "i", "t"]
SUFFIX_RE = "|".join(sorted(SUFFIXES, key=len, reverse=True))
DENOM = {1: "tized", 2: "század", 3: "ezred", 4: "tízezred", 5: "százezred", 6: "milliomod"}
SMALL_ADJ = {1: "egyes", 2: "kettes", 3: "hármas", 4: "négyes", 5: "ötös", 6: "hatos", 7: "hetes",
             8: "nyolcas", 9: "kilences", 10: "tízes", 20: "húszas", 100: "százas"}

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF️‍]")
URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.I)
MAIL_RE = re.compile(r"\S+@\S+\.\S+")


def _card(n: int) -> str:
    if num2words is None:
        return str(n)
    try:
        return num2words(n, lang="hu")
    except Exception:
        return " ".join(str(n))


def _ord(n: int) -> str:
    if num2words is None:
        return str(n) + "."
    try:
        return num2words(n, lang="hu", to="ordinal")
    except Exception:
        return _card(n)


def _digits(s: str) -> str:
    names = ["nulla", "egy", "kettő", "három", "négy", "öt", "hat", "hét", "nyolc", "kilenc"]
    return " ".join(names[int(c)] for c in s if c.isdigit())


def _attr(words: str) -> str:
    """Főnév előtt: kettő -> két (tizenkettő -> tizenkét)."""
    if words.endswith("kettő"):
        return words[:-5] + "két"
    return words


def number_words(numstr: str, attributive: bool = False) -> str:
    s = numstr.replace(" ", "").replace(" ", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    if "," in s:
        ip, fp = s.split(",", 1)
        if not fp.isdigit() or not ip.isdigit():
            return _digits(s)
        if len(fp) <= 6:
            frac = _card(int(fp)) if fp.strip("0") else _digits(fp)
            if fp.startswith("0") and fp.strip("0"):
                frac = _digits(fp)
            return f"{_card(int(ip))} egész {frac} {DENOM[len(fp)]}"
        return f"{_card(int(ip))} egész vessző {_digits(fp)}"
    if not s.isdigit():
        return numstr
    if len(s) > 15 or (len(s) > 1 and s.startswith("0")):
        return _digits(s)
    w = _card(int(s))
    return _attr(w) if attributive else w


def day_possessive(d: int) -> str:
    if d == 1:
        return "elseje"
    o = _ord(d)
    if o.endswith("ik"):
        base = o[:-2]
        vowels = [c for c in base if c in "aáeéiíoóöőuúüű"]
        back = vowels and vowels[-1] in "aáoóuú"
        return base + ("ika" if back else "ike")
    return o


def _roman(s: str):
    vals = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    total = 0
    prev = 0
    for ch in reversed(s):
        v = vals.get(ch)
        if v is None:
            return None
        total += -v if v < prev else v
        prev = max(prev, v)
    if 0 < total < 400:
        return total
    return None


def _followed_by_word(m: "re.Match") -> bool:
    return re.match(rf"\s*[{LETTERS}]", m.string[m.end():m.end() + 3]) is not None


def apply_dictionary(text: str, dictionary: dict) -> str:
    for k in sorted(dictionary, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", lambda _m, v=dictionary[k]: v, text, flags=re.I)
    return text


def parse_dictionary(raw: str) -> dict:
    d = {}
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if k:
            d[k] = v
    return d


def clean_text(t: str) -> str:
    t = t.replace("\r", "")
    t = URL_RE.sub(" ", t)
    t = MAIL_RE.sub(" ", t)
    t = EMOJI_RE.sub("", t)
    t = re.sub(r"[*_`~#^|<>{}\[\]\\]", " ", t)
    t = t.replace("„", "").replace("”", "").replace("“", "").replace("«", "").replace("»", "")
    t = t.replace('"', "").replace("’", "'").replace("‘", "'")
    t = t.replace("…", "...")
    t = re.sub(r"\s[–—-]\s", ", ", t)
    t = t.replace("—", ", ").replace("&", " és ").replace("@", " kukac ")
    t = re.sub(r"\s*\+\s*(?=\d)", " plusz ", t)
    t = re.sub(r"\s*=\s*", " egyenlő ", t)
    t = re.sub(r"(?<=[{0}]{{2}})/(?=[{0}]{{2}})".format(LETTERS), " per ", t)
    return t


def normalize_sentence(text: str, dictionary: dict | None = None) -> str:
    t = clean_text(text)
    if dictionary:
        t = apply_dictionary(t, dictionary)

    # rövidítések (pont nélkül és ponttal)
    t = re.sub(rf"(?<![{LETTERS}])([{LETTERS}]{{1,6}})\.(?=\s|$|,)",
               lambda m: ABBR[m.group(1).lower()] + ("." if m.end() == len(m.string) else "")
               if m.group(1).lower() in ABBR and m.group(1).lower() not in ("hu",) else m.group(0), t)

    # dátumok: 2024. január 5.  /  2024.01.05.  /  2024-01-05  (+ toldalék: 5-én, 5-ig)
    def day_sfx(d, suf):
        if not suf:
            return day_possessive(d)
        suf = suf.lower()
        if suf in ("én", "án"):
            return _ord(d) + suf
        return day_possessive(d) + suf

    def date_iso(m):
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{_card(y)} {MONTHS[mo - 1]} {day_sfx(d, m.group(4))}"
        return m.group(0)
    t = re.sub(rf"\b(\d{{4}})[.\-/]\s?(\d{{1,2}})[.\-/]\s?(\d{{1,2}})\.?(?:-([{LOWER}]{{1,5}}))?(?!\d)", date_iso, t)
    t = re.sub(rf"\b(\d{{4}})\.\s*({MONTH_RE})\s+(\d{{1,2}})\.?(?:-([{LOWER}]{{1,5}}))?(?!\d)",
               lambda m: f"{_card(int(m.group(1)))} {m.group(2)} {day_sfx(int(m.group(3)), m.group(4))}", t, flags=re.I)
    t = re.sub(rf"\b({MONTH_RE})\s+(\d{{1,2}})\.?(?:-([{LOWER}]{{1,5}}))?(?![\d:])(?!\s*(?:{UNIT_RE})\b)",
               lambda m: f"{m.group(1)} {day_sfx(int(m.group(2)), m.group(3))}", t, flags=re.I)
    t = re.sub(rf"\b(\d{{4}})\.\s*({MONTH_RE})\b", lambda m: f"{_card(int(m.group(1)))} {m.group(2)}", t, flags=re.I)

    # negatív számok (a tartomány 5-10 marad)
    t = re.sub(r"(?<![\w])-(?=\d)", "mínusz ", t)

    # időpont 14:30
    def time_(m):
        h, mi = int(m.group(1)), int(m.group(2))
        if h > 24 or mi > 59:
            return m.group(0)
        s = f"{_attr(_card(h))} óra"
        if mi:
            s += f" {_attr(_card(mi))} perc"
        return s + (m.group(3) or "")
    t = re.sub(rf"\b(\d{{1,2}}):(\d{{2}})(?::\d{{2}})?(?:-([{LOWER}]{{1,5}}))?\b", time_, t)

    # százalék, pénznem szimbólum előtte
    t = re.sub(rf"(\d+(?:[ .]\d{{3}})*(?:,\d+)?)\s?%(?:-([{LOWER}]{{1,5}}))?",
               lambda m: number_words(m.group(1), True) + " százalék" + (m.group(2) or ""), t)
    t = re.sub(r"([€$£])\s?(\d+(?:[ .]\d{3})*(?:,\d+)?)",
               lambda m: number_words(m.group(2), True) + " " + CURRENCY_SYM[m.group(1)], t)
    t = re.sub(r"(\d)\s?([€$£])", lambda m: m.group(1) + " " + CURRENCY_SYM[m.group(2)], t)

    # szám + mértékegység
    def unit(m):
        return number_words(m.group(1), True) + " " + UNITS[m.group(2)]
    t = re.sub(rf"(?<![\w,.])(\d+(?:[ .]\d{{3}})*(?:,\d+)?)\s?({UNIT_RE})(?![{LETTERS}\d])", unit, t)

    # római sorszám: XIX. század
    def roman(m):
        v = _roman(m.group(1))
        return _ord(v) if v and len(m.group(1)) > 1 or (v and m.group(1) in "VX") else m.group(0)
    t = re.sub(rf"\b([IVXLC]{{1,7}})\.(?=\s+[{LOWER}])", roman, t)

    # toldalékos számok: 5-én, 10-ig, 3-as
    def suffixed(m):
        n, suf = int(m.group(1)), m.group(2).lower()
        if suf in ("én", "án"):
            return _ord(n) + suf
        if suf in ("as", "es", "os", "ös") and n in SMALL_ADJ:
            return SMALL_ADJ[n]
        return _card(n) + suf
    t = re.sub(rf"\b(\d{{1,9}})-({SUFFIX_RE})\b", suffixed, t)

    # sorszám: 5. helyezett (évszám marad tőszám)
    def ordinal(m):
        n = int(m.group(1))
        if len(m.group(1)) == 4 and 1000 <= n <= 2999:
            return _card(n)
        return _ord(n)
    t = re.sub(rf"(?<![\d,.])(\d{{1,6}})\.(?=\s+[{LOWER}])", ordinal, t)

    # sima számok (ezres tagolással, tizedessel)
    def card(m):
        return number_words(m.group(0), _followed_by_word(m))
    t = re.sub(r"\d+(?:[  ]\d{3}(?!\d))+(?:,\d+)?|\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:,\d+)?", card, t)

    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    if text.lstrip()[:1].isdigit() and t[:1].islower():
        t = t[:1].upper() + t[1:]
    return t


def split_sentences(line: str) -> list:
    parts, start = [], 0
    for m in re.finditer(r'([.!?]+["”»)\]]*|\.\.\.)\s+', line):
        end = m.end(1)
        chunk = line[start:end]
        nxt = line[m.end():m.end() + 1]
        punct = m.group(1)
        if nxt and nxt.islower():
            continue
        if punct.startswith("."):
            w = re.search(rf"([{LETTERS}0-9]+)\.+[\"”»)\]]*$", chunk)
            if w:
                word = w.group(1)
                if word.lower() in SPLIT_PROTECT:
                    continue
                if len(word) <= 2 and word[0].isupper() and word.isalpha():
                    continue  # névkezdőbetű: Kiss J. Péter
                if word.isdigit() and not nxt.islower() and len(word) <= 2 and nxt.isupper():
                    pass
        parts.append(chunk.strip())
        start = m.end()
    rest = line[start:].strip()
    if rest:
        parts.append(rest)
    return [p for p in parts if p]


def _split_long(orig: str, limit: int) -> list:
    if len(orig) <= limit:
        return [orig]
    pieces = re.split(r"(?<=[,;:])\s+", orig)
    out, cur = [], ""
    for p in pieces:
        if len(p) > limit:
            if cur:
                out.append(cur)
                cur = ""
            words, w_cur = p.split(" "), ""
            for w in words:
                if len(w_cur) + len(w) + 1 > limit and w_cur:
                    out.append(w_cur)
                    w_cur = w
                else:
                    w_cur = (w_cur + " " + w).strip()
            if w_cur:
                out.append(w_cur)
            continue
        if cur and len(cur) + len(p) + 1 > limit:
            out.append(cur)
            cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur:
        out.append(cur)
    return out


def build_units(text: str, max_chars: int, normalize: bool = True, dictionary: dict | None = None,
                join_lines: bool = False, pause_sentence: int = 250, pause_para: int = 700,
                pause_part: int = 120) -> list:
    """Visszaad: [{orig, tts, pause_after}] listát (egy elem = egy szintetizálandó darab)."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if join_lines:
        text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    raw_lines = text.split("\n")
    units = []
    para_break_before = False
    for ln in raw_lines:
        ln = ln.strip()
        if not ln:
            if units:
                para_break_before = True
            continue
        if para_break_before and units:
            units[-1]["pause_after"] = pause_para
        para_break_before = False
        sents = split_sentences(ln)
        line_units = []
        for s in sents:
            n = normalize_sentence(s, dictionary) if normalize else (apply_dictionary(clean_text(s), dictionary or {}) if dictionary else clean_text(s))
            if not re.search(rf"[{LETTERS}0-9]", n):
                continue
            if len(n) > max_chars:
                ratio = len(n) / max(1, len(s))
                parts = _split_long(s, max(20, int(max_chars / ratio * 0.92)))
            else:
                parts = [s]
            for i, p in enumerate(parts):
                pn = n if len(parts) == 1 else (normalize_sentence(p, dictionary) if normalize else clean_text(p))
                if not re.search(rf"[{LETTERS}0-9]", pn):
                    continue
                last = i == len(parts) - 1
                line_units.append({"orig": p, "tts": pn, "pause_after": pause_sentence if last else pause_part,
                                   "_sentence_end": last})
        # nagyon rövid darabok összevonása a következővel
        merged, i = [], 0
        while i < len(line_units):
            u = line_units[i]
            if (len(u["tts"]) < 22 and i + 1 < len(line_units)
                    and len(u["tts"]) + len(line_units[i + 1]["tts"]) + 1 <= max_chars):
                v = line_units[i + 1]
                u = {"orig": u["orig"] + " " + v["orig"], "tts": u["tts"] + " " + v["tts"],
                     "pause_after": v["pause_after"], "_sentence_end": v["_sentence_end"]}
                line_units[i + 1] = u
                i += 1
                continue
            merged.append(u)
            i += 1
        if merged:
            merged[-1]["pause_after"] = pause_sentence
        units.extend(merged)
    if units:
        units[-1]["pause_after"] = 0
    for u in units:
        u.pop("_sentence_end", None)
    return units
