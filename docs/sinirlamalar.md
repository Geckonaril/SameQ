# Bilinen sınırlamalar ve sonraki adımlar

## Sınırlamalar (ilk sürüm)

- **OCR yok:** Taranmış PDF sayfaları metin içermez; bu sayfalar uyarıyla analiz dışında kalır. OCR eklemek için `extraction/extractor.py` tek giriş noktasıdır.
- **Matematik formülleri:** Kesir, kök ve üs gibi formüller PDF'te çoğunlukla çizim olarak durur ve metin olarak okunamaz. Böyle sorularda şıklar okunamazsa yalnızca soru kökü karşılaştırılır ve uyarı gösterilir.
- **Sütun düzeni:** Tek ve iki sütunlu sayfalar desteklenir; üç veya daha fazla sütunlu düzenler desteklenmez.
- **Görseller karşılaştırılmaz:** Soruyla aynı sayfada görsel varsa yalnızca uyarı üretilir.
- **Kısa köklerde tek kelime farkı:** Kısa bir soru kökünde yalnızca bir kelime değişmişse ve şıklar şablon (`I`, `II` …) ise skor 0,85–0,94 aralığına düşebilir. Bu çiftler ayrıntı ekranındaki vurgularla incelenmelidir.
- **Eşikler kalibre edilmedi:** 0,95 / 0,85 / 0,70 eşikleri ve 0,7 / 0,3 ağırlıkları sentetik veriyle doğrulandı; gerçek sınavlarla kalibre edilmelidir.
- **Bellek içi işler:** Sunucu yeniden başlatılınca sonuçlar kaybolur. Kalıcı geçmiş ilk sürüm kapsamında değildir.
- **Soru numarası bulunmayan PDF'ler:** Numarasız belgelerde soru bulunamaz ve kullanıcı uyarılır.

## Sonraki adımlar

1. Gerçek sınav PDF'leriyle (depoya eklenmeden) etiketli değerlendirme ve eşik kalibrasyonu.
2. Sonuçların tekrar grubuna göre gruplanmış görünümü.
3. İsteğe bağlı OCR (Tesseract) ve düşük güven uyarıları.
4. Excel/PDF rapor dışa aktarma.
