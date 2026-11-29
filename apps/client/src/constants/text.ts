/**
 * Türkçe büyük harf: "i" → "İ", "ı" → "I".
 * CSS/React Native textTransform: 'uppercase' dil bilmediği için "birinci"yi "BIRINCI" yapar.
 */
export function upperTr(text: string): string {
  return text.replace(/i/g, 'İ').replace(/ı/g, 'I').toUpperCase();
}
