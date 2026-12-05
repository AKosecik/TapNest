# TapNest

Eski telefonu veya tableti, aynı Wi-Fi'deki bilgisayar için Stream Deck gibi kullanın:
uygulama açma, kısayol gönderme, ses ayarı ve mikrofon susturma.

## Kurulum

Python 3.11 veya üzeri gerekir. Komutlar proje klasöründe çalıştırılır.

**Mac**

```bash
python3.12 -m venv .venv
.venv/bin/pip install .
.venv/bin/python -m tapnest
```

**Windows** (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\pip install .
.venv\Scripts\python -m tapnest
```

> Windows tarafı henüz gerçek bir Windows bilgisayarda **denenmedi**.

Program açılınca ayar sayfası tarayıcıda açılır. Başka port için `--port 9000`,
sayfayı açmadan başlatmak için `--no-browser`. Kapatmak için Ctrl+C.

## İzinler

- **Mac:** Kısayol gönderebilmek için Sistem Ayarları > Gizlilik ve Güvenlik >
  Erişilebilirlik'ten, programı başlattığınız uygulamaya (ör. Terminal) izin verin.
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
