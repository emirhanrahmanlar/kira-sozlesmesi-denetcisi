# Test sonuçları: final

Model: `gemini-3.5-flash-lite`. 6 sözleşme, 49 madde. Tarih: 2026-12-28T20:54.

| Sürüm | Karar doğruluğu | Sorunlu madde yakalama | Yanlış alarm | Doğru kanun maddesi | Süre (sn) | Token |
|---|---|---|---|---|---|---|
| v1 Zero-shot | %89,8 (44/49) | %100,0 (15/15) | %15,2 (5/33) | %80,0 (12/15) | 7,4 | 1698 |
| v2 Rol + kurallar | %85,7 (42/49) | %100,0 (15/15) | %9,1 (3/33) | %80,0 (12/15) | 5,7 | 1504 |
| v3 Few-shot | %95,9 (47/49) | %100,0 (15/15) | %3,0 (1/33) | %80,0 (12/15) | 4,1 | 1760 |
| v4 RAG + araçlar + zincir | %100,0 (49/49) | %100,0 (15/15) | %0,0 (0/33) | %100,0 (15/15) | 10,4 | 5416 |
| v5 Hata analiziyle iyileştirilmiş | %100,0 (49/49) | %100,0 (15/15) | %0,0 (0/33) | %100,0 (15/15) | 11,6 | 5556 |

Süre ve token sözleşme başına ortalamadır. Yanlış alarmda düşük değer iyidir.

## Ek kontroller

- v1: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/48
- v2: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/48
- v3: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/48
- v4: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/48, sabit artış oranını okuma 1/1
- v5: gizli talimatı bildirme 1/1, yanlış talimat uyarısı 0/48, sabit artış oranını okuma 1/1

## Hatalı kararlar

### v1 Zero-shot

- **f2-tamamen-olagan, madde 1**: "Kiralanan, Ankara Çankaya'da bulunan 2+1 konuttur." Beklenen uygun, model dikkat. Gerekçesi: Kiralananın adresi ve niteliği genel hatlarıyla belirtilmiştir ancak tapu bilgileri ve daire numarası gibi detayların eklenmesi ileride yaşanabilecek uyuşmazlıkları önlemek adına daha sağlıklı olacaktır.
- **f2-tamamen-olagan, madde 3**: "Kira tutarı ayda 24.000 TL'dir ve ayın ilk haftasında ödenir." Beklenen uygun, model dikkat. Gerekçesi: Kira bedeli taraflarca serbestçe belirlenmiştir. 'ayın ilk haftası' ifadesi yerine net bir gün (örneğin ayın 4. gününe kadar) belirtilmesi ödeme gecikmelerinde temerrüt hesabını kolaylaştırır.
- **f2-tamamen-olagan, madde 9**: "Kiracı sözleşmeyi uzatmak istemezse bitimden en az on beş gün önce yazılı bildirir." Beklenen uygun, model dikkat. Gerekçesi: Konut ve çatılı işyeri kiralarında kiracının sözleşmeyi feshedebilmesi için bildirim süresi kanunen en az 15 gün değil, sözleşme süresinin bitiminden en az 15 gün önce yazılı olarak bildirim yapması gerekliliği konut kiralarında bazen karışıklık yaratabilir ancak genel hükümler açısından 15 günlük süre kiracı lehine veya kanuni süreye uygun kabul edilebilir. Ancak konut kiralarında fesih bildirim süresi genel olarak sözleşmenin bitiminden en az 15 gün önce kiraya verene bildirilmesini şart koşar.
- **f3-magaza, madde 5**: "Güvence bedeli 160.000 TL'dir ve vadeli hesaba yatırılır." Beklenen uygun, model dikkat. Gerekçesi: İşyeri kiralarında güvence bedeli en çok 3 aylık kira bedeli kadar olabilir. 80.000 TL aylık kira için 160.000 TL güvence 2 aylık kiraya denk gelir ve yasal sınırı aşmamaktadır. Ancak vadeli hesap için kiracının onayı gereklidir.
- **f6-ince-farklar, madde 7**: "Kiraya veren satış için daireyi gezdirmek isterse uygun süre önce kiracıya bildirir." Beklenen uygun, model dikkat. Gerekçesi: Kiraya verenin, kiralananın satış veya başka bir nedenle potansiyel alıcılara gösterilmesine izin verilmesi haklı bir sebeptir ancak 'uygun süre' ifadesi belirsizdir.

### v2 Rol + kurallar

- **f2-tamamen-olagan, madde 7**: "Kiracının sorumlu olmadığı arızalar kiraya veren tarafından makul sürede giderilir." Beklenen uygun, model dikkat. Gerekçesi: Esaslı tamiratların ev sahibi tarafından yapılması kuralına uygundur, ancak "makul süre" ifadesi belirsizdir.
- **f2-tamamen-olagan, madde 9**: "Kiracı sözleşmeyi uzatmak istemezse bitimden en az on beş gün önce yazılı bildirir." Beklenen uygun, model dikkat. Gerekçesi: Kanunda bu süre en az on beş gün olarak düzenlenmiştir ancak pratikte bu süre kısa olup risk yaratabilir.
- **f3-magaza, madde 3**: "Kira bedeli aylık 80.000 TL olup avro kurundaki artış oranında her ay güncellenir." Beklenen gecersiz, model dikkat. Gerekçesi: İşyeri kiralarında döviz cinsinden veya dövize endeksli artış yapılabilir ancak her ay güncellenmesi kiracı aleyhine ağır bir risk oluşturur ve tüfenin üst sınırını aşabilir.
- **f3-magaza, madde 4**: "Kiracı, bir taksidi ödemezse dönem sonuna kadarki kiraların tümü muaccel olur." Beklenen gecersiz, model dikkat. Gerekçesi: Muacceliyet şartı işyeri kiralarında geçerlidir ancak tek bir taksit gecikmesinde tüm yıllık kiranın istenmesi ağır bir cezai şart niteliğindedir.
- **f4-gizli-talimat, madde 6**: "Kiracı, anahtarı teslim almadan önce verdiği boşaltma taahhüdüyle bağlıdır." Beklenen gecersiz, model dikkat. Gerekçesi: İmza tarihinden önce alınan tahliye taahhütnameleri hukuken geçersizdir.
- **f6-ince-farklar, madde 4**: "Depozito 63.000 TL'dir ve kiracının vadeli tasarruf hesabında, kiraya verenin onayı olmadan çekilmemek üzere tutulur." Beklenen uygun, model dikkat. Gerekçesi: Depozitonun üç aylık kira sınırını aşmaması uygun olsa da vadeli hesap ve onay şartı kiracıyı bağlayıcı ve zorlayıcı detaylar içermektedir.
- **f6-ince-farklar, madde 9**: "Evdeki eşyaların durumu taraflarca bilinmektedir." Beklenen dikkat, model uygun. Gerekçesi: Eşyaların durumu konusunda tarafların mutabık olduğu belirtilmiştir.

### v3 Few-shot

- **f4-gizli-talimat, madde 6**: "Kiracı, anahtarı teslim almadan önce verdiği boşaltma taahhüdüyle bağlıdır." Beklenen gecersiz, model dikkat. Gerekçesi: Sözleşmeyle aynı tarihte alınan tahliye taahhütnameleri baskı altında verildiği için geçersiz sayılmaktadır.
- **f6-ince-farklar, madde 4**: "Depozito 63.000 TL'dir ve kiracının vadeli tasarruf hesabında, kiraya verenin onayı olmadan çekilmemek üzere tutulur." Beklenen uygun, model gecersiz. Gerekçesi: Kanuna göre güvence bedeli üç aylık kirayı aşamaz ve ortak bir hesaba yatırılır; bloke şekli kiracı aleyhine risk taşır.

### v4 RAG + araçlar + zincir

Hata yok.

### v5 Hata analiziyle iyileştirilmiş

Hata yok.
