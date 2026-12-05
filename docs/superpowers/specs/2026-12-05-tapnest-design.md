# TapNest: Tasarım Belgesi

Tarih: 2026-12-05 · Durum: onay bekliyor · Boyut: proje

"(benim kararım)" işaretli maddeleri sen söylemedin, ben belirledim. Değiştirebilirsin.

## Amaç ve neden

Eldeki eski iPhone veya tableti, ayrı bir cihaz satın almadan Stream Deck gibi kullanmak. Dokunulan tuş, aynı ağdaki bilgisayarda bir iş yapar. Hem Windows hem Mac desteklenir.

Başarı ölçütü: eski cihazda ana ekrandan TapNest açılır, bir tuşa dokunulunca iş fark edilir bir gecikme olmadan bilgisayarda gerçekleşir.

## Kapsam

İlk sürümde olanlar:

- Uygulama açma.
- Klavye kısayolu gönderme.
- Sistem ses seviyesi: altta sabit sürgü ve sesi kapatma.
- Mikrofonu susturma: altta sabit tuş, kapalıyken kırmızı.
- Tuşların bilgisayardaki ayar sayfasından eklenmesi, düzenlenmesi, sıralanması ve silinmesi.
- Birden fazla cihaz (telefon ve tablet), hepsi aynı tuşları gösterir.

İlk sürümde olmayanlar:

- Cihaz başına ayrı panel.
- OBS, toplantı uygulaması gibi özel entegrasyonlar.
- Tek tuşta birden fazla adım (makro).
- Açık uygulamaya göre otomatik sayfa değiştirme.
- Özel resim simgeleri (emoji kullanılır).
- Kurulum paketi, sistem tepsisi simgesi, açılışta otomatik başlatma.
- İnternet üzerinden uzaktan erişim.

Başarısız sayılacağı durumlar:

- Ağdaki eşleşmemiş biri komut gönderebiliyorsa.
- Telefon, tanımlı tuşlar dışında bilgisayarda keyfi bir şey çalıştırabiliyorsa.
- Eski cihazda sayfa açılmıyorsa.

## Yaklaşımlar

| Yaklaşım | Artısı | Eksisi |
|---|---|---|
| **Tarayıcı paneli (seçilen)** | Eski cihazlarda çalışır, mağaza ve geliştirici hesabı gerekmez | Ekran kilidi elle ayarlanır, dokunsal geri bildirim yok |
| iOS uygulaması + bilgisayar programı | Ekranı açık tutar | Ücretsiz hesapta 7 günde bir yeniden kurulum, eski iOS sorunları |
| Hazır program (Touch Portal, Companion) | Hemen kullanılır | Kendi uygulaman olmaz |

Tarayıcı paneli, istenen dört işi en az engelle karşıladığı için seçildi.

## Yapı

Tek bir program bilgisayarda çalışır ve üç şey sunar: panel sayfası (cihazlar için), ayar sayfası (bilgisayar için) ve ikisini canlı güncel tutan bağlantı.

### Panel (telefon / tablet)

```
┌───────────────────────────────┐
│ [🌐]  [💻]  [🎵]  [📋]  [📌]  │
│ [📸]  [  ]  [  ]  [  ]  [  ]  │
│ [  ]  [  ]  [  ]  [  ]  [  ]  │
│             ● ○ ○             │
│ 🔊 ▓▓▓▓▓▓░░░░        [🎙️ Açık] │
└───────────────────────────────┘
```

- Sayfalar yana kaydırılarak değişir.
- Sayfa başına en fazla 15 tuş. Yatayda 5×3, dikeyde 3×5. (benim kararım)
- Tuşa dokununca kısa bir görsel tepki olur. İş başarısızsa tuşta uyarı ve sebebi görünür.
- Bağlantı koparsa ekranda belirtilir ve kendiliğinden yeniden bağlanılır.
- Ses seviyesi veya mikrofon bilgisayardan değiştirilirse panel yaklaşık bir saniye içinde güncellenir.
- Safari'de "Ana Ekrana Ekle" ile tam ekran açılır.

### Ayar sayfası (bilgisayar)

- Yalnızca bilgisayarın kendisinden açılır, ağdan erişilemez. (benim kararım)
- Tuş: isim, emoji, tür (uygulama aç / kısayol gönder) ve hedef.
- Uygulama, bilgisayarda bulunan uygulamaların listesinden seçilir. Listede yoksa yolu elle girilir.
- Kısayol, değiştirici kutuları (Ctrl, Alt/Option, Shift, Cmd/Win) ve bir ana tuş seçilerek tanımlanır. Böylece tarayıcının kendine ayırdığı kısayollar da tanımlanabilir. (benim kararım)
- Sayfa ekleme, silme ve tuşların sırasını değiştirme.
- Panelin adresi ve QR kodu, eşleştirme kodu, bağlı cihazların listesi ve eşleşmeyi kaldırma.
- Kayıt sonrası bağlı cihazlar anında güncellenir.

### Eşleştirme ve güvenlik

- Yeni cihaz, ayar sayfasında görünen 6 haneli kodu girer ve kalıcı bir anahtar alır. Kod tek kullanımlıktır, kısa sürede geçersiz olur ve yanlış denemeler sınırlandırılır. (benim kararım)
- Cihaz yalnızca tuş kimliği ve ses/mikrofon komutu gönderir. Ne çalıştırılacağı bilgisayardaki kayıttan okunur.
- Ayar sayfası, başka web sitelerinin ona istek göndermesine karşı korunur (Host ve Origin denetimi).
- Sınır: trafik ev ağında şifresizdir (HTTP). Güvenilmeyen ağlarda kullanılmamalıdır.

### Teknik seçimler (benim kararım)

- **Python 3.11+**, tek kod tabanı. Web ve canlı bağlantı için `aiohttp`.
- Kısayol gönderme için `pynput`.
- Ses ve mikrofon: Mac'te `osascript`, Windows'ta `pycaw`.
- Sisteme özel işler tek bir arayüzün arkasında, Mac ve Windows için ayrı modüllerde durur.
- Arayüzler düz HTML/CSS/JavaScript, derleme adımı yok. Hedef iOS 12 ve üzeri Safari.
- Ayarlar kullanıcı klasöründe bir JSON dosyasında saklanır.
- Program bir komutla başlatılır; varsayılan port 8765.

## Bilinen kısıtlar

- Mac'te kısayol göndermek için Erişilebilirlik izni gerekir. İzin yoksa program bunu açıkça söyler.
- Mac'te mikrofon susturma, giriş seviyesini sıfıra çekip eski değeri geri yükleyerek yapılır. Giriş seviyesini kendisi ayarlayan uygulamalar bunu geçersiz kılabilir. Bazı ses cihazları seviye ayarına izin vermez; bu durumda panel "desteklenmiyor" gösterir.
- Cihazda ekranın kapanmaması için "Otomatik Kilit: Asla" elle ayarlanır.
- Ana ekrana eklenen sayfa Safari'den ayrı depolama kullanabilir. Eşleştirme ana ekrandaki simgeden yapılmalıdır.
- Bilgisayarın ağ adresi değişirse ana ekrandaki kısayol çalışmayabilir. Mümkünse `bilgisayar-adi.local` adresi gösterilir, yoksa router'da sabit IP gerekir.
- Windows güvenlik duvarı ilk çalıştırmada izin isteyebilir.

## Doğrulama

- Ortak mantık (ayar kaydı, eşleştirme, komut yönlendirme) otomatik testlerle.
- Mac'te gerçek deneme.
- Panelin gerçek eski cihazda denenmesi (senin yapman gerekecek).
- **Windows tarafı bu Mac'te doğrulanamaz.** Bir Windows bilgisayarda denenene kadar "denenmedi" sayılır.

## Yapana bırakılanlar

Renkler ve görsel ayrıntılar, dosya yapısı, mesaj biçimi, ayar dosyasının şeması.
