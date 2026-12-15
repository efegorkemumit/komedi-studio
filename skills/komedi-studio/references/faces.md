# Yüz ve parmak çizimleri — v6

> Bu belge geliştirme geçmişini anlatır. Kaynak videolar ile bazı eski test dosyaları yerel arşivde tutulur. GitHub paketinde çalışabilen kontroller için [v7 rehberini](surface.md) aç.

Bu belge korunmuş v6 yöntemidir. Güncel parmak, saç ve ten yöntemi [surface.md](surface.md), güncel örnekler `docs/surface.html` içindedir. Aşağıdaki v6 koordinatları ve komutları tarihsel sürüme aittir.

V6 örnekleri `docs/faces.html`, son MP4 yakın planları `analysis/faces-v6/*-final.jpg`, kaynak / korunmuş v5 / v6 hareket karşılaştırması `analysis/faces-v6/faces-review.mp4` içindedir. V5 eylemleri korunur; ayrıntıları `actions.md` içinde. Kaynak pikseli yalnız inceleme verisidir, yeni filmin çizim katmanı değildir.

## Önce yüz kimliği, sonra ifade

1. İlgili planın normal konuşma, kapalı ağız ve göz kırpma dışındaki iki anını çıkar. Çene, göz aralığı, göz yüksekliği, saç sınırı, gözlük, burun ve bıyığı ayrı değerlendir.
2. Bütün karakterlere tek yüz oranı verme. `engine/studio.js` içindeki `looks` ve karaktere ait `face()` dallarını birlikte düzenle. `eyeX/eyeY`, `eyeRX/eyeRY`, `faceX`, `browWidth/browGap/browColor`, `eyeGazeX`, `headW/headH/headY` desteklenir. Bunlar çizim profili alanlarıdır; rastgele bir JSON alanı eklemek motoru değiştirmez.
3. Baş şekli değişiyorsa kulak, saç, gözlük ve ağız konumlarını da kontrol et. Yüz rengiyle doldurulan şeklin aynısını doku kırpması için kullan. Saç için yazılan sayısal SVG koordinatlarını boşlukla ayır: `${w}8` ifadesi `${w} 8` değildir ve büyük siyah bir çokgen üretebilir. JS sözdizimi testi bunu yakalamaz.
4. Göz kapağı kapanırken göz akını, iris ve dış konturu aynı kapak sınırında kırp. Eski üst konturu ten renginin altında bırakmak çift çizgi/ince beyaz üçgen oluşturur. Kırpılmış üst sınıra tek kapak çizgisi çiz.
5. Kaşı saç rengine körlemesine bağlama: başörtülü karakterin kaşı mor değildir. Gözlük ve bıyık karakter kimliğinin parçasıdır; küçük detay diye atlama.
6. Baş/göz değişiklikleri ağız sınıflandırmasını değiştirmese de görünür ağzın çene içinde kaldığını yeniden test et. Ölçülmüş referans ağzını genel gülme/şaşırma pozuyla ezme.

Bu sürümde sivri saçlı adamın çenesi ve gözleri; ihtiyarın küçük gözleri, yuvarlak burnu ve şapkası; gencin sivri çenesi, düşük kakülü ve burun çizgisi; anlatıcının kapak/kaşları; doktorun yüzü ve gözlükleri; sarışının bakışı; kızın saç/kirpik ve ölçeği; dedenin gözlük/yan saç/bıyığı ve annenin başörtüsü ayrıntıları ayrı işlendi. Bu bir tüm yüzlerin kaynakla eşit olduğu iddiası değildir.

## El çizimi ve temas

`pose.leftHand/rightHand` alanları `point`, `pinch`, `grip`, `cupped`, `fist`, `relaxed`, `open`, `tap-front`, `tap-back` şekillerini seçer. El konumunu kol pozuyla karıştırma; `leftTarget/rightTarget`, `leftAngle/rightAngle`, `leftProp/rightProp` ayrı işler yapar.

| Poz | Çizim mantığı | Yakın plan kontrolü |
|---|---|---|
| `point` | Kalın çizgide dairesel avuç, arkasından çıkan işaret parmağı; ince çizgide ayrı kontur | Parmak avucun içinden çizilmiş uzun bir çizgi gibi görünmemeli |
| `pinch` | Kısa katlanan parmaklar ve köşeli yumruk | Açık V işaretiyle karıştırma; iç çizgiler küçük ten alanını tamamen yutmamalı |
| `grip` | Başparmak ve kapanan parmak düzlemi | Kalem avuca değmeli, boşlukta yüzmemeli; bilekle birlikte dönmeli |
| `cupped` | Avuç, dört ayrı parmak ucu ve dış başparmak | Uçlar nokta kadar küçük kalmamalı; el kaldırma sırasında parmak sırası bozulmamalı |
| `tap-front/back` | Öndeki ve arkadaki temas yüzleri farklı | Açılma, birleşme, ayrılma fazlarını final MP4’te gör |

Parmakların silueti ile elin konumunu ayrı kontrol et. Küçük bir el çizimi doğru yere taşındığında konum hatası düşer; bu, parmak biçiminin düzeldiğini tek başına kanıtlamaz. V6 `pinch` örneğinde konum ciddi iyileşirken normalize ten-maskesi örtüşmesi v5’ten düşük kalır; raporda bu farkı gizleme.

Kaynakta ölçülen mevcut örnekler: doktor kalemi ikinci film 56,3 s; katlanan parmaklar 91,2 s; dua avuçları birinci film 54,1 s. V6 kaldırılmış işaret bileği yaklaşık `[430,531]`, dua bilekleri yaklaşık `[92,809]` ve `[577,809]` tasarım pikselindedir. Bunlar bu planlara aittir, yeni hikâyeye evrensel koordinat olarak taşınmaz.

## Çalışan kontrol sırası

Önceki filmleri, motoru, proje JSON’larını ve ağız izlerini yeni sürümün `baseline-...` dizinine kopyala; var olan geçmişi ezme. Aktif motor/proje değişirken aynı motoru okuyan kontrolleri çalıştırma. Önce kısa prova üret ve yakın planda incele, sonra beş hazır projeyi yeniden render et.

```powershell
python tools/inspect_faces.py --preview
python tools/check_faces.py --preview
python tools/studio.py render --project reference-01 --start 4.4 --end 6.4
python tools/studio.py render --project reference-02 --start 90.4 --end 93.2
python tools/check_engine.py
python tools/check_motion.py
# reference-01, reference-02 ve language-tr/en/de için tam render
python tools/studio.py render --project reference-01
python tools/inspect_faces.py
python tools/inspect_actions.py --revision v6
python tools/check_faces.py
python tools/check_actions.py --revision v6
python tools/check_finish.py --revision v6
python tools/check_audio_sync.py
python tools/build_faces_review.py
```

`check_faces.py` son MP4’te yedi karakterin iki andaki göz akı kutularını ve dört el pozunun görünür ten bölgelerini kaynakla karşılaştırır. Gözde konum ve genişlik/yükseklik farkını; elde ten-maskesi örtüşmesini ve avuç merkezi farkını raporlar. Gözlük, saç, kapak ve kontur ayrıca görsel incelenir. Renk eşiği ve doku maske ölçümünü etkiler; bunlar uyarlanmış örneklerin gerileme kontrolüdür, bağımsız genel kalite puanı değildir. Genç/anne yüzleri görsel incelemededir, 14 göz çifti sayısına dahil değildir.

`check_finish.py --revision v6` önceki 479 kaynak açık/kapalı ağız etiketini yeniden sınar; yeni bağımsız fonem testi değildir. `check_actions.py --revision v6` el teması, satır, et sıçraması, nazarlık ve dua fazlarının korunmasını denetler; v4'ün sabit hareket bölgeleri negatif kontroldür. Tarihsel v2–v5 görsellerini veya raporlarını v6 verisiyle ezme.

Finalden `review.py` ve iki referans için `studio.py compare` çıktısını yenile. `build_docs.py`, dört proje/global skill kopyası için `install.py both --update` ve `install.py both --global --update`, `check_release.py`, `check_docs.py`, `package.py`, `check_package.py` ile teslimi kapat. `film.qa.json` motor özeti, proje anahtarı ve hazırlık anahtarı güncel olmalı. Kaynak videolar arşive ham MP4 olarak konmaz; karşılaştırma ve kaynak ölçümlerini yeniden üretmek için kullanıcının kaynakları gerekir.

Görsel kabul, insan dinlemesi, temiz makine kurulumu, canlı Claude Code çağrısı ve bir saatlik gerçek render durumlarını ayrı tut. Referansa eşit kalite ancak buna uygun görsel kanıt varsa yazılır; başarılı teknik testler bu sonucu otomatik vermez.
