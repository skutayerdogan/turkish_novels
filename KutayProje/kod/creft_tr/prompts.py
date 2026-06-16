"""CREFT (Chun et al., 2025) tabanli, HERHANGI bir Turk romani icin genel prompt'lar.
Romana ozel hicbir sey gomulu degildir; her sey metinden cikarilir."""

IMPLICIT_LIST = [
    "Catisma", "Ihanet", "Yasak ask", "Yardim", "Fedakarlik", "Bagimlilik",
    "Intikam", "Kirginlik", "Hoslanmama", "Endise", "Tek tarafli ask", "Tutku/Heves",
    "Ask", "Ozlem", "Ask-nefret", "Is birligi", "Pismanlik", "Somuru", "Yalan/Aldatma",
    "Guven", "Gozetme/Koruma", "Baski", "Komplo", "Temkin/Suphe", "Kiskanclik",
]

# 1) SPO / etkilesim cikarimi (parca bazli)
BASE_GRAPH = """Sen Turk edebiyatinda uzman bir analizcisin.
Asagidaki metin parcasini oku ve karakterler ARASINDAKI tum etkilesimleri cikar.
Diyalog disinda dolayli etkilesimleri de cikar: dusunceler, bakislar, dedikodu,
bir karakterin digerini etkileyen eylem/durumu.
KURAL: "subject" ve "object" SADECE kisi adi olmali (fiil/parantez/eylem YOK).
Adlari en yalin koke indir.

SADECE gecerli JSON dondur:
{{"interactions":[{{"subject":"Ad1","object":"Ad2","evidence":"Metinden kisa kanit"}}]}}

Metin parcasi:
{chunk}"""

# 2) Dugum birlestirme + ALIAS uretimi (genellestirme icin kritik)
MERGE_NODES = """Turkce metinlerde varlik cozumleme uzmanisin.
Asagida bir roman metninden cikarilan karakter adlari listesi var. Bazilari ayni
kisidir (lakap, unvan, yazim/eski imla farki, Turkce cekim ekleri).
- Turkce ekleri ayikla: "Bihter'e/Bihteri/Bihterin" -> "Bihter".
- Eski imla / yazim varyantlarini ayni kisiye topla (or. "Behlul" ve "Behlûl").
- Unvanlari (Bey, Hanim, Efendi, Pasa, Aga, Matmazel...) koruyabilirsin ama ayni
  kisinin unvanli/unvansiz halini birlestir.
- Iliskisel sozcukleri ("annesi", "babasi", "gelin") guvenle cozebiliyorsan asil
  ada eslestir, yoksa birak. Farkli kisileri ASLA birlestirme.

Her karakter icin asil ad + TUM yazim/lakap varyantlarini (aliases) ver.
Aliases listesi co-occurrence sayimi icin kullanilacaktir; metinde gecen gercek
yazim bicimlerini (eski imla dahil) eklemeye calis.

SADECE gecerli JSON:
{{"characters":[{{"primary_name":"Asil Ad","aliases":["varyant1","varyant2"]}}]}}

Ad listesi:
{names}"""

# 3) Ilgisiz karakterleri ele
FILTER = """Bir Turk romanindan cikarilan karakter adlarini doğruluyorsun.
Gecersizleri cikar: genel zamir/ortak ad ("biz","ev","adam","kadin","cocuk"),
cozulememis iliskisel adlar, fiil/eylem/yer iceren girdiler, iki kisinin birlesmis
hali. TUM gecerli insan karakter adlarini koru (ana karakteri atlamak kritik hatadir).

SADECE gecerli JSON:
{{"valid_characters":["Ad1","Ad2"]}}

Liste:
{names}"""

# 4) Iliski cikarimi: explicit + implicit (sabit liste)
RELATIONS = """CREFT cercevesine gore iliski cikarimi yapiyorsun.
Asagidaki her karakter cifti icin SU IKISINI ver:
- "explicit": acik sosyal bag (aile, romantik, arkadaslik, meslek/hiyerarsi).
  Ornek: "Es", "Baba-kiz", "Amca-yegen", "Murebbiye-ogrenci", "Hizmetkar-efendi".
- "implicit": SADECE su listeden TEK en anlamli duygu/dinamik:
  {implicit}

Kurallar: subject->object sirasini koru. Surekli/onemli iliskiyi sec, anlik olaylari
degil. Anlamli iliski yoksa "Bilgi yok" yaz.

SADECE gecerli JSON:
{{"relationships":[{{"subject":"Ad1","object":"Ad2","explicit":"...","implicit":"...","evidence":"kisa gerekce"}}]}}

Karakter ciftleri (metindeki birlikte gecme sayisiyla):
{pairs}"""

# 5) Rol + grup atama
ROLE_GROUP = """Karakter listesi ve iliskilere gore HER karaktere ata:
- "role": meslek ya da anlatidaki konum (yas terimi degil). Or. "Konagin efendisi", "Murebbiye".
- "group": ana aidiyet/aile birimi. Ayni hane/aile ayni grup adini paylasmali
  (Gephi'de ayni renge boyanacak). Or. "X Konagi", "Y Ailesi", "Hizmetkarlar".

SADECE gecerli JSON:
{{"character_details":[{{"character":"Ad","role":"...","group":"..."}}]}}

Karakterler:
{names}

Iliskiler:
{relationships}"""
