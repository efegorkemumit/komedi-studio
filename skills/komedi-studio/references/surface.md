# Parmak, saç ve ten — v7

Güncel çıktı `docs/surface.html`, sessiz v6 / v7 MP4 karşılaştırması `analysis/surface-v7/surface-review.mp4` içindedir. Yüz geometrisi için `faces.md`, eylemler için `actions.md`, ağız ve sabit doku temeli için `finish.md` okunur. Kaynak görüntü yalnız analiz ve karşılaştırmada kullanılır; film Canvas çizimidir.

## Azıcık jesti: şekil ve zaman ayrı kontrol edilir

`hand()` içindeki `pinch`, köşeli avuç, iki katlanan parmak, iç kıvrım çizgileri ve iki küçük boşluktan oluşur. Bu referanstaki boşlukların rengi ten veya parlak beyaz değildir: kaynakta görülen gri/kahve bölgeye yakın `#c09f89` kullanılır. Bu renk bu planın tasarımına aittir; farklı arka planlı yeni elde açık alan gerçekten arka planı gösteriyorsa dolgu yerine delik/katman sırası tasarla. Tek pikseli evrensel palet kabul etme.

Kalın iç çizginin boşlukları yutmadığını final MP4 yakın planında kontrol et. Avuç merkezini, dış silueti, iç konturu ve parmak boşluklarını ayrı değerlendir. Bir merkezin düzelmesi parmak çiziminin eşit olduğunu kanıtlamaz. V7 `check_surface.py` üç zamanda ten maskesini ve yedi kaynak kontur noktasına uzaklığı; parmak boşluklarının görünür piksel sayısını ayrıca raporlar. Maske renk ve çevredeki kol/kıyafetten etkilenebilir. V7 ölçümünde parmak bileşenleri avucun yatay sınırları içinde tutulur; yandaki benzer renkli arka plan parçaları dışlanır. Bu kural kaynak, korunmuş v6 ve v7 görüntüsüne birlikte uygulanır. Tarihsel v6 raporundaki üç farklı anı içermeyen el ortalamasıyla doğrudan karşılaştırma yapma.

Kaynak ikinci filmde el 90,4–90,8 saniyede kalkar; 91,1–92,6 saniyede konuşurken yukarı aşağı hareket eder. El kalktıktan sonra sabit tutmak bu eylemi eksik bırakır. 90,8–93,2 aralığındaki 72 kaynak karesinde görünür avuç merkezi ölçülür. Hareketli aralığa uydurulan yaklaşık 2,229 Hz yalnız tanılama bilgisidir; animasyon doğrudan ölçülmüş 30 fps `rightY` anahtarlarını kullanır. Öncesi/sonrası sabit duruşta sıkıştırma kaynaklı küçük oynamalar ayıklanır.

`analysis/surface-v7/pinch-source-motion.json` ölçümleri, etkin pencereyi ve avuç/bilek dönüşümünü tutar. Kaynak avuç merkezi ile çizim motorunun bilek ankrajı aynı değildir. Yeni el çiziminde bu farkı yeniden ölç: bu sürümde `palm_y - wrist_y = -1,7731` tasarım pikseli. `projects/reference-02/project.json → acting → narrator (90.4–93.2) → tracks.rightY` değerleri aktöre göre yereldir. İlk yükselmiş bilek yaklaşık `[430,522.595]`; v6'nın `[430,531]` sabit hedefi güncel değildir. Bu zaman/koordinatları başka hikâyeye aynen taşıma.

## Saç çizgileri

Sivri saçta ana saç kütlesi, dolu ön tutamlar ve tutamların açık konturları ayrı çizilir. Kesişen tek kapalı yol siyah yatay bir blok oluşturabilir; yalnız açık ince çizgiler ise tel gibi görünür. Dolgu ve kontur sınırını kaynakta ayrı izle, referans baş dönüşümünü tersine çevirerek dünya koordinatını yüzün yerel koordinatına aktar. Son karede hem normal ölçekte hem yakın planda kontrol et.

Kıvırcık gençte arka saç kütlesi ve ön kakül birlikte daraltılır; kulak üstünde yanlışlıkla açık ten üçgeni bırakma. Gözleri saç maskesini iyileştirmek için kaydırma. Anlatıcıda alın sınırı yumuşak eğriler ve sınırı aşan kısa saç çizgileriyle; sarışında tepe kıvrımı ve ön saç ayrı yollarla çizilir. Sarı saçın renk maskesi tenle karışabilir: mevcut sayısal koyu bölge kontrolü yalnız sivri saç, genç ve anlatıcı içindir; sarışın görsel incelenir.

## Ten rengi ve doku

Ten için `looks[id].skin` karaktere özel ayarlanır. `skinColors` kümesi `pigment()` içinde tenin gürültüsünü ayırır: paper profilinde 9, bold profilinde 2,5; kıyafet/dekorun mevcut 23/11 değerleri korunur. Yüzde çene maskesine kırpılmış multiply kâğıt katmanının alfa değeri 0,08'dir. Yanaklar sert iki elips yerine maskeye kırpılmış yumuşak radyal renk geçişidir. Doku karakterin yerel koordinatına bağlı kalır, zamana bağlı rastgelelik eklenmez.

Dokuz karakterde çizgi, saç, ağız ve yanak lekesinden uzak küçük bölgeler `skin-patches.json` içindedir. Anne farklı kadrajda olduğundan ayrı kaynak/çıktı kırpması vardır. Median RGB uzaklığı renk yakınlığını; maskeli yüksek frekans RMS farkı yerel doku yakınlığını izler. Gaussian sigma 2,5 sonrası bölge içi standart sapma ayrıca geniş renk dalgalanmasını ölçer. İlk 4 kuvvetli ten dokusu fazla düz görünmüş; 9 ile kısa kodlanmış prova tekrar incelenmiştir. Kenar/renk sapması 30'dan büyük pikseller ayrılır ve geçerli alan erozyonla daraltılır. Bu küçük, geliştirme sırasında kullanılan örnekler bağımsız kalite testi değildir. Işık, tüm yüz, tenin her karesi veya genel benzerlik hakkında tek başına sonuç vermez. Kodlanmış finalden ölç; önizleme ile codec renkleri farklı olabilir.

## GitHub sürümünü doğrulama

Bu kopyada v6 ve v7 çizimleriyle eski ağız verileri bulunur. `reports/local-study/` dizinindeki ölçümler özgün sesli, yerel çalışmadan gelir. Orijinal videolar gerektiren `check_surface.py`, `inspect_surface.py` ve `check_audio_sync.py` için önce eşleşen yerel kaynakları hazırla. Aşağıdaki kontroller paketteki dosyalarla çalışır. Sürüm karşılaştırmaları Windows'ta Arial kullanır.

```powershell
python tools/studio.py render --project reference-02 --start 90.4 --end 93.2
python tools/check_engine.py
python tools/check_motion.py
python tools/check_actions.py --revision v7
python tools/check_finish.py --revision v7
python tools/build_surface_review.py
```

Son MP4'te parmak aralıklarını ve elin yukarı aşağı hareketini izle. Ağız kontrolü 479 örnekte açık ve kapalı durumları ölçer. Bu sayı tek başına konuşmanın doğallığını göstermez.
