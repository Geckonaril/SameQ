# SameQ kullanım kılavuzu

Bu kılavuz, SameQ'i Windows'ta `SameQ.exe` dosyasıyla veya Mac'te `SameQ.app` uygulamasıyla kullanacak kişiler içindir. Kurulum, terminal ya da ek program gerekmez.

## Hangi dosyayı indirmeliyim?

| Bilgisayar | Dosya |
| --- | --- |
| Windows | `SameQ.exe` |
| Mac, Apple işlemcili (M1, M2, M3, M4 …) | `SameQ-mac-apple-silicon.zip` |
| Mac, Intel işlemcili | `SameQ-mac-intel.zip` |

Mac'inizin işlemcisini öğrenmek için sol üstteki **Apple menüsü → Bu Mac Hakkında** penceresine bakın: "Çip: Apple M…" yazıyorsa Apple işlemcili, "İşlemci: … Intel …" yazıyorsa Intel'dir.

## Windows'ta açma

1. `SameQ.exe` dosyasını masaüstüne veya istediğiniz bir klasöre kopyalayın.
2. Dosyaya çift tıklayın. Açılması birkaç saniye sürebilir.
3. SameQ varsayılan tarayıcınızda (Chrome, Edge vb.) kendiliğinden açılır. Ekranda küçük bir **"SameQ çalışıyor"** penceresi de görünür.

### İlk açılışta "Windows bilgisayarınızı korudu" uyarısı çıkarsa

Bu uyarı, dosya dijital olarak imzalanmadığı için çıkar.

1. **Ek bilgi** yazısına tıklayın.
2. **Yine de çalıştır** düğmesine basın.

Bu adım yalnızca ilk açılışta gerekir. Kurum bilgisayarlarında bu düğme görünmüyorsa bilgi işlem biriminden dosyaya izin verilmesini isteyin.

## Mac'te açma

1. İndirdiğiniz zip dosyasına çift tıklayın; yanında **SameQ** uygulaması belirir. (Safari zip'i kendiliğinden açmış olabilir.)
2. **SameQ** uygulamasını **Uygulamalar** klasörüne sürükleyin.
3. Uygulamaya çift tıklayın. SameQ tarayıcınızda açılır ve küçük bir **"SameQ çalışıyor"** penceresi görünür.

### İlk açılışta "açılamıyor" / "geliştirici doğrulanamıyor" uyarısı çıkarsa

Bu uyarı, uygulama Apple tarafından imzalanmadığı için çıkar. Uyarıda **Tamam** veya **Bitti** deyip pencereyi kapatın, sonra Mac'inizin sürümüne göre:

**macOS 14 (Sonoma) ve öncesi**

1. Finder'da **SameQ** uygulamasına **sağ tıklayın** (veya Control tuşuna basılı tutarak tıklayın).
2. Menüden **Aç**'ı seçin.
3. Çıkan pencerede yeniden **Aç** düğmesine basın.

**macOS 15 (Sequoia) ve sonrası**

Bu sürümlerde sağ tık > Aç yöntemi kaldırıldı:

1. **Apple menüsü → Sistem Ayarları → Gizlilik ve Güvenlik** bölümünü açın.
2. Sayfanın altında "SameQ engellendi" yazısının yanındaki **Yine de Aç** düğmesine basın.
3. Mac parolanızı girin ve çıkan pencerede **Yine de Aç**'ı seçin.

Bu adım yalnızca ilk açılışta gerekir; sonraki açılışlarda çift tıklamak yeterlidir.

## Kullanma

1. **Dosya seç** düğmesiyle (veya sürükleyip bırakarak) 2–5 PDF sınav dosyası seçin.
2. **Analizi başlat** düğmesine basın.
3. Sonuç ekranında eşleşen soruları, dosya adlarını, sayfa ve soru numaralarını görürsünüz. Bir satıra tıklayınca iki soru yan yana açılır. Farklı kelimeler sarıyla vurgulanır.

Benzerlik skoru kesin hüküm değildir; incelemeye yardımcı bir bulgudur.

### Taranmış PDF'ler

Tarayıcıdan geçirilmiş (metni seçilemeyen) sayfalar otomatik olarak OCR ile okunur. Bu sayfa başına birkaç saniye sürer; ilerleme ekranında hangi sayfanın okunduğu görünür. OCR okuma hataları yapabileceği için bu sayfalardaki soruların skoru biraz düşük çıkabilir; sonuçta bu sorular "OCR ile okundu" uyarısıyla işaretlenir.

## Kapatma

İşiniz bitince **"SameQ çalışıyor"** penceresindeki **Kapat** düğmesine basın (Mac'te Cmd+Q da olur). Tarayıcı sekmesini kapatmak tek başına SameQ'i kapatmaz.

Pencereyi yanlışlıkla kapattıysanız SameQ'e yeniden çift tıklamanız yeterlidir. SameQ zaten açıksa yalnızca tarayıcıda yeniden açılır.

## Gizlilik

- SameQ yalnızca sizin bilgisayarınızda çalışır. İnternet bağlantısı gerekmez, dosyalar hiçbir yere gönderilmez. OCR da bilgisayarınızda yapılır.
- Yüklediğiniz PDF'ler diske kaydedilmez. Sonuçlar SameQ kapatılınca silinir.

## Sorun giderme

| Sorun | Çözüm |
| --- | --- |
| Tarayıcı açılmadı | "SameQ çalışıyor" penceresindeki **Tarayıcıda aç** düğmesine basın. |
| "SameQ başlatılamadı" mesajı | Bilgisayarı yeniden başlatıp tekrar deneyin. Sorun sürerse mesajda yazan günlük dosyasını bilgi işleme iletin (Windows: `%LOCALAPPDATA%\SameQ\sameq.log`, Mac: `~/Library/Logs/SameQ/sameq.log`). |
| Bir PDF kabul edilmedi | Dosya 30 MB'tan büyük, 100 sayfadan uzun veya şifreli olabilir. |
| Mac'te "hasarlı, çöp kutusuna taşıyın" uyarısı | Yanlış işlemci sürümü indirilmiş olabilir; yukarıdaki tablodan doğru dosyayı indirin. Sorun sürerse bilgi işlemden yardım isteyin. |
