# SameQ

SameQ, 2–5 PDF sınav dosyasını karşılaştırarak **aynı sorunun birden fazla sınavda tekrar edilip edilmediğini** tespit eden yerel bir web uygulamasıdır. Konu, soru tipi veya anlamsal benzerlik aranmaz; aranan durum, aynı sorunun boşluk, satır sonu, küçük yazım ya da noktalama farklarıyla yeniden kullanılmasıdır.

Sonuçlarda her eşleşme için iki dosya adı, sayfa ve soru numaraları, benzerlik skoru, soru kökü ve şık skorları ile iki soru yan yana (farklar vurgulanmış hâlde) gösterilir.

## Kullanıcılar için: Windows ve Mac paketleri

Terminal veya kurulum gerektirmeyen paketler her derlemede GitHub Actions tarafından üretilir:

| Sistem | İş akışı | Çıktı |
| --- | --- | --- |
| Windows | *Windows paketi (SameQ.exe)* | **SameQ-windows** (`SameQ.exe`) |
| Mac (M1 ve sonrası) | *macOS paketi (SameQ.app)* | **SameQ-mac-apple-silicon.zip** |
| Mac (Intel) | *macOS paketi (SameQ.app)* | **SameQ-mac-intel.zip** |

`v0.1.0` gibi bir etiket gönderildiğinde tüm paketler *Releases* sayfasına otomatik eklenir. Paketler OCR dil verisini içinde taşır; ayrıca Tesseract kurmak gerekmez.

Dağıtılacak kişiler için adım adım anlatım: [Kullanım kılavuzu](docs/kullanim-kilavuzu.md).

Yerelde kendiniz derlemek isterseniz (Windows, PowerShell):

```powershell
cd frontend; npm ci; npm run build; cd ..\backend
pip install -r packaging/requirements-build.txt
python packaging/tessdata_indir.py                     # OCR dil verisi (tur.traineddata)
pyinstaller --noconfirm --clean packaging/sameq.spec   # çıktı: backend\dist\SameQ.exe
```

Mac'te aynı komutlar `backend/dist/SameQ.app` üretir.

## Gereksinimler (geliştirme)

- Python 3.11+
- Node.js 20.19+ (ön yüz için)

## Kurulum (Windows / PowerShell)

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# Frontend (yeni bir terminalde)
cd frontend
npm install
```

macOS / Linux için sanal ortamı `source .venv/bin/activate` ile etkinleştirin.

## Çalıştırma

### Geliştirme modu (iki terminal)

```powershell
# 1. terminal: backend (http://127.0.0.1:8000)
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000

# 2. terminal: frontend (http://localhost:5173)
cd frontend
npm run dev
```

Tarayıcıda http://localhost:5173 adresini açın. Vite, `/api` isteklerini backend'e yönlendirir.

### Tek komutla çalıştırma

```powershell
cd frontend; npm run build; cd ..
cd backend
uvicorn app.main:app --port 8000
```

`frontend/dist` varsa backend arayüzü de sunar: http://127.0.0.1:8000

## Testler ve değerlendirme

```powershell
cd backend
python -m pytest              # birim + API testleri
python -m evaluation.evaluate # etiketli sentetik setle precision / recall / F1
```

Ön yüz tip kontrolü: `cd frontend; npm run typecheck`

## Sınırlar

| Konu | Değer |
| --- | --- |
| Dosya sayısı | 2–5 PDF |
| Dosya boyutu | en fazla 30 MB |
| Sayfa sayısı | en fazla 100 |
| PDF türü | metni seçilebilir PDF'ler; metni olmayan (taranmış) sayfalar Türkçe OCR ile okunur |

Yüklenen PDF'ler diske yazılmaz, yalnızca analiz süresince bellekte tutulur. Analiz sonuçları bellekte en fazla 1 saat kalır; "Yeni analiz" ile hemen silinir. Hiçbir dosya harici bir servise gönderilmez.

## Belgeler

- [Mimari ve benzerlik motoru](docs/mimari.md)
- [Bilinen sınırlamalar ve sonraki adımlar](docs/sinirlamalar.md)
- [Kullanım kılavuzu (Windows ve Mac)](docs/kullanim-kilavuzu.md)

## Gizlilik notu

Depo herkese açıktır. Gerçek sınav PDF'leri depoya eklenmemelidir; `.gitignore` tüm `*.pdf` dosyalarını dışarıda bırakır. Testler yalnızca sentetik içerik kullanır.
