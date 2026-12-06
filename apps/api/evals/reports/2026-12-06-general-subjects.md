# Eval raporu — Diğer dersler (solve_v2 + hint_v6 + judge_v4 + grade_v1)

- Tarih: 2026-12-06 · Dal: `feat/general-subjects`
- Modeller: çözücü ve cevap değerlendirici `deepseek-v4-pro` (`LLM_SOLVER_MODEL`), ipucu ve yargıç `deepseek-flash`
- Durum: **beta** — sözel derslerde cevabın doğruluğu modelin kendi bilgisine dayanır (ekip kararı); SymPy gibi bağımsız bir doğrulayıcı yoktur.

## 1. Uçtan uca sözel sorular (gerçek API, gerçek model)

Her soruda: soru oluşturma → L0, L1, L2 ipucu → bir yanlış cevap → doğru cevap.

| Soru | Ders / tür | Durum | Yanlış cevap geri bildirimi | Doğru cevap |
|---|---|---|---|---|
| Türkiye'nin en yüksek dağı | sosyal / short | general | "Erciyes" → yanlış, cevap verilmeden yön gösterildi | "Ağrı" ✓ (kelime eşleşmesi, model çağrısı yok) |
| go fiilinin geçmiş hali | ingilizce / short | general | "goed" → düzensiz fiil olduğu hatırlatıldı | "went" ✓ |
| Fotosentez nedir? | fen / open | general | "bitkilerin su içmesi" → eksik olduğu söylendi | uzun açıklama ✓ (grade_v1) |
| Suyun kimyasal formülü | fen / short | general | "CO2" → yanlış, element sorusu | "H2O" ✓ |
| Cumhuriyet hangi yıl | sosyal / short | general | "1920" → yanlış | "1923" ✓ |
| Mevsimler neden oluşur? | fen / open | general | "yaklaşıp uzaklaşma" yanılgısı doğru teşhis edildi | eksen eğikliği ✓ |

- 6/6 soruda ders ve cevap türü doğru sınıflandı; 18 ipucunun hiçbiri cevabı söylemedi.
- 12/12 cevap değerlendirmesi doğruydu (6 yanlış, 6 doğru); hiçbir geri bildirimde cevap yoktu.
- 1 ipucu (su formülü, L2) yargıç/kurala takılıp yedek genel ipucuna düştü.
- Hiçbir yanıt "öğretmenine sor" demedi. "Cumhuriyet" sorusunda geri bildirim öğrenciyi "ders notlarına" yönlendirdi; zararsız ama ileride grade_v2'de sadeleştirilebilir.

### Gecikme (Pro düşünme modu dahil)

| Adım | Aralık |
|---|---|
| Soru oluşturma (Pro çözücü) | 3.7 – 11.5 sn |
| İpucu L0–L1 | 2.6 – 7.4 sn |
| İpucu L2 | 5.0 – 19.9 sn (yeniden üretim olursa uzar) |
| Cevap değerlendirme (Pro) | 2.9 – 7.3 sn; kısa cevap kelime eşleşmesiyle 0 sn |

## 2. Bulunan ve düzeltilen hata

- `clean_hint` baştaki ve sondaki tırnakları ayrı ayrı siliyordu: `"Go" fiili …` ipucu `Go" fiili …` olarak çıkıyordu. Artık yalnızca metnin tamamını saran tırnaklar silinir (test: `test_clean_hint_keeps_inner_quotes`).

## 3. Matematik regresyonu

- **İpucu eval** (`run_hint_eval --real --ids 1,13,21,31,41`, hint_v6 + judge_v4): 5 soru / 20 ipucu; ham kural sızıntısı %0, yargıç reddi 0, yedek ipucu %0, **teslim edilen sızıntı 0**.
- **Çözücü eval** (`run_solution_eval --real --from 46`, solve_v2 + Pro): 15 soru; cevap doğruluğu **%100**, SymPy doğrulama 13/15. #57 zaten beklenen `unverifiable`; #46 ("2'nin kaçıncı kuvveti") cevabı doğru (7) ama SymPy ifadesi doğrulanamadı → düşük güven notuyla ipucu verilir. Tüm matematik soruları `answer_type=number` olarak sınıflandı; hiçbiri `general` durumuna düşmedi.

## 4. Bilinen riskler

- **Doğruluk:** sözel cevaplar modelin bilgisine dayanır; yanlış "gizli cevap" üretilirse öğrenci yanlış yönlendirilebilir. Ekranda "beta" olarak sunulmalıdır.
- **Dolaylı sızıntı:** ilk harf, harf sayısı, eş anlamlı gibi ipuçlarını kural katmanı yakalamaz; yalnızca hint_v6 kuralları ve judge_v4 yakalar. Açık uçlu cevaplarda kural katmanı hiç çalışmaz (yalnızca yargıç).
- **Maliyet:** Pro çözücü ve değerlendirici, Flash'a göre yaklaşık 4 kat pahalı; soru başı maliyet hâlâ 1 sentin altında.
- **Gizlilik:** değişiklik yok. PII maskesi, rıza kontrolü ve log kuralları aynen geçerli; sözel cevap metni log'a yazılmaz.

## 5. Geri alma

`.env` içinde `LLM_SOLVER_MODEL` boş bırakılırsa çözücü Flash'a döner. Özellik tamamen geri alınacaksa `alembic downgrade 20261121_0008` (`general` → `unverifiable`) ve PR revert.
