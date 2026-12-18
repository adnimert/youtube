# 0 Maliyetli Otonom YouTube Shorts Planı: Süper Kahraman & Villain Sahne Parodileri

## 1. Konsept ve Format Tanımı

**Konsept:** Popüler film ve dizi sahnelerinin, beklenmedik süper kahramanlar veya kötü karakterler (villain) ile yeniden kurgulandığı, esprili/epik kısa parodi hikayeleri.

- **Örnek Senaryo:** *Matrix* filmindeki meşhur "kurşunlardan eğilerek kaçma" (bullet time) sahnesinde Neo yerine **The Flash** kostümlü bir hız kahramanının olması, ateş eden Ajan Smith yerine de **Deadshot / Deathstroke / Punisher** tarzı silahlı bir anti-kahramanın/villain'ın bulunması ve sahnenin orijinalliğini bozmadan eğlenceli, hafif abartılı bir ters köşeyle bitmesi (ör. Flash'ın kurşunları havada bırakıp uzak bir şehre koşup su içip geri gelmesi).
- **Günlük 2 Versiyon (1 İngilizce + 1 Türkçe, 2 Farklı Stil):**
  - Her gün **aynı ikonik sahne parodisi** için **2 farklı versiyon** üretilir ve **Atina saatiyle (Europe/Athens)** 30 dakika arayla yayınlanır:
    1. **19:30 (Atina):** **İngilizce Versiyon (`en`)** — *Vibrant Modern Anime / Action Cel-Shaded* stili (ne çok sert ne çok yumuşak, temiz çizgili eğlenceli anime/çizgi film havası).
    2. **20:00 (Atina):** **Türkçe Versiyon (`tr`)** — *Stylized Semi-3D Cartoon / Spider-Verse* stili (canlı renkli, ifade gücü yüksek modern animasyon/çizgi roman havası).
  - İki video tek bir senaryo paketinde Gemini'den üretilir; böylece hem kota tasarrufu sağlanır hem de 19:30 ve 20:00 slotları aynı günün çift versiyonu olarak senkronize yayınlanır.
- **Görsel Tarz (0 Maliyet Gerçekçiliği):** Ücretsiz katmanda tutarlı "AI video" üretmek (Sora/Runway/Kling gibi) henüz 0 maliyetle ve API üzerinden sınırsız mümkün değildir. Bu nedenle **sinematik anime / çizgi film karesi (motion comic) + dinamik kamera hareketleri** formatı kullanılır:
  - Her video **6 adet yüksek kaliteli AI görsel sahnesinden** oluşur (1080x1920 dikey).
  - FFmpeg ile her sahneye **Ken Burns efekti (yavaş zoom-in/zoom-out/pan)**, dinamik kelime vurgulu `.ass` altyazı ve BreakingCopyright telifsiz arka plan müziği eklenir.

---

## 2. 0 Maliyetli Teknoloji Yığını (Tech Stack)

| Katman | Araç / Servis | Maliyet | Görevi |
| :--- | :--- | :--- | :--- |
| **Zamanlayıcı & Sunucu** | **GitHub Actions** | 0 TL (Private repoda 2.000 dk/ay) | Her gün belirlenen saatte botu tetikler, videoyu üretir, yükler ve hafızayı günceller. |
| **Senaryo, Parodi Fikri & Prompt** | **Google Gemini API** (AI Studio) | 0 TL (Ücretsiz katman) | Önceki konuları kontrol eder, yeni parodi sahnesi bulur, diyalog/anlatım metni, başlık/etiket ve her sahne için tutarlı görsel prompt'u üretir. |
| **Görsel Üretimi (AI)** | **Cloudflare Workers AI** (`@cf/black-forest-labs/flux-1-schnell`) + Yedek: **Pollinations.ai** | 0 TL (Cloudflare günlük 10.000 ücretsiz nöron; günde 1 video ~8 görsel fazlasıyla sığar) | Tutarlı çizgi roman / sinematik 3D stilinde 9:16 dikey sahne görselleri üretir. |
| **Seslendirme + Zaman Damgası** | **`edge-tts`** (Python) | 0 TL (Sınırsız, API anahtarsız) | Doğal anlatıcı sesi üretir (`tr-TR-AhmetNeural` veya İngilizce kanal için `en-US-AndrewNeural`) ve kelime bazlı altyazı zamanlaması çıkarır. |
| **Müzik & SFX** | **Repo içi telifsiz MP3 arşivi** (Pixabay / YouTube Audio Library) | 0 TL | Epik/aksiyon arka plan müziği ve sahne geçiş SFX'leri (whoosh, boom, bullet). |
| **Video Kurgu & Altyazı** | **Python + FFmpeg** | 0 TL | Görsellere kamera hareketi (zoom/pan) verir, sahneleri birleştirir, dinamik kelime vurgulu `.ass` altyazıyı yakar, ses + müzik miksler (`output.mp4`). |
| **Yayınlama** | **YouTube Data API v3** | 0 TL (10.000 kota/gün; 1 video = 1.600 kota) | Videoyu başlık, açıklama, etiketler ve `#Shorts` formatıyla kanala yükler. |
| **Hafıza (Tekrar Önleme)** | **Repo içi `history.json`** | 0 TL | Kullanılan film/dizi sahnesi + karakter kombinasyonlarını kaydeder, tekrarı engeller. |

---

## 3. İçerik Üretim Akışı (Pipeline)

```mermaid
flowchart TD
    A[GitHub Actions Cron Tetiklenir] --> B[history.json Okunur]
    B --> C[Gemini API: Yeni Sahne + Karakter Parodisi Üretir]
    C --> D[JSON Çıktısı: Senaryo, 7 Sahne Promptu, Başlık, Etiketler]
    D --> E[edge-tts: Anlatım Sesi + Kelime Zaman Damgaları]
    D --> F[Cloudflare AI / Pollinations: 7 Adet 9:16 Görsel]
    E --> G[ASS Dinamik Altyazı Oluşturucu]
    F --> H[FFmpeg: Ken Burns Hareket + Geçişler + Ses/Müzik Miksi + Altyazı]
    G --> H
    H --> I[YouTube Data API v3 ile Yükleme]
    I --> J[history.json Güncellenir & GitHub'a Push Edilir]
```

### Video Yapısı (35–50 Saniye, 9:16)
1. **0–3 sn (Hook / Kanca):** İzleyiciyi durduran soru veya sahne: *"Ya Matrix'te kurşunlardan kaçan Neo değil de The Flash olsaydı?"*
2. **3–15 sn (Kurulum):** İkonik sahnenin atmosferi kurulur, kötü karakter/rakip tanıtılır (ör. Deathstroke silahını doğrultur).
3. **15–35 sn (Parodi & Aksiyon):** Süper kahramanın kendi güçleriyle sahneyi nasıl komik veya absürt şekilde bozduğu anlatılır.
4. **35–45 sn (Ters Köşe Final & CTA):** Esprili kapanış + yorum tetikleyici soru: *"Sıradaki sahnede hangi karakteri görmek istersiniz? Yorumlara yazın!"*

---

## 4. Telif, Politika ve Güvenlik Kuralları

Bu nişte kanalın kapanmaması ve para kazanmaya uygun kalması için 4 kritik kural uygulanmalıdır:

1. **Parodi & Dönüştürücü İçerik (Fair Use):** Film/dizi görüntüsü veya orijinal ses kesinlikle kullanılmaz. Tüm görseller AI ile sıfırdan üretilir, anlatım tamamen özgün ve mizahi olur.
2. **Görsel Filtrelerine Takılmama (Prompt Stratejisi):** Bazı AI görsel modelleri marka isimlerini (ör. "Marvel", "DC") sansürleyebilir. Gemini'ye vereceğimiz sistem prompt'unda görsel açıklamalarını karakterin **görsel betimlemesiyle** (ör. *"crimson speedster suit with golden lightning emblem, glowing yellow eyes, dynamic comic book cinematic lighting"*) üretmesi sağlanır.
3. **YouTube Sentetik İçerik Bildirimi:** YouTube Studio'da gerçekçi AI sahneler için "Değiştirilmiş veya sentetik içerik" politikası gözetilir; çizgi roman / stilize 3D görünüm seçmek hem görsel tutarlılığı artırır hem de yanıltıcı gerçekçi içerik riskini azaltır.
4. **YouTube API "Private" Kilidi (Audit):**
   - Yeni oluşturulan ve Google tarafından doğrulanmamış (unverified) OAuth projelerinden API ile yüklenen videolar güvenlik gereği otomatik **Gizli (Private)** olarak kilitlenir.
   - **Kalıcı 0 Maliyetli Çözüm:** Google Cloud üzerinden ücretsiz **YouTube API Compliance Audit** başvurusu yapılır (onay ~1–2 hafta).
   - **Geçici Çözüm:** Onay gelene kadar bot videoları her gün otomatik **Private** yükler; siz telefondan YouTube Studio'yu açıp günde 5 saniyede "Herkese Açık" yaparsınız.

---

## 5. Klasör ve Kod Mimarisi (Uygulama Aşaması)

Proje şu yapıda oluşturulacaktır:

```text
ISFIKIRLERIM/
├── .github/
│   └── workflows/
│       └── shorts_bot.yml       # Günlük cronjob tanımı
├── assets/
│   ├── fonts/                   # Altyazı fontu (ör. Montserrat-ExtraBold.ttf)
│   ├── music/                   # Telifsiz epik/komik arka plan müzikleri (.mp3)
│   └── sfx/                     # Geçiş ses efektleri (whoosh.mp3, impact.mp3)
├── data/
│   └── history.json             # Üretilen sahne/karakter geçmişi
├── src/
│   ├── config.py                # Ayarlar, dil, ses, çözünürlük sabitleri
│   ├── script_gen.py            # Gemini API ile parodi senaryo & sahne prompt üretici
│   ├── image_gen.py             # Cloudflare Workers AI (+ Pollinations yedek) görsel üretici
│   ├── tts_gen.py               # edge-tts ses + dinamik .ass altyazı üretici
│   ├── video_builder.py         # FFmpeg montaj, Ken Burns zoom/pan, müzik/SFX miksi
│   └── uploader.py              # YouTube Data API v3 otomatik yükleyici
├── scripts/
│   └── get_refresh_token.py     # Tek seferlik YouTube REFRESH_TOKEN alma aracı
├── main.py                      # Ana orkestrasyon dosyası
├── requirements.txt             # Python bağımlılıkları
└── PLAN.md                      # Bu plan dokümanı
```

---

## 6. Uygulama Yol Haritası

- **Adım 1:** Kullanıcının dil (TR/EN), günlük yayın saati ve görsel stil (Çizgi Roman / 3D Animasyon / Sinematik) tercihlerinin netleştirilmesi.
- **Adım 2:** Gerekli ücretsiz API anahtarlarının (Gemini, Cloudflare AI, YouTube OAuth) hazırlanması.
- **Adım 3:** Python projesinin ve GitHub Actions workflow dosyasının bu çalışma klasöründe kodlanması.
- **Adım 4:** Lokal ortamda `uploader` kapalıyken 1–2 deneme videosu üretip görsel kalite, altyazı senkronu ve ses dengesinin doğrulanması.
- **Adım 5:** `get_refresh_token.py` ile kalıcı YouTube token'ının alınması.
- **Adım 6:** Projenin GitHub Private reposuna yüklenmesi, Secrets değerlerinin girilmesi ve `workflow_dispatch` ile ilk canlı testin yapılması.
- **Adım 7:** YouTube API Compliance Audit başvurusunun yapılarak sistemin %100 otonom (Public) hale getirilmesi.
