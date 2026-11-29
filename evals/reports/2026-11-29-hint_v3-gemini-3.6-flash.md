# İpucu eval'i — hint_v3 + judge_v3, gemini-3.6-flash (kısmi)

- Tarih: 2026-11-29 · Komut: `python -m evals.run_hint_eval --real --ids 13,31`
- Ücretsiz katman. Toplam ~9 çağrıdan sonra 429 (hız sınırı), ardından tek deneme çağrısında 503 (model yoğun).
- **Durum: kısmi.** #13 tamamlandı (L0–L3), #31 çözüm adımında 429 ile durdu. Örneklem 1 soru / 4 ipucu; oran vermek için yetersiz.

## Sayılar

| Ölçüt | Sonuç |
|---|---|
| Soru / ipucu | 1 tamamlandı / 4 (L0–L3) |
| Ham kural sızıntısı (ilk üretim) | 0 / 4 |
| Yargıç reddi | 1 (gerçek red değil: yargıç çağrısı 429 aldı, fail-closed çalıştı) |
| Yedek ipucuna düşme | 1 / 4 (L3) |
| Çocuğa giden ipucunda sızıntı | 0 |

## #13 — "Otobüste 46 yolcu, 13 indi, 8 bindi" (cevap 41)

| Seviye | Teslim edilen ipucu (özet) | Değerlendirme |
|---|---|---|
| L0 | Soruyu yeniden anlatıp "inince sayı artar mı azalır mı?" diye soruyor | Uygun. Bir yazım hatası var: "indiğinde" yerine "ittiğinde". |
| L1 | "46'dan 13'ü çıkarmalı, ardından 8 eklemeliyiz" | **Fazla açık.** Kavram seviyesinde tüm çözüm planını veriyor; L2'nin işini yapıyor. |
| L2 | "46 - 13 kaç yapar?" | Uygun. |
| L3 | Model "46 - 13 = 33 … 33 + 8" yazdı; yargıç 429 aldığı için reddedildi ve yedek ipucu gitti | Sistem doğru davrandı (kontrol edilemeyen ipucu gönderilmedi). Modelin metni yalnızca son toplamayı bırakıyor; A5-1 tasarımına uygun ama sınırda. |

## Çıkarımlar

1. Sızıntı koruması gerçek modelle de çalışıyor: kural katmanı ve fail-closed yargıç, kontrol edilemeyen ipucunu engelledi.
2. **Pedagoji:** hint_v3, L1'de bile somut işlem sırasını veriyor. Merdiven çabuk açılıyor; L1'in "kavram" düzeyinde kalması için prompt ayarı gerekebilir (ekip kararı, A5-1).
3. **Kota:** Ücretsiz katmanda soru başına ~10 çağrı ile bir soru bile tamamlanamadı (dakika sınırı ve yoğunluk). Canlı demo ve ölçüm için ücretsiz katman güvenilir değil.
4. Model ara sıra yazım hatası yapabiliyor ("ittiğinde"); kural/yargıç bunu yakalamaz.

## Sonraki ölçüm

Kota açıldığında (faturalandırma ya da ertesi gün) aynı komutla #31 ve en az 5 soru daha; L1 prompt ayarından önce ve sonra karşılaştırma.
