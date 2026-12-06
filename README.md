# TapNest

Eski telefonu veya tableti, aynı Wi-Fi'deki bilgisayar için Stream Deck gibi kullanın:
uygulama açma, kısayol gönderme, ses ayarı ve mikrofon susturma.

## Kurulum

### Mac: uygulama (önerilen)

1. `TapNest.dmg` dosyasını açıp **TapNest**'i Uygulamalar klasörüne sürükleyin.
2. İlk açılışta Mac "açılamıyor" derse: Sistem Ayarları > Gizlilik ve Güvenlik > "Yine de Aç".
3. Menü çubuğunda 🪺 simgesi belirir. Menüden "Ayarları aç" ile ayar penceresini açın,
   "Oturum açılınca başlat" ile kendiliğinden başlamasını açın.

Python gerekmez. Tuş ayarları uygulamadan bağımsız saklanır; uygulamayı silmek onları silmez.
Eski betikle kurduysanız önce `kaldir-mac.command`'ı çalıştırın.

Kendiniz üretmek için: `pip install -e ".[app]"` sonra `packaging/build-mac.sh`
(çıktı: `dist/TapNest.dmg`).

### Betikle kurulum (Mac / Windows)

Gerekenler: **Python 3.11 veya üzeri** ([python.org](https://www.python.org/downloads/))
ve kurulum sırasında internet. Zip dosyasını açıp ilgili betiği çalıştırın.

| | Kur / güncelle | Kaldır |
|---|---|---|
| Mac | `kur-mac.command` | `kaldir-mac.command` |
| Windows | `kur-windows.bat` | `kaldir-windows.bat` |

Kurulumdan sonra TapNest arka planda çalışır ve oturum açılınca kendiliğinden başlar.
Ayar sayfası: <http://localhost:8765/editor>

- **Mac "açılamıyor" derse:** Sistem Ayarları > Gizlilik ve Güvenlik > "Yine de Aç".
- **Windows "bilgisayarınızı korudu" derse:** Ek bilgi > Yine de çalıştır.
- **Python kurarken (Windows):** "Add python.exe to PATH" kutusunu işaretleyin.

Her bilgisayarın tuşları ve eşleştirmesi ayrıdır.

> Windows tarafı henüz gerçek bir Windows bilgisayarda **denenmedi**; Windows için
> uygulama paketi de henüz yok.

Kurmadan elle çalıştırmak için: `python -m tapnest` (`--port 9000`, `--no-browser`;
menü çubuğu simgesi için `--tray-icon`).

## Tuşlar

Bir tuşa en fazla 10 uygulama bağlanabilir; tuşa basınca hepsi aynı anda açılır.
Ayar sayfasında uygulamaları onay kutusuyla işaretleyin.

## İzinler

- **Mac:** Kısayol gönderebilmek için Sistem Ayarları > Gizlilik ve Güvenlik >
  Erişilebilirlik'ten, Python'a (elle başlattıysanız Terminal'e) izin verin.
- **Windows:** Güvenlik duvarı sorarsa yalnızca **özel ağlar** için izin verin.

## Cihaz bağlama

1. Telefonda Safari ile ayar sayfasındaki adresi açın (veya QR kodu okutun).
2. Paylaş > **Ana Ekrana Ekle**.
3. Ana ekrandaki TapNest simgesinden açın ve eşleştirmeyi **orada** yapın
   (ana ekran uygulaması Safari'den ayrı depolama kullanır).
4. Ayar sayfasında "Eşleştirme kodu oluştur"a basıp kodu cihaza yazın.
5. Cihazda Ayarlar > Ekran ve Parlaklık > Otomatik Kilit: **Asla**.

Bilgisayarın IP adresi değişirse ana ekran kısayolu çalışmayabilir; `.local` adresini
kullanın ya da router'dan sabit IP verin.

## Güvenlik

- Ayar sayfası yalnızca bilgisayarın kendisinden açılır.
- Cihazlar yalnızca tanımlı tuşları ve ses/mikrofon komutlarını gönderebilir.
- Trafik ev ağında **şifresizdir** (HTTP). Güvenmediğiniz ağlarda çalıştırmayın.

## Bilinen sınırlar

Mac'te mikrofon susturma, giriş seviyesini sıfıra çeker; seviyeyi kendisi ayarlayan
toplantı uygulamaları bunu geçersiz kılabilir.

Kısayollarda, o anki klavye düzeninde değiştiricisiz bulunmayan noktalama tuşları
(ör. Türkçe Q'da `[ ] ; '`) listede görünmez. Düzeni değiştirirseniz programı yeniden başlatın.

## Geliştirme

```bash
.venv/bin/pip install -e '.[dev]'
.venv/bin/pytest
```
