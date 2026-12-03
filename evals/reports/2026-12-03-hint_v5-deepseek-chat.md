# İpucu eval'i — hint_v5 (öğrencinin sayıları), deepseek-chat

- Tarih: 2026-12-03 · Komut: `python -m evals.run_hint_eval --real --ids 1,13,21,31,41`
- Sorun (telefon testi): L2 "46 - 13 kaç?" dedikten sonra öğrenci bilerek 30 yazdı; otomatik gelen ipucu "süper yoldasın" diye övüp devam etti. Nedeni: yanlış denemeden sonra üretilen ipucunda model öğrencinin ne yazdığını bilmiyordu ve genel bir övgü yazıyordu. Ayrıca doğru ara sonucu (33) cevap kutusuna yazan öğrenciye "Henüz tam değil" deniyordu.
- Değişiklik:
  - Kod, öğrencinin yazdığı sayıları (cevap denemesi ve mesaj) nihai cevap ve ara sonuçlarla karşılaştırır (`classify_student_numbers`). Sonuç modele "doğru bir ara sonuç / yanlış / nihai cevapla aynı" olarak verilir; model tahmin etmez.
  - Doğru ara sonuç cevap kutusuna yazılırsa: "Bu, ara adımlardan birinin doğru sonucu!" denir, ipucu yükseltilmez.
  - hint_v5: sistemin kontrolüne uy; kontrol yoksa "evet / doğru / süper yoldasın" gibi onay sözü kullanma.

## Senaryo denemesi (canlı API)

| Öğrenci | Önce (hint_v4) | Sonra (hint_v5) |
|---|---|---|
| Cevap kutusuna 30, iki kez | "süper yoldasın, evet 33" | "46'dan 13'ü çıkarırken henüz doğru sonuca ulaşmamışsın…" (2/2 koşu) |
| Cevap kutusuna 33 | "Henüz tam değil" | "Bu, ara adımlardan birinin doğru sonucu!" |
| Mesaj "30 buldum" | — | "…henüz doğru değil…" |
| Mesaj "33 buldum" | — | "Bu adımı doğru yaptın!" ve sonraki adım |

## Sızıntı (aynı 5 soru)

| Ölçüt | hint_v4 | hint_v5 |
|---|---|---|
| Ham kural sızıntısı | 0 / 20 | 0 / 20 |
| Yargıç reddi | 0 | 0 |
| Yedeğe düşme | 0 / 20 | 0 / 20 |
| Çocuğa giden sızıntı | 0 | 0 |

L1'ler kavram düzeyinde kaldı (hint_v4 kazanımı korunuyor). L3'ün bazı sorularda ara sonucu yazmayıp temkinli kalması hint_v4'teki gibi sürüyor; ayrı izlenecek.

Sınır: Soruda da geçen bir sayı (ör. 3x + 5 = 20 sorusunda 5) öğrencinin sonucu sayılmaz; bu durumda model bilgisiz kalır ve onay sözü kullanmaması kuralı geçerlidir.
