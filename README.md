# Komedi Studio

Türkçe, İngilizce ve Almanca 2D komedi videoları için yerel çizim motoru, düzenlenebilir sahneler ve Codex ile Claude Code skill paketleri.

[Projeyi ZIP olarak indir](https://github.com/efegorkemumit/komedi-studio/archive/refs/heads/main.zip) · [Codex skill](dist/komedi-studio-codex-skill.zip) · [Claude Code skill](dist/komedi-studio-claude-skill.zip)

ZIP'i çıkarıp **index.html** dosyasını tarayıcıda aç. Beş videoyu izlemek için kurulum gerekmez. GitHub'daki dosya görünümünde HTML kaynak kodunu görürsün.

![Kare karşılaştırması, solda v6 ve sağda v7](analysis/surface-v7/review-poster.jpg)

| Örnek | Süre | İçerik |
| --- | ---: | --- |
| [Yılan bahçesi](outputs/reference-01/film.mp4) | 59,5 sn | Sessiz animasyon · 14 plan |
| [Kirve hikâyesi](outputs/reference-02/film.mp4) | 105,9 sn | Sessiz animasyon · 25 plan |
| [Selam · Türkçe](outputs/language-tr/film.mp4) | 9,2 sn | Sentetik ses ve [altyazı](outputs/language-tr/dialogue.srt) |
| [Selam · English](outputs/language-en/film.mp4) | 10,37 sn | Sentetik ses ve [altyazı](outputs/language-en/dialogue.srt) |
| [Selam · Deutsch](outputs/language-de/film.mp4) | 11,57 sn | Sentetik ses ve [altyazı](outputs/language-de/dialogue.srt) |

[Önceki ve güncel çizimleri karşılaştır](analysis/surface-v7/surface-review.mp4). Yakın planlarda saç çizgilerini, ten dokusunu ve “azıcık” jestini izleyebilirsin. İki uzun filmdeki görüntüleri Canvas motoru çizer. Orijinal referans videoları, kayıtları ve bunları içeren karşılaştırmalar repoda yer almaz. Sesli örnekler aynı kısa diyaloğun üç dildeki uyarlamasıdır.

## İlk render

Python 3.10 veya üstü, FFmpeg ve ffprobe gerekir. Aşağıdaki komutları proje kökünde çalıştır.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python tools/studio.py render --project language-tr
```

Çıktı `outputs/language-tr/film.mp4` altında oluşur. Hazır ses ve ağız izleri depodadır. Yeniden çizim için model indirmen gerekmez. Sahneyle oynamak için [Türkçe proje dosyasındaki](projects/language-tr/project.json) ikinci planın `pose.look` değerini değiştirip tekrar render alabilirsin.

## Codex ve Claude Code

```powershell
python tools/install.py both
```

Yalnız bir uygulama için `both` yerine `codex` veya `claude` yaz. Kurulum proje içindeki skill dizinlerini hazırlar. Skill'in çizim motoruna ve sahnelere erişebilmesi için proje klasörünü uygulamada aç.

> Komedi Studio ile language-tr projesinin 4,4–6,4 saniyelik kısmını render et. İşaret parmağının hareketini ve ağzın konuşma sırasındaki değişimini son MP4 üzerinden incele.

## Üretim ve testler

- [Çizim ve oyunculuk rehberi](skills/komedi-studio/SKILL.md) · [Parmak, saç ve ten](skills/komedi-studio/references/surface.md) · [Örnek eylem sahnesi](skills/komedi-studio/examples/actions.scene.json)
- [Hareket raporu](reports/motion-checks.json) · [Temas ve hareket kontrolleri](reports/surface-actions-checks.json) · [Ağız örnekleri](reports/surface-lips-checks.json)
- [Sentetik seslerin kaynakları ve atıflar](assets/voices/CREDITS.md)

```powershell
python tools/check_public.py
python tools/check_engine.py
python tools/check_motion.py
python tools/check_actions.py --revision v7
python tools/check_finish.py --revision v7
```

Son komut Windows'ta Arial yazı tipini kullanır. Önceki 479 ağız etiketi açık ve kapalı durumları sınar. Bir saatlik zaman çizelgesinin son karesine erişim test edildi. Bir saatlik tam film üretilmedi.

Yeni ses üretimi için [örnek ayarları](runtime.example.json) `runtime.local.json` olarak kopyalayıp yerel Chatterbox ve faster-whisper ortamlarını tanımla. Metinler [lines.json](projects/language-proofs/lines.json) dosyasındadır. Model ağırlıkları pakete dahil değildir.

Kendi kaynak kayıtlarınla karşılaştırma için eşleşen videoları `references/reference-01.mp4` ve `references/reference-02.mp4` olarak yerleştir. Uzun örneklerin hazır ağız verileri ve sahne zamanları ilk kayıtlara özgüdür. Başka bir kurgu için zamanları ve ağız bölgelerini yeniden tanımla. `reports/local-study/` yerel kaynaklarla yapılan önceki ölçümleri tutar. Eski sürüm inceleme araçlarının bazıları ayrıca o sürümün yerel arşivini gerektirir.
