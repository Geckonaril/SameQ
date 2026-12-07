# Mimari

```
frontend/  React + TypeScript + Vite + Tailwind CSS
  src/features/upload     Dosya seçme, istemci tarafı doğrulama
  src/features/progress   Analiz aşamalarının takibi (yoklama)
  src/features/results    Sonuç özeti, eşleşme listesi, yan yana karşılaştırma
  src/services            API istemcisi ve biçimlendirme

backend/   Python + FastAPI + PyMuPDF + rapidfuzz + Pydantic
  app/pdf/validation.py          İçerikten PDF doğrulama, boyut/sayfa sınırları, güvenli dosya adı
  app/extraction/extractor.py    Satır çıkarma, konuma göre sıralama, tekrar eden başlık/altlık temizliği
  app/extraction/ocr.py          Taranmış sayfalar için Türkçe OCR (PyMuPDF içindeki Tesseract)
  app/parsing/question_parser.py Soru sınırları, numaralar, soru kökü ve şıklar, ayrıştırma uyarıları
  app/normalization/normalize.py Karşılaştırma için normalizasyon (sayılar korunur)
  app/similarity/scorer.py       Bileşen skorları, sayısal fark kontrolü, seviye eşikleri
  app/similarity/diff.py         Arayüzde gösterilecek kelime düzeyi farklar
  app/reporting/analysis.py      İşlem hattı, dosya çiftleri, tekrar grupları
  app/jobs.py                    Bellek içi analiz işleri
  app/api/                       HTTP uç noktaları ve şemalar
  evaluation/                    Etiketli sentetik çiftler ve değerlendirme betiği
  tests/                         pytest testleri (sentetik PDF üretimi dahil)
```

## API

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| GET | `/api/limits` | Dosya sınırları |
| POST | `/api/analyses` | `files` alanında 2–5 PDF; 202 + analiz kimliği döner |
| GET | `/api/analyses/{id}` | Durum, aşama, ilerleme ve (bitince) sonuçlar |
| DELETE | `/api/analyses/{id}` | Sonuçları bellekten siler |

## İşlem hattı

1. **Çıkarım:** PyMuPDF ile satırlar ve konumları alınır. PDF içerik akışındaki sıra görsel sırayla aynı olmayabildiğinden (örnek dosyalarda şıklar soru metinlerinden sonra yazılmıştı) satırlar sayfada yukarıdan aşağıya sıralanır. Kenar boşluğunda tekrar eden başlık/altlık ve sayfa numaraları atılır. Seçilebilir metni olmayan, görsel içeren sayfalar PyMuPDF'in içindeki Tesseract motoruyla Türkçe OCR'dan geçirilir (dil verisi `tessdata/tur.traineddata`, `packaging/tessdata_indir.py` ile indirilir); OCR sonucu aynı satır/sütun işleminden geçer ve bu sayfalardaki sorular `ocr` olarak işaretlenir.
2. **Ayrıştırma:** Sol kenardaki `1.`, `1)`, `1-`, `Soru 1` satırları soru başlangıcıdır. Şıklar `A)`, `A.`, `(A)`, `a)` biçimlerinde, A'dan başlayarak sırayla aranır; aynı satırdaki birden fazla şık bölünür. Sayfaya bölünmüş sorular birleştirilir. Ayrıştırılamayan metin sessizce atılmaz, uyarı olarak raporlanır.
3. **Normalizasyon:** Unicode NFKC, görünmez karakter temizliği, satır sonu tirelerinin birleştirilmesi, boşlukların teke indirilmesi, tırnak/tire biçimlerinin eşitlenmesi, madde imlerinin atılması, boşluk doldurma çizgilerinin (`----`, `___`) tek simgeye indirilmesi, Türkçe uyumlu küçük harf. **Sayılar, operatörler ve birimler korunur.** Orijinal metin ayrıca saklanır ve arayüzde o gösterilir.
4. **Ön eleme:** Her dosya çiftinde soru kökleri `rapidfuzz.process.cdist` ile karşılaştırılır; %50 altındaki çiftler ayrıntılı skorlanmaz.
5. **Skorlama:**
   - *Soru kökü* = (karakter düzeyi Levenshtein benzerliği + kelime düzeyi Levenshtein benzerliği) / 2. Karakter düzeyi yazım hatalarına toleranslı, kelime düzeyi kelime değişikliklerine daha duyarlıdır.
   - *Şıklar* sıra bağımsız eşleştirilir (bütün eşlemeler denenir, en iyisi seçilir). Sıra değişirse skor düşmez, "Şıkların sırası farklı" notu eklenir. Eksik/fazla şık sıfır sayılır.
   - *Toplam* = 0,7 × kök + 0,3 × şık. Şık yoksa veya bir tarafta ayrıştırılamadıysa yalnızca kök kullanılır ve not düşülür.
   - Kök benzerliği 0,6'nın altındaysa şıklar skoru yukarı çekemez (`A) I … E) V` gibi şablon şıklar farklı soruları eşleştirmesin diye).
   - *Sayısal fark:* Soru ve şıklardaki sayı kümeleri farklıysa toplam skor en fazla 0,65 olur. Böylece `25 + 30 = ?` ile `25 + 35 = ?` raporlanmaz.
6. **Seviyeler:** ≥ 0,95 neredeyse birebir, ≥ 0,85 güçlü, ≥ 0,70 olası. 0,70 altı listelenmez. Bu eşikler ilk hipotezdir ve gerçek veriyle kalibre edilmelidir.
7. **Gruplama:** Aynı soru birden çok dosyada geçiyorsa eşleşmeler birleşim-bul (union-find) ile tek tekrar grubunda toplanır.

## Test stratejisi

- `tests/test_parser.py`: farklı numara ve şık biçimleri, tek satırda şıklar, sayfaya bölünmüş soru, öncüllü sorular, açık uçlu soru, metinsiz sayfa, ardışık olmayan numaralar, şıklardan sonra kalan metin. PDF'ler testte PyMuPDF ile üretilir.
- `tests/test_similarity.py`: plandaki test kategorileri için etiketli sentetik çiftler (`evaluation/labeled_pairs.py`) ve davranış testleri.
- `tests/test_api.py`: uçtan uca analiz, dosya sayısı/boyut/tür doğrulaması, dosya adı temizliği.
- `python -m evaluation.evaluate`: kategori bazında skor dağılımı ve eşiklere göre precision / recall / F1.
