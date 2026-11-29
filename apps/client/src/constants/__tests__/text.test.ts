import { upperTr } from '@/constants/text';

describe('upperTr', () => {
  it('Türkçe i/ı harflerini doğru büyütür', () => {
    expect(upperTr('Sorun · birinci dereceden denklem')).toBe('SORUN · BİRİNCİ DERECEDEN DENKLEM');
    expect(upperTr('Kısmi adım')).toBe('KISMİ ADIM');
    expect(upperTr('Strateji')).toBe('STRATEJİ');
  });
});
