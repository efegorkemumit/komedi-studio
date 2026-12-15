# Oyunculuk ve hareket izleri

> Bu belge geliştirme geçmişini anlatır. Kaynak videolar ile bazı eski test dosyaları yerel arşivde tutulur. GitHub paketinde çalışabilen kontroller için [v7 rehberini](surface.md) aç.

Bu kaynak, `engine/studio.js` motorunun çalışan v2 arayüzünü açıklar. Stüdyo kökünü kurulu skill yanındaki `project.location.json` üzerinden bul. Film örneklerinin bütün proje dosyaları stüdyo paketindedir; skill ZIP tek başına motor veya medya içermez.

## Zaman ve öncelik

Projenin `acting` listesi hem referans akışlarında hem `scene-timeline` modunda okunur. Her kayıt `actor`, `start`, `end`, isteğe bağlı `pose` ve `tracks` taşır. Aralık `[start,end)` biçimindedir; zamanlar bölümün mutlak saniyeleridir. Sonraki kayıt önceki alanı ezer. Önce sahne pozu, sonra oyunculuk kaydı uygulanır. Kesme 55.666666 saniyedeyse sınırı 55.667 diye yuvarlamak ilk karede eski poza dönüşe yol açabilir; kare numarası / 30 kullan.

```json
{
  "actor": "narrator", "start": 0, "end": 5,
  "pose": {
    "left": "chest", "right": "chest",
    "leftMotion": {"from": "rest", "start": 2.4, "end": 2.8},
    "rightMotion": {"from": "rest", "start": 2.4, "end": 2.8}
  },
  "tracks": {
    "deadpan": [{"t":0,"value":1},{"t":2.4,"value":1},{"t":2.8,"value":0}],
    "look": [{"t":0,"value":0},{"t":3.5,"value":0},{"t":3.8,"value":1}],
    "headTilt": [{"t":0,"value":0},{"t":2.8,"value":-0.035},{"t":3.2,"value":0}]
  }
}
```

Bu parça bir iz örneğidir, tam proje değildir. Dil örnekleri tam `scene-timeline` dosyalarıdır. İz anahtarları `{t,value,ease}` kullanır; `ease` önceki anahtardan sonraki anahtara uygulanır: varsayılan smoothstep, `linear` veya `hold`. Doğal bekleyiş için aynı değeri iki zamanda tut. Her konuşma hecesine rastgele baş sallama ekleme.

## Yüz alanları

| Alan | Değer ve etki |
| --- | --- |
| `look`, `lookY` | -1…1, yatay/dikey bakış |
| `headTilt` | Radyan; boyun çevresinde baş eğimi |
| `headX`, `headY` | Yerel tasarım pikseli; gövde ve ayaktan bağımsız |
| `deadpan` | 0…1, üst göz kapağını indirir |
| `blink`, `squint` | 0…1, kırpma / göz kısma |
| `browRaise`, `browAngle`, `browAsym` | Kaş yüksekliği, açısı, asimetrisi |
| `worry`, `wide` | 0…1, kaygılı kaş ve genişleyen göz / küçülen göz bebeği |
| `smile` | -1…1; kapalı ağız çizgisi ve konuşma köşeleri |
| `laugh` | 0…1, göz kısma ve gülme ağzı; sessiz gülme pozunda da çalışır |
| `shock` | 0…1, yuvarlak şaşkınlık ağzı; kaygılı gözle birlikte kullan |

Doğal konuşma `mouth.json` üzerinden gelir. Yeni sesin yaklaşık izinde `pose.mouth` bilinçli sessiz bekleyiş için kullanılabilir. V3/v4 referans üretiminde `measured: true` kaynak ölçümü, `pose.mouth`, `laugh` ve `shock` ağız zorlamasından önceliklidir. Gülmenin göz ve kaş etkisi sürer. `laugh` ve `shock` sesli hece hizalaması değildir. Kaynakta olmayan gülme sesi veya nefes üretildiğini iddia etme. Ayrıntılar: [ağız yöntemi](finish.md); güncel eylemler için [v5](actions.md).

## Kollar ve temas

Pozlar: `rest`, `up`, `raised`, `point`, `open`, `plead`, `cross`, `chest`, `temple`, `hip`. `up` parmaklı, `raised` yumruklu kaldırmadır. Her iki el için `<side>Motion`, `<side>Target`, `<side>X/Y`, `<side>Hand`, `<side>Angle`, `<side>Bend` vardır; side `left` veya `right` olur.

`leftMotion: {from:"rest",start:4.6,end:5.03,control:[-300,-400]}` örneğinde control, yerel bilek yolunun ikinci derece Bézier kontrol noktasıdır. Kontrol verilmezse kaldırma pozları dışarıdan yay kullanır; diğerleri düz geçiş kullanır. `Angle` radyandır: sağa işaret +π/2, sola -π/2. `leftX/Y` sayısal izleri özel hedefin üzerine uygulanır, sonra geçiş hesaplanır.

Standart ayakta aktörün kökü ayak tabanıdır. Omuz konumu karakterin `shoulder`, `bodyY + 33` ölçülerinden gelir. Döndürülmemiş ve çevrilmemiş aktörde dünya hedefi için yerel bilek = `(hedef - aktör konumu) / ölçek`. Döndürme/çevirme varsa ters dönüşüm kullan; `window.motionInfo()` çizimle aynı dönüşümden dünya omuz/bilek koordinatlarını raporlar. Parmak uçlarıyla bilek hedefini karıştırma.

Standart ±1 dirsek dalında kemik boyları sabittir. V5 özel önden kaldırmasında ara `Bend` değerleri önkolun 2D izdüşümünü kısaltır; bu istisna [eylem rehberinde](actions.md) açıklanır. Çözücü hedefi sınırlar; bu nedenle göze makul gelen bir el yine de hedefe ulaşmamış olabilir. `reach_error` sıfır olmalı. Yüz çakışması geometrik testten ayrıca görsel olarak denetlenir. Yüksek kol pozu için hedefi erişimin dışına taşımak yerine sahneleme veya karakter oranlarını düzenle.

`posture: kneel/sit` özel bacak çizimini kullanır. Diz çöken aktörün `rightProp: ring` nesnesi çözülen bileği izler. Yer değiştiren omuz sahnesi iki ayak için ayrı basış geçişi kullanır; bu örnek genel amaçlı yürüyüş motoru değildir. Baş hareketinde ayak kökünü kaydırma.

## Kanıt ve sınırlar

1. Korunan önceki sürüm ile kaynak ve yeni sürümü aynı mutlak zamanlarda örnekle. Kesmeleri ayrı kontrol et; yanlış plandaki doğru mimik eşleşmiş sayılmaz.
2. Elin yüzün içinden geçişi, kolun erişimi, omuz teması, ayak kayması, kapanan gözün çizgisi, panik ağzının örtü altında kalması ve nesnelerin elden kopmasını son MP4’te ara.
3. `tools/check_motion.py` v2 örneklerinde 4.962 kareyi tarar. Hızlı hareket ile ani sıçramayı ayırmak için kare sınırının iki yanında 0,2 ms farkla da örnek alır. Eşikler mevcut iki filmin tarama sınırlarıdır, evrensel kalite ölçütü değildir.
4. `tools/review.py` teknik ses ölçümü ve son kareleri üretir. `tools/build_motion_review.py` kaynak / önce / sonra üç sütunlu kısa video oluşturur; eski filmler `analysis/motion-v2/baseline` altında gerekir ve kaynak ZIP’e tam eski filmler dahil değildir.

V2; parmak yolu, çapraz kollar, omuz teması, bakış değişimi, gülme ve panik pozlarında doğrulanan iyileştirmedir. Çizgi/doku ve bazı beden oranları kaynaktan farklıdır. Ağız izi kelime içindeki harflerden yaklaşık çıkar; fonem doğrulaması ve gerçek dinleme kabulü yoktur. Bu kayıtları otomatik olarak “referans kalitesi eşit” durumuna çevirmeyin.
