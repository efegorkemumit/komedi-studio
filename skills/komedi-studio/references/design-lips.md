# Çizim, beden oranı ve ağız v3

> Bu belge geliştirme geçmişini anlatır. Kaynak videolar ile bazı eski test dosyaları yerel arşivde tutulur. GitHub paketinde çalışabilen kontroller için [v7 rehberini](surface.md) aç.

Bu belge v3'te kurulan oran ve ağız temellerini korur. Çizgi/doku ve ağız eşikleri [v4 temelinde](finish.md), güncel eylemler ve test akışı [v5 rehberindedir](actions.md). Yeni sürümü doğrularken `check_finish.py --revision v5` ve `build_actions_review.py` kullan; aşağıdaki v3 inceleme betikleri tarihsel kanıtları yeniden yazar.

## Kaynağı ölç, sonra çiz

Baş genişliği/yüksekliği, çene, omuz, bel ve ayak konumlarını aynı kadrajda karşılaştır. Kamera ölçeği ile karakter oranını birbirine karıştırma. Motor 720×1280 tasarım koordinatında çalışır; 1080p çıktıda bunlar 1,5 ile çarpılır. `engine/studio.js` içindeki `looks` karakter ölçülerini, sahneleme ise konum ve kamera ölçeğini taşır.

V3'te anlatıcı baş yüksekliği 286'dan 240 birime, sarışın baş genişliği 264'ten 220 birime indirildi. İkinci stilin bacak payı artırıldı; göz, gözlük, kulak ve ayakkabılar köşelendirildi. Yüz dokusu çene sınırına kırpılır. Bunlar model ölçüleridir; tek başlarına kaynakla kalite eşitliği kanıtı değildir. Yeni karaktere bu sayıları körlemesine kopyalama.

Oran değişince kol erişimini, el/omuz temasını ve yakın plandaki kadrajı yeniden kontrol et. `tools/check_motion.py` tüm iki referansın karelerini tarar. `tools/check_engine.py` standart pozları ve rastgele zaman erişimini sınar. Görsel kabul için son MP4'e ayrıca bak.

## İki ağız yöntemi

**Aynı kaynak video + aynı ses:** `project.json` içinde:

```json
"lip_sync": {
  "mode": "reference-measured",
  "config": "projects/reference-01/lip-reference.json"
}
```

`tools/studio.py prepare --project reference-01`, kaynak videodaki elle tanımlanmış ağız bölgelerini `tools/reference_lips.py` ile 30 fps ölçer. `mouth.json` yalnız açıklık, en/boy oranı ve diş görünürlüğü gibi sayısal değerler taşır; kaynak pikseli çizim motoruna girmez. Bu yöntem ses fonemi hizalaması değildir. Mevcut iki referansın rengine göre ayarlanmıştır; başka videoda ağız bölgeleri ve renk ayrımı yeniden incelenmelidir.

`lip-reference.json` içindeki her iz `actor`, `start`, `end`, `roi: [x0,y0,x1,y1]`, `face_width`, `teeth` taşır. Hareket eden yüz için `roi_keys: [{t,value}]` kullanılır; doğrusal yürüyüşte `ease: linear` seçilir. Bıyık, burun, göz, kırmızı kıyafet ve kapalı ağız çizgisi yanlış algılama kaynaklarıdır. Araç her saniyenin ağız kırpımını `analysis/finish-v4/*mouth-audit-*.jpg` dosyalarına yazar. Önce bu görselleri denetle.

Ölçülmüş ağız, stok gülme/şaşırma pozunun açık ağız zorlamasından önceliklidir; göz ve kaş oyunculuğu devam eder. Kaynakta duyulan kişi görüntü dışında olabilir: görünen kişiyi anlatıcı sesine göre otomatik konuşturma. İkinci referansın görüntüsü sesten üç kare önce biter; son görüntü bu üç karede korunur ve `lip-measurements.json` bunu kaydeder.

**Yeni TR/EN/DE ses:** `reference-measured` alanını kullanma. Mevcut hazırlayıcı ASR kelime zamanları, harf grupları ve ses enerjisiyle yaklaşık ağız izi çıkarır. Kaynağın eski ağız zamanlarını yeni dublaja taşıma. Bu yolun gerçek fonem doğruluğu ve insan dinleme kabulü henüz doğrulanmamıştır.

Ölçülen yükseklik tam ağız boşluğu yüksekliğidir; eski Bezier eğrisinin alt kontrol noktası gibi kullanma. Ağız alanı burun ile çene içinde kalır; `check_design.py` her karede açık ölçülmüş ağızların çeneyi aşmadığını denetler. Geniş şaşkınlık pozlarında bunu son MP4 yakın planından da kontrol et. Renk ve dar açıklık eşikleri gerektiğinde iz bazında `min_red`, `min_width_ratio`, `min_height_ratio`, `min_thickness_ratio` ile ayarlanabilir; kapalı ağız çizgisini de test örneklerine dahil et.

## Yeniden üretme ve kanıt

Kaynak ses, bölge ayarları veya ölçüm kodu değişirse hazırlık anahtarı değişir ve ağız izi yeniden üretilir. Ham kaynak bulunmayan taşınabilir pakette hazır ses/ağız dosyalarıyla yeniden çizim yapılabilir; kaynak ölçümü ve karşılaştırma için özgün MP4 gerekir. `runtime.local.json` içindeki `measurement_python` varsa o kullanılır; yoksa `asr.python`, son seçenek çalışan Python'dur. Ölçüm ortamında OpenCV, NumPy ve Pillow gerekir.

```powershell
python tools/studio.py prepare --project reference-01
python tools/studio.py preview --project reference-01
python tools/studio.py render --project reference-01
python tools/studio.py compare --project reference-01
python tools/check_design.py
python tools/check_audio_sync.py
python tools/build_design_review.py
```

Her iki referansı render etmeden son iki komutu çalıştırma. `check_design.py`, kaynak kırpımlarını görsel inceleyerek etiketlenen örneklerde açık/kapalı ağız uyumunu ölçer; tüm konuşmanın fonem doğruluğunu puanlamaz. Eski karşılaştırmanın ağız izi, yeni gerçek çizici durumu ve son MP4 kırpımları ayrı kaydedilir. `reports/design-checks.json` sonuçlarını ve uyuşmazlıkları sakla. Geliştirmede kullanılan örnekleri ayrı tut; ayarlar sabitken yeni zamanlardan da kaynak kırpımları etiketleyip test et. Mevcut v3 kayıtları 245 geliştirme örneği ile ayrı 41 yeni zaman örneğini ayırır. Etiketleri testi geçirmek için değiştirme; gerçekten yanlış etiket varsa kaynak karesini tekrar görüp nedenini kaydet.

`docs/design.html` korunmuş v3 kanıtıdır. Güncel kanıt `docs/actions.html` içindedir; `docs/finish.html` tarihsel v4 kaydıdır. `docs/motion.html` önceki v2 hareket incelemesinin tarihsel kaydıdır; eski videoyu yeni motor çıktısı gibi sunma. Yeni revizyon öncesinde mevcut MP4, proje, ağız izi ve motoru yeni bir baseline klasöründe koru. V2 baseline'ını yeni filmle ezme.

Son sürümde iki referans ve üç dil provası aynı motorla tekrar render edilmeli. `check_release.py` motor ve karşılaştırma dosya özetlerini, kurulu skill kopyalarını kontrol eder. Teknik geçiş, çizim eşitliği veya insan dinleme onayı değildir.

`check_audio_sync.py`, iki referansın kaynak ve son MP4 sesini üç zaman penceresinde dalga biçimiyle karşılaştırır. Bu kontrol render gecikmesini ölçer; fonem veya gerçek dinleme değerlendirmesi yapmaz.
