# Bilinen sınırlamalar ve sonraki adımlar

## Sınırlamalar (ilk sürüm)

- **OCR yok:** Taranmış PDF sayfaları metin içermez; bu sayfalar uyarıyla analiz dışında kalır. OCR eklemek için `extraction/extractor.py` tek giriş noktasıdır.
- **Tek sütun varsayımı:** Satırlar sayfada yukarıdan aşağıya sıralanır. İki sütunlu sınav düzenlerinde sütunlar karışabilir; sütun tespiti sonraki adımdır.
- **Görseller karşılaştırılmaz:** Soruyla aynı sayfada görsel varsa yalnızca uyarı üretilir.
- **Kısa köklerde tek kelime farkı:** Kısa bir soru kökünde yalnızca bir kelime değişmişse ve şıklar şablon (`I`, `II` …) ise skor 0,85–0,94 aralığına düşebilir. Bu çiftler ayrıntı ekranındaki vurgularla incelenmelidir.
- **Eşikler kalibre edilmedi:** 0,95 / 0,85 / 0,70 eşikleri ve 0,7 / 0,3 ağırlıkları sentetik veriyle doğrulandı; gerçek sınavlarla kalibre edilmelidir.
- **Bellek içi işler:** Sunucu yeniden başlatılınca sonuçlar kaybolur. Kalıcı geçmiş ilk sürüm kapsamında değildir.
- **Soru numarası bulunmayan PDF'ler:** Numarasız belgelerde soru bulunamaz ve kullanıcı uyarılır.

## Sonraki adımlar

1. Gerçek sınav PDF'leriyle (depoya eklenmeden) etiketli değerlendirme ve eşik kalibrasyonu.
2. İki sütunlu düzen tespiti.
3. Sonuçların tekrar grubuna göre gruplanmış görünümü.
4. İsteğe bağlı OCR (Tesseract) ve düşük güven uyarıları.
5. Excel/PDF rapor dışa aktarma.
