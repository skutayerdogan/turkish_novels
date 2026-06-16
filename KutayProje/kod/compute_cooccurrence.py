"""
compute_cooccurrence.py
Ask-i Memnu metninden OBJEKTIF kenar agirliklari uretir.

Yontem (CREFT makalesiyle uyumlu): metin ~512 karakterlik ardisik segmentlere
bolunur; her segmentte birlikte gecen karakter ciftleri icin co-occurrence
sayaci artirilir. Turkce cekim ekleri (Bihter'e, Bihteri ...) ad koku ile
yutulur. Ayrica her karakterin toplam anilma sayisi (mentions) olculur.
"""
import re
import json
import itertools
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TXT = str(ROOT / "kaynak_metinler/txt/Aski_Memnu.txt")
DATA = str(ROOT / "ciktilar/aski_memnu_crs_data.json")
SEG = 512

ALIASES = {
    "Adnan Bey": ["Adnan"],
    "Bihter": ["Bihter"],
    "Behlul": ["Behlul", "Behlu", "Behlul"],
    "Nihal": ["Nihal"],
    "Bulent": ["Bulend", "Bulent"],
    "Matmazel de Courton": ["Courton", "Matmazel", "Mademoiselle"],
    "Firdevs Hanim": ["Firdevs"],
    "Peyker": ["Peyker"],
    "Nihat Bey": ["Nihad", "Nihat"],
    "Besir": ["Besir"],
    "Sayeste": ["Sayeste"],
    "Sakire Hanim": ["Sakire"],
    "Cemile": ["Cemile"],
    "Nesrin": ["Nesrin"],
    "Suleyman Efendi": ["Suleyman"],
    "Katina": ["Katina"],
}

# Turkce karakterli gercek isim alternatiflerini ayrica ekle (regex icin)
EXTRA = {
    "Behlul": ["Behlûl", "Behlü", "Behlül"],  # Behlûl, Behlü...
    "Bulent": ["Bülend", "Bülent"],
    "Firdevs Hanim": ["Firdevs"],
    "Besir": ["Beşir"],
    "Sayeste": ["Şayeste"],
    "Sakire Hanim": ["Şakire"],
    "Suleyman Efendi": ["Süleyman"],
}
for k, v in EXTRA.items():
    ALIASES[k] = list(dict.fromkeys(ALIASES[k] + v))

PATTERNS = {
    name: re.compile(r"(?<!\w)(?:%s)\w*" % "|".join(re.escape(a) for a in al), re.IGNORECASE)
    for name, al in ALIASES.items()
}


def find_chars(seg):
    return {n for n, p in PATTERNS.items() if p.search(seg)}


def main():
    text = open(TXT, encoding="utf-8").read()
    mentions = {n: len(p.findall(text)) for n, p in PATTERNS.items()}

    cooc = {}
    n_seg = 0
    for i in range(0, len(text), SEG):
        chars = find_chars(text[i:i + SEG])
        n_seg += 1
        for a, b in itertools.combinations(sorted(chars), 2):
            cooc[(a, b)] = cooc.get((a, b), 0) + 1

    print("Segment sayisi:", n_seg)
    print("Mentions:")
    for n, c in sorted(mentions.items(), key=lambda x: -x[1]):
        print("  %-22s %d" % (n, c))
    print("En yuksek co-occurrence:")
    for (a, b), c in sorted(cooc.items(), key=lambda x: -x[1])[:15]:
        print("  %-18s -- %-18s %d" % (a, b, c))

    with open(str(ROOT / "ciktilar/cooccurrence_report.csv"), "w", encoding="utf-8") as f:
        f.write("character_1,character_2,cooccurrence\n")
        for (a, b), c in sorted(cooc.items(), key=lambda x: -x[1]):
            f.write("%s,%s,%d\n" % (a, b, c))

    data = json.load(open(DATA, encoding="utf-8"))
    # JSON adlari Turkce; eslestirme icin ascii->json ad haritasi
    name_map = {
        "Behlul": "Behlûl_PLACEHOLDER",
    }
    for c in data["characters"]:
        c["mentions"] = mentions.get(ascii_key(c["name"]), 0)
    for r in data["relationships"]:
        a = ascii_key(r["subject"]); b = ascii_key(r["object"])
        key = tuple(sorted([a, b]))
        r["weight"] = max(1, cooc.get(key, 0))
        r["weight_source"] = "cooccurrence_512char_segment"
    data["weight_method"] = "Kenar agirligi = ~%d karakterlik segmentlerde co-occurrence. Segment: %d" % (SEG, n_seg)
    with open(DATA, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print("guncellendi:", DATA, "+ cooccurrence_report.csv")


def ascii_key(turkish_name):
    """JSON'daki Turkce adi ALIASES anahtarina (ascii) cevirir."""
    table = str.maketrans("çğıöşüÇĞİÖŞÜûâî",
                          "cgiosuCGIOSUuai")
    return turkish_name.translate(table)


if __name__ == "__main__":
    main()
