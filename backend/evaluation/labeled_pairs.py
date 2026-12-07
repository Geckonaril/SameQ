"""Etiketlenmiş sentetik soru çiftleri.

Gerçek sınav içerikleri burada YOKTUR; hepsi geliştirme için yazılmış sentetik
örneklerdir. Her çift bir kategori ve beklenen etiket taşır:

- "repeat": aynı sorunun tekrarı (eşleşme olarak gösterilmeli)
- "different": farklı soru (eşleşme olarak gösterilmemeli)
- "review": bilinçli olarak sınırda (ör. aynı kök, farklı şıklar); P/R hesabına
  girmez, ayrı testlerde davranışı doğrulanır.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Q:
    stem: str
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class LabeledPair:
    category: str
    label: str
    a: Q
    b: Q


BASE = [
    Q(
        "Bir kitapçı, elindeki 120 kitabın önce %25'ini, sonra kalan kitapların 1/3'ünü satıyor. "
        "Buna göre kitapçının elinde kaç kitap kalmıştır?",
        ("40", "50", "60", "70", "80"),
    ),
    Q(
        "Türkçede bazı sözcükler ek aldığında ikinci hecedeki dar ünlü düşer. "
        "Aşağıdaki cümlelerin hangisinde bu ses olayına uğramış bir sözcük vardır?",
        (
            "Akşam olunca bütün kuşlar yuvalarına döndü.",
            "Oğlunun başarısıyla gurur duyuyordu.",
            "Bahçedeki ağaçların hepsi meyve vermişti.",
            "Yağmur yüzünden maç ertelendi.",
            "Köydeki evlerin çoğu taştan yapılmıştı.",
        ),
    ),
    Q(
        "Fotosentez sırasında bitkiler havadan karbondioksit alır ve ışık enerjisini kullanarak "
        "besin üretir. Bu süreçte açığa çıkan gaz aşağıdakilerden hangisidir?",
        ("Azot", "Oksijen", "Hidrojen", "Karbonmonoksit", "Metan"),
    ),
    Q(
        "Osmanlı Devleti'nde merkezi otoriteyi güçlendirmek amacıyla 1826 yılında Yeniçeri Ocağı "
        "kaldırılmıştır. Bu gelişmenin doğrudan sonuçlarından biri aşağıdakilerden hangisidir?",
        (
            "Asakir-i Mansure-i Muhammediye ordusunun kurulması",
            "Tımar sisteminin yeniden canlandırılması",
            "Divan-ı Hümayun'un yetkilerinin artırılması",
            "Kapitülasyonların genişletilmesi",
            "Lale Devri'nin başlaması",
        ),
    ),
    Q(
        "Kenar uzunluğu 6 cm olan bir karenin alanı, kısa kenarı 4 cm olan bir dikdörtgenin "
        "alanına eşittir. Bu dikdörtgenin çevresi kaç cm'dir?",
        ("18", "20", "24", "26", "30"),
    ),
    Q(
        "Yazar, romanında bireyin toplum karşısındaki yalnızlığını, kahramanın iç sesine yer "
        "vererek anlatmıştır. Bu parçada sözü edilen anlatım tekniği aşağıdakilerden hangisidir?",
        ("Bilinç akışı", "Leitmotiv", "Geriye dönüş", "Diyalog", "Montaj"),
    ),
]


def _ws(q: Q) -> Q:
    return Q(q.stem.replace(" ", "  ").replace(". ", ".\n\n"), tuple(o + "  " for o in q.options))


def _punct(q: Q) -> Q:
    s = q.stem.replace(", ", " , ").replace("?", " ?").replace("Buna göre", "Buna göre,")
    return Q(s, q.options)


def _typo(q: Q) -> Q:
    words = q.stem.split(" ")
    i = len(words) // 2
    w = words[i]
    if len(w) > 3:
        words[i] = w[:1] + w[2] + w[1] + w[3:]  # iki harfin yeri değişmiş
    return Q(" ".join(words), q.options)


def _reorder(q: Q) -> Q:
    return Q(q.stem, tuple(reversed(q.options)))


def _line_break(q: Q) -> Q:
    words = q.stem.split(" ")
    return Q("\n".join(" ".join(words[i : i + 7]) for i in range(0, len(words), 7)), q.options)


def build_pairs() -> list[LabeledPair]:
    pairs: list[LabeledPair] = []
    for q in BASE:
        pairs += [
            LabeledPair("1_birebir", "repeat", q, q),
            LabeledPair("2_bosluk_satir", "repeat", q, _ws(q)),
            LabeledPair("2_bosluk_satir", "repeat", q, _line_break(q)),
            LabeledPair("3_noktalama", "repeat", q, _punct(q)),
            LabeledPair("4_yazim_hatasi", "repeat", q, _typo(q)),
            LabeledPair("5_sik_sirasi", "repeat", q, _reorder(q)),
            LabeledPair("6_ayni_kok_farkli_sik", "review", q, Q(q.stem, ("Birinci", "İkinci", "Üçüncü", "Dördüncü", "Beşinci"))),
        ]

    # 7. Yalnızca sayısal değerleri farklı
    pairs += [
        LabeledPair("7_sayi_farki", "different", Q("25 + 30 = ?"), Q("25 + 35 = ?")),
        LabeledPair("7_sayi_farki", "different", BASE[0], Q(BASE[0].stem.replace("120", "150"), BASE[0].options)),
        LabeledPair(
            "7_sayi_farki",
            "different",
            BASE[4],
            Q(BASE[4].stem.replace("6 cm", "8 cm"), BASE[4].options),
        ),
        LabeledPair("7_sayi_farki", "different", BASE[3], Q(BASE[3].stem.replace("1826", "1839"), BASE[3].options)),
    ]
    # 8. Aynı konu, farklı soru
    pairs += [
        LabeledPair(
            "8_ayni_konu",
            "different",
            BASE[2],
            Q(
                "Bitkilerde fotosentez hızını etkileyen faktörler arasında aşağıdakilerden hangisi yer almaz?",
                ("Işık şiddeti", "Sıcaklık", "Karbondioksit miktarı", "Toprağın rengi", "Su miktarı"),
            ),
        ),
        LabeledPair(
            "8_ayni_konu",
            "different",
            BASE[1],
            Q(
                "Aşağıdaki cümlelerin hangisinde ünsüz yumuşaması olayına uğramış bir sözcük vardır?",
                ("Kitabı masaya bıraktı.", "Okula erken geldi.", "Kapıyı yavaşça açtı.", "Çiçekleri suladı.", "Yolda arkadaşını gördü."),
            ),
        ),
    ]
    # 9. Aynı kalıp, farklı içerik
    pairs += [
        LabeledPair(
            "9_ayni_kalip",
            "different",
            BASE[5],
            Q(
                "Şair, şiirinde doğanın güzelliğini, renk ve ses imgelerine yer vererek anlatmıştır. "
                "Bu parçada sözü edilen şiir türü aşağıdakilerden hangisidir?",
                ("Pastoral", "Lirik", "Epik", "Didaktik", "Satirik"),
            ),
        ),
        LabeledPair(
            "9_ayni_kalip",
            "different",
            Q("Türkiye'nin başkenti aşağıdakilerden hangisidir?", ("İstanbul", "Ankara", "İzmir", "Bursa", "Konya")),
            Q("Fransa'nın başkenti aşağıdakilerden hangisidir?", ("Lyon", "Paris", "Nice", "Lille", "Marsilya")),
        ),
    ]
    # 10. Kısa kökte tek kelime değişimi + şablon şıklar: bilinçli olarak sınırda.
    # Skor 0.85-0.94 aralığına düşüyor; gerçek veriyle kalibre edilene kadar "review".
    pairs.append(
        LabeledPair(
            "10_tek_kelime_degisimi",
            "review",
            Q("Bu parçada numaralanmış sözcüklerden hangisi türemiş bir sözcüktür?", ("I", "II", "III", "IV", "V")),
            Q("Bu parçada numaralanmış sözcüklerden hangisi birleşik bir sözcüktür?", ("I", "II", "III", "IV", "V")),
        )
    )
    # Tamamen farklı sorular
    for i in range(len(BASE)):
        for j in range(i + 1, len(BASE)):
            pairs.append(LabeledPair("0_tamamen_farkli", "different", BASE[i], BASE[j]))
    # Birkaç kelime değişmiş: skor metin farkı oranında düşmeli; "olası" bandında
    # kalması beklenir (inceleme gerektirir), güçlü eşleşme olmamalı.
    pairs.append(
        LabeledPair(
            "11_birkac_kelime_degisimi",
            "review",
            BASE[2],
            Q(BASE[2].stem.replace("açığa çıkan gaz", "kullanılan madde").replace("havadan karbondioksit alır", "kökleriyle su alır"), BASE[2].options),
        )
    )
    return pairs
