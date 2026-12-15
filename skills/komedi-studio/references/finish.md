# Çizgi, doku ve mimik v4

> Bu belge geliştirme geçmişini anlatır. Kaynak videolar ile bazı eski test dosyaları yerel arşivde tutulur. GitHub paketinde çalışabilen kontroller için [v7 rehberini](surface.md) aç.

Bu belge v4 çizgi/ağız temelini açıklar. Güncel eylemler ve teslim akışı [v5 rehberindedir](actions.md). V4 tarihsel görsel kanıt `docs/finish.html`, kontroller `reports/finish-checks.json` içindedir. `design-lips.md` v3 ağız/beden temellerini, `motion.md` oyunculuk alanlarını açıklar. Tarihsel inceleme filmlerini yeni sürümle ezme veya eski videoyu güncel diye etiketleme.

## Yüzeyi karakterle birlikte taşı

`pigment()` yerel çizim koordinatında, çok ölçekli sabit renk değişimi üretir. İlk referansın kalın çizgili görünümü için `bold`, ikinci referans için `paper` profili kullanılır. `scene-timeline` varsayılan olarak paper profilindedir. Aynı dokuyu tüm ekranın üzerinde gezdirmek yerine kıyafet ve deri dolgularına uygula. Çene dokusunu yüz sınırında kırp. Her karede yeni rastgele tohum kullanma; bu titreme doğurur.

`inkPath()` konturu yol boyunca hafif düzensizleştirir. Küçük yüz ayrıntılarında sapma azalır, açık yol uçları sabit kalır. `oval()` da tam geometrik elipsi az miktarda bozar. Aşırı bozulma ifade ve nesne biçimini dağıtır. Kontur kalınlığı karakter profilinde tutulur; farklı yakın planlarda aynı ekran kalınlığına zorlanmaz. Yol önbelleği sınırlıdır; `window.finishInfo()` büyüklüğünü verir. Önbellek boşaltılması veya ileri/geri sarma aynı kareyi değiştirmemeli.

## İfade ve örtüşme

- Kaygıda kaşın iç ucu yükselir, öfkede alçalır. İki tarafın işaretini birlikte kontrol et. `browAngle`, `browRaise`, `browAsym` tek başına yeterli değildir; göz kapağı ve bakışla beraber incele.
- `lidLeft` ve `lidRight` iki üst kapağı ayrı ayarlar. Kapak inerken eski üst göz çizgisini bütünüyle koyu bırakma; beyaz göz dilimi veya çift çizgi oluşup oluşmadığını büyük kırpımda kontrol et.
- `wide` göz beyazını hem yatay hem dikey büyütür; yalnız dikey uzatma kaynakta görülen panik etkisini zayıflatır. Göz bebeği küçülürken gözün dış sınırı ve kaş payını birlikte incele.
- Saç içi çizgiler alın sınırını geçmemeli. Kalın kaşın siyah kenarı ve renkli içi iki ayrı çizgidir. Çil/sakal noktalarını ağzın parçası gibi ölçme.
- Ameliyat bonesinin iç çizgilerini bone siluetine kırp; üst kenarın dışına taşan dik çizgileri yakın planda kontrol et.
- Yükselmiş önkol saçın önündeyse çizim sırasını değiştir; kolu hedef dışına taşıyarak örtüşmeyi gizleme. El ve tutulan nesne bilekle aynı dönüşümü izlemeli.
- Ameliyat yakın planında hasta yüzünün merkezi, baş eğimi, anlatıcının kadrajdaki boyu ve yatağın çizgisi ayrı yerleşim değerleridir. Yalnız tüm sahneyi büyütmek oran sorununu çözmez.
- Düşünce balonu yalnız kaynaktaki anlamlı anda görünür. Daha önceki konuşma planlarına taşımak veya olmayan yazı/ses etkisi eklemek referans yeniden üretimini değiştirir.

## Ölçülmüş ağız: dar, eğik ve solan açıklıklar

`tools/reference_lips.py` yalnız sayısal kontroller üretir; çiziciye kaynak piksel aktarmaz. Bu yöntem aynı sesli referansın yeniden çizimi içindir. Yeni TR/EN/DE ses için kaynak ağız izini yeniden kullanma; mevcut yeni ses yolu kelime/harf grubu tahminidir, doğrulanmış fonem hizalaması değildir.

v4'te kaynak maskesinin dikdörtgen doluluğuna ek olarak dışbükey kabuk doluluğu kontrol edilir. Eğik veya ince bir ağız dikdörtgenin küçük bölümünü kaplayabilir. Kabuk kabulünde ayrıca yüz genişliğine bağlı asgari bileşen genişliği ve alanı aranır; yalnız yoğunluğu gevşetmek sakal noktalarını açık ağız sanabilir.

`lip-reference.json` içindeki `min_width_ratio`, `min_height_ratio`, `min_thickness_ratio` sahnenin görünür ağız ölçeğini karşılar. Bıyıklı küçük bir yüzde renkli boşluk, toplam ağız açıklığından daha ince olabilir. `min_red`, `max_red`, `max_green`, `red_green_ratio`, `red_blue_ratio` renk maskesini ayarlar. Beyaza açılma kırmızı kanalı ve yeşili yükselttiği için son plan ayrı renk eşikleri kullanır. Bu sayılar başka bir kanalın videosu için genel ayar değildir.

Ağız bölgesi yüzü hareket boyunca izlemeli. Kırpım yalnız çene/boyun gösteriyorsa kapalı diye etiketleme; geniş kaynak kareyi aç. Kaynakta görünmeyen ağız için görünür bir açıklık uydurma. Bu iki kaynakta ikinci videonun son üç görüntü karesi tutulur; raporda `held_video_tail_frames` olarak yazılır.

Ölçülmüş iz, stok `laugh`, `shock` veya `pose.mouth` zorlamasından önceliklidir. Gülmenin göz/kaş etkisi kalır, fakat kaynak kapalı ağız gösterirken ağız sırf gülme değeri yüksek diye açılmaz.

## Doğrulama ve tekrar üretim

Aşağıdaki liste tarihsel v4 akışıdır. Güncel v5 filmleri üzerinde `build_finish_review.py` veya `build_finish_stills.py` çalıştırıp eski kanıtı ezme; actions.md içindeki v5 komutlarını kullan. V5 incelemesi, kaynakta kısa aralıklarla görünen **TAK!** yazısını doğruladı. V4 dokümanındaki “kaynakta yok” tespiti yanlıştı ve v5’te düzeltildi.

Önce mevcut MP4 ve ağız izlerini yeni revizyonun baseline klasörüne koru. Mevcut v4 karşılaştırması `analysis/finish-v4/baseline-v3` kullanır; bu büyük eski filmler dağıtım ZIP'inde bulunmaz. Yeni revizyonda yeni klasör ve sürüm etiketi kullan.

1. Kaynaktan açık/kapalı ağız etiketlerini tahmin çıktısını görmeden incele. Yanlışları düzeltirken kullandığın etiketler artık geliştirme/gerileme kümesidir. Onları bağımsız test diye sunma.
2. Yeni zamanlardan ayrıca örnek al; şüpheli dar kırpımları geniş kaynak kareyle doğrula. Açık/kapalı uyumu, ağız şeklinin tam eşliği veya fonem doğruluğu değildir.
3. Son motorla iki tam referans ve üç dil provasını yeniden render et. Ölçüm kodu veya ROI değişince hazırlık anahtarı yenilenir. Motor değişince tüm teslim MP4'lerini yenile.
4. Son MP4 ağız kırpımlarını, büyük yüzleri ve hareket aralıklarını karşılaştır. Sadece JSON'daki doğru durum yeterli değildir.

```powershell
python tools/studio.py render --project reference-01
python tools/studio.py render --project reference-02
python tools/check_engine.py
python tools/check_motion.py
python tools/check_finish.py --revision v4
python tools/check_audio_sync.py
python tools/build_finish_review.py
python tools/build_finish_stills.py
python tools/build_docs.py
python tools/install.py both --update
python tools/install.py both --global --update
python tools/check_release.py
python tools/check_docs.py
python tools/package.py
```

Komutları uygun yerel Python ortamında çalıştır. Dil örneklerinin render ve `tools/review.py --project ...` adımlarını da tamamla. `check_finish.py`, korunmuş v3 izleri ile etiket dosyalarını gerektirir. Kaynak MP4 olmadan hazır izlerle render yapılabilir; ağız bölgelerini yeniden ölçmek için kaynak gerekir.

v4 kanıtı 440 geliştirme/gerileme örneği ile 39 yeni zaman örneğini ayırır. Son kaynak kırpımında bir ROI genişletildi; diğer gerileme örnekleri daha sonra küçük eşik düzeltmelerinde kullanıldı. Dolayısıyla 39 örnek de bağımsız bir test veya insan değerlendirmesi değildir. Her iki özgün hatanın son MP4 kırpımları `encoded-fixes.jpg` içindedir. Bütün referans kareleri çene sınırı ve kol sürekliliği için taranır; aynı kare, tam film boyunca gezinme ve önbellek dönüşümünden sonra tekrar karşılaştırılır.

Teknik başarı, görsel kalite eşitliği ve gerçek dinleme farklı durumlardır. Değerlendirmeyi `reports/status.json` ile güncel inceleme sayfasına yaz. Kaynakta farklı kalan tasarım ve hareket ayrıntılarını gizleme. Claude skill dosyalarını kurmak, canlı Claude Code oturumu veya temiz makine kurulumunu sınamak değildir.
