# ASTRA AI — MEXC EDITION (Prototype 0.1)

## Bu sürüm ne yapar?
- MEXC USDT perpetual/swap piyasalarını CCXT ile okur.
- Seçilen sayıda pariteyi OHLCV mumları üzerinden tarar.
- EMA50/EMA200, RSI, MACD ve hacim ortalamasını hesaplar.
- Basit, açıklanabilir LONG/SHORT/BEKLE puanı üretir.
- Yalnızca yerel oturumda sanal işlem kaydı tutar.

## Güvenlik ve sınırlar
- API key/secret istemez.
- Gerçek emir göndermez; gerçek bakiye veya PnL hesaplamaz.
- Balina takibi ve LLM tabanlı ajanlar henüz ekli değildir.
- İlk tarama sembolleri alfabetik sıradaki uygun piyasalardan alınır; likidite sıralaması değildir.
- Sinyal eşikleri eğitim/deneme amaçlıdır, kârlılık garantisi yoktur.

## Çalıştırma
Python 3.10+ önerilir.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Uygulama açılınca terminalde görünen yerel adresi tarayıcıda açın. Telefonda kullanmak için uygulamanın internete açık bir sunucuya dağıtılması gerekir; yalnızca telefona dosya indirmek tek başına sürekli çalışan bot oluşturmaz.

## Sonraki geliştirme adımları
1. Likiditeye göre ilk 100 USDT swap paritesini seçme.
2. Gerçek zamanlı WebSocket fiyat akışı.
3. Stop/TP tetiklerini ve sanal PnL'yi mum/fiyat akışıyla simüle etme.
4. AI API entegrasyonu ve ikinci ajan denetimi.
5. Kullanıcı onayı, emir önizleme ve güvenli MEXC trade API entegrasyonu.
