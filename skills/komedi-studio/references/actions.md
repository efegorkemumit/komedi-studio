# Görünür eylemler ve temas · v5

> Bu belge geliştirme geçmişini anlatır. Kaynak videolar ile bazı eski test dosyaları yerel arşivde tutulur. GitHub paketinde çalışabilen kontroller için [v7 rehberini](surface.md) aç.

Bu belge v5 eylem geliştirmesinin kaydıdır. Güncel yüz/el çizimleri, v6 doğrulama ve teslim sırası için [faces.md](faces.md) dosyasını kullan. V5 kanıtını v6 renderla ezme.

Güncel inceleme `docs/actions.html`, karşılaştırma `analysis/actions-v5/actions-review.mp4`, test `reports/actions-checks.json`. Kaynak / korunmuş v4 / v5 aynı zamanlarda gösterilir. V2–v4 filmleri tarihsel kanıttır; yeni renderla üzerlerine yazma.

## Eylemi atlamadan planla

Yalnız duruş ve ağız listesi çıkarma. Her planda **kim, ne yapıyor, hangi nesneye dokunuyor, ne zaman başlıyor, temas ve geri çekilme nasıl görünüyor** sorularını doldur. Tutulan kalem, kesen satır, et parçaları, birleşen eller, kalkan avuçlar ve salınan nazarlık ayrı eylemlerdir. Her zorunlu eylem için başlangıç, en açık poz, temas, geri çekilme ve bitiş karelerini kaynakla karşılaştır. Hızlı tekrarlarda 30 fps döngünün bütün fazlarını incele.

V4'ün kol erişimi ve ağız testleri geçtiği halde satır ile birleşik eller hareketsizdi. Bu nedenle yalnız erişim/süreklilik testi eylemin varlığını kanıtlamaz. Yeni eylemi son MP4 içindeki ilgili bölgenin hareketiyle de doğrula. Tek bir karenin benzemesi yeterli değildir.

**Düzeltme:** Önceki v4 dokümanında “TAK!” yazısının kaynakta olmadığı söylenmişti. Kare kare inceleme yazının kısa aralıklarla göründüğünü doğruladı. V5'te görünüm geri getirildi. Bu örnekte yazı, satırın üst/geri çekilme fazındadır; zamanını varsayılan fiziksel temas anına taşımak kaynağı değiştirecektir. Kaynaktan korunmuş ses kullanılıyor; ayrıca yeni kesme efekti üretildiğini söyleme.

## Çalışan eylemler

| Eylem | Proje ve zaman | Uygulama |
| --- | --- | --- |
| Ellerini birbirine vurma | reference-02, 47,233–50,467 s | İki el ters yönde hareket eder; ön yumruk arkadakini örter. Yaklaşık 3,5013 Hz; 11 temas döngüsü. Hazırlık 46,967 s'de başlar. |
| Kalemle anlatma | reference-02, doktor planları 35,3–58 s | `rightProp: pen`; el, kalem ve uç aynı bilek dönüşümünü kullanır. 58 s'de el iner. |
| “Azıcık” parmak işareti | reference-02, 90,4–93,2 s | `rightHand: pinch`; el göğüsten yukarı çıkar, el açısı sola dönükten yukarı döner. |
| Et kesme düşüncesi | reference-02, 94,333–97,2 s | Balon kısa büyüme/yerleşme yapar; satır 3 Hz iner kalkar, et parçaları sıçrar ve döner. 9 temas. |
| Dua | reference-01, 51,8–56,733 s | `cupped` avuçlar başlangıçta altta; 53,733–53,967 s'de yukarı kalkar. |
| Nazarlık | reference-01, araç arkası | Sabit uzunlukta ip; kaynakta ölçülen yaklaşık 1,963 s salınım dönemi. |

Zamanlar bu iki referansın ölçümleridir; yeni hikâyeye aynı saniyeleri kopyalama. El açma/sallama ile gerçek el teması farklı eylemlerdir. `source-hand-measurements.json` ve `source-charm-fit.json` yalnız sayısal kaynak ölçümlerini içerir; kaynak pikseller çiziciye girmez.

## Yeni sahnede kullan

[`examples/actions.scene.json`](../examples/actions.scene.json) iki planlı, 8 saniyelik **sessiz sahne tanımıdır**; ses kaynağı, transcript ve konuşmacı alanları içeren tam proje değildir. `scene-timeline` projesine aktör/nesne örneği olarak aktar; sesini ve dilini yeni senaryoya göre hazırla. `check_actions.py` bu dosyayı doğrudan yükleyip iki eylemin referans akışlarından bağımsız çalıştığını sınar.

`pose.gesture` alanı:

```json
{"kind":"fist-tap","start":0.1,"enterEnd":0.4,"firstApart":0.5,"period":0.2856082}
```

`start` hazırlığın başlangıcı, `enterEnd` ellerin göğse ulaştığı an, `firstApart` en açık faz, `period` saniye cinsinden tekrar süresidir. Faz mutlak zamandan hesaplanır; oynatma/seek sırasına bağlı değildir. Bu jest anlatıcının ölçülerine göre hazırlanmıştır; başka karakterde el büyüklüğü, erişim ve üst üste binme yeniden ayarlanmalıdır. `tap-front` ve `tap-back` iki farklı el çizimidir. Temas ölçümünde bilek merkezlerinin eşitliği değil, çizilen yumrukların örtüşme noktaları kullanılır.

`props` alanındaki kesme örneği:

```json
{"kind":"chopping-thought","x":435,"y":225,"scale":1.3,
 "action":{"start":4.1,"end":8,"firstContact":4.3,"period":0.3333333333}}
```

Nesne tahtası, et parçaları, satır ve kısa yazı ayrı çizilir. Balon yalnız kendi zaman aralığında görünür. Satır yerel koordinatta 34 piksel, et parçaları en çok 7 piksel hareket eder; sahne ölçeği son ekrandaki mesafeyi değiştirir. `actionInfo()` çizimle aynı dönüşümden eylem fazı, temas ve salınım koordinatlarını döndürür.

Kalem: aktör pozu `rightProp: "pen"`, el pozu `rightHand: "relaxed"`. Kalem ön yüzünde görünen mavi gövde el çiziminden sonra çizilir. Nesne yönünü dünya koordinatında sabitleme. Dua için `leftHand/rightHand: "cupped"` kullan ve iki bileğe zaman izi ekle.

Parmak kaldırma yolunu omuz merkezinden geçirme; bu dirsek çözümünü hızla döndürebilir. Standart kollarda dirsek dalını sabit tut. Bu özel önden kaldırma hareketinde `rightBend` -1→0→1 sürekli değişir: önkolun **iki boyutlu izdüşümü kısalır**, gerçek 3D kemik hareketi simüle edilmez. Bu istisna görsel örnek ve süreklilik taramasıyla birlikte korunmalıdır. Hızı veya erişimi gizlemek için test eşiklerini gevşetme.

Hasta yakın planında örtü uzak kolun önünde, yakın elin arkasındadır (`sheetMode: side`). Örtü altındaki ikinci yumruğu çizimin önüne çıkarma. Araç arka kadrajları `car_rear_wide/close` kullanır; yakın dua planında boncuklu koltuk matı yoktur. Yılan ayrı nesnedir ve önceki sepet bu plana taşınmaz.

## Render → kanıt → paket

1. Çalışan önceki MP4, proje, motor ve ağız izini yeni revizyonun `baseline-*` klasörüne koru. `analysis/actions-v5/baseline-v4` yalnız bu bilgisayardadır; büyük tam eski filmler dağıtımda bulunmaz. Karşılaştırma videosu eski sürüm kesitlerini içerir.
2. Kaynakta olayın bütün fazlarını çıkar. `python tools/inspect_actions.py --preview` altı hedef bölgeyi yan yana gösterir. Kısa `studio.py render --start ... --end ...` provalarını incele, sonra tam filmleri üret.
3. Her teslim proje için `studio.py render`, `review.py`, referanslar için ayrıca `studio.py compare` çalıştır. Motor değiştiyse beş MP4'ü de yenile. Proje hareketleri değiştiyse yalnız motor özeti yeterli değildir: `film.qa.json` içindeki `project_key` de güncel olmalı.
4. Aşağıdaki kontrolleri ve incelemeleri tamamla. Bu araçlar uygun Python ortamında Playwright, OpenCV, Pillow, NumPy ve FFmpeg ister.

```powershell
python tools/check_engine.py
python tools/check_motion.py
python tools/check_actions.py
python tools/check_finish.py --revision v5
python tools/check_audio_sync.py
python tools/inspect_actions.py
python tools/build_actions_review.py
python tools/build_docs.py
python tools/install.py both --update
python tools/install.py both --global --update
python tools/check_release.py
python tools/check_docs.py
python tools/package.py
python tools/check_package.py
```

V5 ağız kanıtı `reports/actions-lips-checks.json` ve `analysis/actions-v5/encoded-fixes.jpg` içindedir. Eski v4 raporunu/filmini güncel çıktıyla ezme. `check_finish.py` varsayılan olarak v5 üretir; `--revision v4` yalnız tarihsel sürümün yeniden kurulmasında kullanılmalıdır. Önceki sürüm tam filmleri mevcut değilse önce/sonra araçları çalışmaz; güncel render çalışabilir. Kaynak video yoksa kaynak ölçümü ve yan yana karşılaştırma yapılamaz.

## Sonuçları doğru yorumla

97 kaynak el örneğinde yatay bilek izi / görünür el merkezi farkının RMS değeri yaklaşık 0,54 tasarım pikselidir. Bu, el çiziminin bütün piksellerinin eşliği değildir. 74 nazarlık örneğinde yatay fark yaklaşık 0,40 pikseldir. El teması ve satır temasları tanımlı geometrik noktalardan ölçülür; fizik motoru testi değildir.

Son MP4'te el, satır ve nazarlık bölgelerindeki değişim eski v4 ile karşılaştırılır. Bu test statik bir pozun yanlışlıkla hareket diye teslim edilmesini engeller; rastgele hareketin doğru oyunculuk olduğunu kanıtlamaz. Son MP4 faz kırpımlarını ayrıca incele.

479 önceki ağız örneği v5'te gerileme testidir; yeni bağımsız örnekler diye sunulmaz. İki referansın 4.962 karesinde erişim/süreklilik ve çene sınırı taranır. Teknik olarak geçtiği halde kaynakla birebir aynı olmayan yüz siluetleri, parmak şekilleri, dekor çizgileri ve bazı geçiş yolları kalır. Referans kalite eşitliğini bu sayılardan çıkarma. İnsan dinlemesi, kullanıcı görsel kabulü, gerçek Claude Code çağrısı ve bir saatlik tam film ayrı doğrulamalardır.
