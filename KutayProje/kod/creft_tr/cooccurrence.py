"""Genel co-occurrence: LLM'in verdigi karakter + alias'larindan otomatik calisir.
Turkce ekleri \\w* ile, eski imla/yazim varyantlarini ise 'folding' ile yakalar.
Romana ozel elle alias yazmaya gerek YOKTUR."""
import re
import itertools

# Unvan/baglac gibi ayirt edici olmayan sozcukler (token olarak kullanilmaz)
STOP = {
    "bey", "hanim", "efendi", "pasa", "aga", "hatun", "kalfa", "matmazel",
    "madam", "mosyo", "mister", "de", "la", "el", "bin", "binti",
}

_FOLD = str.maketrans("çğıöşüâîûêôîÇĞİÖŞÜÂÎÛ", "cgiosuaiueoiCGIOSUAIU")


def fold(s):
    return s.translate(_FOLD).lower()


def _tokens_for(character):
    """Bir karakter icin aranacak ayirt edici, foldlanmis token'lar."""
    nm = character.get("name") or character.get("primary_name") or ""
    raw = [nm] + list(character.get("aliases", []))
    toks = set()
    for r in raw:
        for w in re.split(r"[\s'’\-]+", r):
            fw = fold(w).strip()
            if len(fw) >= 3 and fw not in STOP:
                toks.add(fw)
    return toks


def compute(text, characters, segment=512):
    """Donus: (cooc: {(adA,adB):n}, mentions: {ad:n}) — adlar primary_name."""
    folded = fold(text)
    patterns = {}
    for c in characters:
        nm = c.get("name") or c.get("primary_name")
        toks = _tokens_for(c)
        if not toks or not nm:
            continue
        alt = "|".join(re.escape(t) for t in sorted(toks, key=len, reverse=True))
        patterns[nm] = re.compile(r"(?<![a-z0-9])(?:%s)[a-z0-9]*" % alt)

    mentions = {name: len(p.findall(folded)) for name, p in patterns.items()}

    cooc = {}
    for i in range(0, len(folded), segment):
        seg = folded[i:i + segment]
        present = [name for name, p in patterns.items() if p.search(seg)]
        for a, b in itertools.combinations(sorted(present), 2):
            cooc[(a, b)] = cooc.get((a, b), 0) + 1

    return cooc, mentions
