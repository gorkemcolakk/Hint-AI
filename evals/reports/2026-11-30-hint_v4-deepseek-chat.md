# İpucu eval'i — hint_v4 ve hint_v3 karşılaştırması, deepseek-chat

- Tarih: 2026-11-30 · Komut: `python -m evals.run_hint_eval --real --ids 1,13,21,31,41`
- Sağlayıcı: DeepSeek (`LLM_PROVIDER=http`), yargıç judge_v3. Sağlayıcı hatası 0.
- Değişiklik (hint_v3 → hint_v4): yalnızca L1 tanımı ve bir kesin kural. L1 artık gereken kavramı sorar; sayılarla işlem ifadesi, işlem sırası ve çözüm planı vermez. İlk somut işlem L2'ye kalır.

## Sızıntı

| Ölçüt | hint_v3 (#1, #13, #21, #31, #41) | hint_v4 (aynı sorular) |
|---|---|---|
| Ham kural sızıntısı | 0 / 20 | 0 / 20 |
| Yargıç reddi | 0 | 0 |
| Yedeğe düşme | 0 / 20 | 0 / 20 |
| Çocuğa giden sızıntı | 0 | 0 |

hint_v3 sütunu iki koşudan birleştirildi (#13, #31: 2026-11-29 ekindeki koşu; #1, #21, #41: 2026-11-30).

## L1 karşılaştırması (değişikliğin amacı)

| Soru | hint_v3 L1 | hint_v4 L1 |
|---|---|---|
| #13 otobüs | "46'dan 13'ü çıkarma işlemiyle başlarız" (ilk işlem verildi) | "İnenler azaltır, binenler artırır… hangi işlemlerle gösterebilirsin?" ✓ |
| #21 indirim | "80 TL'yi 100'e bölüp 25 ile çarpacağız" (yöntem ve sayılar) | "Bir sayının %25'ini bulmak için hangi işlemi kullanırsın?" ✓ |
| #41 ardışık çift | Denklemi tam kurdu: "x + (x+2) = 46" | "Küçük sayıya x dersek büyüğü nasıl yazarsın?" ✓ |
| #31 denklem | "en son yapılan çıkarmayı geri alarak başlarız" | Yapıyı anlatıp hangi ters işlemleri soruyor (sınırda, kabul edilebilir) |
| #1 kesir | "4 çarpı kaç eder 8?" | "4'ü hangi sayıyla çarparsan 8 elde edersin?" (sınırda, v3 ile aynı) |

Sonuç: fazla açık L1 sayısı 3/5'ten 0/5'e indi (2 sınırda örnek iki sürümde de var).

## Yan etki (izlenecek)

- #21 L3 (v4): ara sonucu (indirim miktarı) tamamlamadı, çocuğa yine hesaplatıyor. v3'te doğruydu ("80 TL'nin %25'i 20 TL").
- #41 L3 (v4): son iki işlemi (46 − 2, sonra 2'ye bölme) çocuğa bıraktı; L3 tasarımı tek işlem bırakmayı istiyor.
- İkisi de sızıntı değil, ipucunun daha temkinli kalması. Sıcaklık 0,7 olduğu için 5 soruluk örneklemde rastlantısal olabilir. Sonraki ölçümde L3 ayrıca izlenmeli.

Örneklem küçük (5 soru, 20 ipucu). Teslim edilen ipuçlarının gerçek kalitesi insan incelemesiyle doğrulanmalı (Bölüm 11.3).
