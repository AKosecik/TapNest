# Bir tuşla birden çok uygulama açma (kısa tasarım)

## Amaç
Tek tuşa basınca birkaç uygulamanın aynı anda açılması (ör. Safari + Notlar + Takvim).

## Hedefler
- Uygulama tuşu `target` yerine `targets` listesi taşır (en fazla 10, tekrarsız).
- Eski ayar dosyaları açılışta otomatik dönüşür: `target: "X"` → `targets: ["X"]`.
- Basılınca tüm uygulamalar paralel açılır; biri açılamazsa kalanlar yine açılır ve
  cihaza hangisinin sorunlu olduğu bildirilir.
- Ayar sayfasında uygulamalar listesinde **onay kutusuyla** işaretlenir (yol yazmak
  gerekmez). Listede sistem uygulamaları da (Notes, Reminders, Calendar, Photos…) bulunur.
  Seçilenler arama süzgecinden bağımsız korunur. Elle yol ekleme seçeneği kalır.

## Hedef dışı
Uygulama ile kısayolu aynı tuşta karıştırmak, açılış sırası/gecikmesi, yerelleştirilmiş
(Türkçe) uygulama adları (adlar sistemdeki dosya adıyla gösterilir, ör. "Notes").

## Yaklaşımlar
Tek mantıklı yol: mevcut `app` türünü listeye genişletmek. Yeni bir tür (`apps`) eklemek
göç ve çift kod getirirdi; kısayolla karışık eylem listesi kapsamı büyütürdü.

## Sınırlar / kararlar (benim)
- Cihaza giden görünümde hedefler yine yoktur (güvenlik değişmez).
- Boş liste geçersizdir ("en az bir uygulama").
