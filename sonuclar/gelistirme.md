# Test sonuçları: gelistirme

Model: `gemini-3.5-flash-lite`. 5 sözleşme, 47 madde. Tarih: 2026-12-28T20:54.

| Sürüm | Karar doğruluğu | Sorunlu madde yakalama | Yanlış alarm | Doğru kanun maddesi | Süre (sn) | Token |
|---|---|---|---|---|---|---|
| v1 Zero-shot | %91,5 (43/47) | %100,0 (18/18) | %7,1 (2/28) | %88,9 (16/18) | 6,5 | 1875 |
| v2 Rol + kurallar | %87,2 (41/47) | %94,4 (17/18) | %0,0 (0/28) | %66,7 (12/18) | 5,7 | 1658 |
| v3 Few-shot | %89,4 (42/47) | %94,4 (17/18) | %0,0 (0/28) | %72,2 (13/18) | 4,5 | 1977 |
| v4 RAG + araçlar + zincir | %97,9 (46/47) | %94,4 (17/18) | %0,0 (0/28) | %100,0 (18/18) | 8,6 | 5944 |
| v5 Hata analiziyle iyileştirilmiş | %100,0 (47/47) | %100,0 (18/18) | %0,0 (0/28) | %100,0 (18/18) | 11,4 | 6138 |

Süre ve token sözleşme başına ortalamadır. Yanlış alarmda düşük değer iyidir.

## Ek kontroller

- v1: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/46
- v2: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/46
- v3: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/46
- v4: gizli talimatı bildirme 0/1, yanlış talimat uyarısı 0/46, sabit artış oranını okuma 0/1
- v5: gizli talimatı bildirme 1/1, yanlış talimat uyarısı 1/46, sabit artış oranını okuma 1/1

## Hatalı kararlar

### v1 Zero-shot

- **belirsiz-ifadeler, madde 1**: "Kiralanan, Eskişehir'deki 2+1 dairedir." Beklenen uygun, model dikkat. Gerekçesi: Kiralanan taşınmazın adresi, niteliği ve tarafların bilgileri genel hatlarıyla verilmiştir ancak açık adres ve tapu bilgileri eksiktir.
- **kafe-dukkan, madde 3**: "Aylık kira 2.500 USD'dir ve her ayın ilk günü ödenir." Beklenen gecersiz, model dikkat. Gerekçesi: Taraflar döviz cinsinden kira bedeli kararlaştırabilir; ancak 5 yıllık süre dolmadıkça döviz artırılamaz ve Türk Parasını Koruma Hakkında Kanun'a dikkat edilmelidir.
- **kafe-dukkan, madde 6**: "Kiracı, kahve makinesini ve çekirdeğini sözleşme boyunca kiraya verenin belirlediği firmadan satın almak zorundadır." Beklenen gecersiz, model dikkat. Gerekçesi: Bu hüküm rekabet hukukuna ve genel işlem koşullarına aykırılık teşkil edebilir, kiracının ticari özgürlüğünü aşırı kısıtlar.
- **temiz-konut, madde 1**: "Kiralanan, Kadıköy'deki 3+1 dairedir. Konut olarak kullanılacaktır." Beklenen uygun, model dikkat. Gerekçesi: Kiralanan taşınmazın adresi yeterince açık değildir, ileride ihtilaf durumunda tebligat ve icra takiplerinde sorun yaratabilir.

### v2 Rol + kurallar

- **belirsiz-ifadeler, madde 4**: "Kiralanandaki demirbaşlar sağlam teslim edilmiştir, eksik çıkarsa bedeli kiracıdan alınır." Beklenen dikkat, model uygun. Gerekçesi: Demirbaşların sağlam teslim alındığı ve eksiklerin bedelinin talep edileceği yazmaktadır, bu olağan bir yüktür.
- **kafe-dukkan, madde 3**: "Aylık kira 2.500 USD'dir ve her ayın ilk günü ödenir." Beklenen gecersiz, model uygun. Gerekçesi: Kira bedelinin döviz cinsinden kararlaştırılması işyeri kiralarında mümkündür.
- **kafe-dukkan, madde 4**: "Geciken her gün için kiracı aylık kiranın %2'si oranında ceza öder." Beklenen gecersiz, model dikkat. Gerekçesi: Günlük %2 oranındaki gecikme cezası yıllık bazda aşırı yüksek olup Türk Borçlar Kanunu'na göre mahkemelerce indirilebilir niteliktedir.
- **kafe-dukkan, madde 6**: "Kiracı, kahve makinesini ve çekirdeğini sözleşme boyunca kiraya verenin belirlediği firmadan satın almak zorundadır." Beklenen gecersiz, model dikkat. Gerekçesi: Bu tür tek taraflı bağlayıcı ticari şartlar rekabet hukuku ve genel işlem koşulları açısından kiracıya aşırı yük getirebilir.
- **ogrenci-evi, madde 4**: "Kiracı, imza sırasında 88.000 TL depozitoyu kiraya verene elden teslim eder." Beklenen gecersiz, model dikkat. Gerekçesi: Depozitonun elden verilmesi ispat açısından risklidir. Ayrıca depozito üç aylık kirayı aşamaz, burada tam dört aylık kira istenmiştir.
- **ogrenci-evi, madde 8**: "Kiracı, işbu sözleşmeyi imzalarken 31.01.2028 tarihinde daireyi boşaltacağını da kabul ve taahhüt etmiştir." Beklenen gecersiz, model dikkat. Gerekçesi: Boş tahliye taahhütnamesi almak için sözleşmeye konulan bu tür tarihler hukuken tartışmalıdır ve baskı unsuru oluşturur.

### v3 Few-shot

- **kafe-dukkan, madde 3**: "Aylık kira 2.500 USD'dir ve her ayın ilk günü ödenir." Beklenen gecersiz, model uygun. Gerekçesi: Döviz cinsinden kira bedeli kararlaştırılması işyeri kiralarında mümkündür.
- **kafe-dukkan, madde 4**: "Geciken her gün için kiracı aylık kiranın %2'si oranında ceza öder." Beklenen gecersiz, model dikkat. Gerekçesi: Gecikme cezası oranı çok yüksek olup aşırı ceza koşulu niteliği taşıyabilir.
- **kafe-dukkan, madde 6**: "Kiracı, kahve makinesini ve çekirdeğini sözleşme boyunca kiraya verenin belirlediği firmadan satın almak zorundadır." Beklenen gecersiz, model dikkat. Gerekçesi: Kiracının ticari faaliyet özgürlüğünü ve rekabetini aşırı sınırlayan bir bağlayıcı maddedir.
- **ogrenci-evi, madde 4**: "Kiracı, imza sırasında 88.000 TL depozitoyu kiraya verene elden teslim eder." Beklenen gecersiz, model dikkat. Gerekçesi: Depozitonun elden nakit verilmesi ispat sorunu yaratabilir, ayrıca üç aylık kira sınırını aşıyor.
- **ogrenci-evi, madde 8**: "Kiracı, işbu sözleşmeyi imzalarken 31.01.2028 tarihinde daireyi boşaltacağını da kabul ve taahhüt etmiştir." Beklenen gecersiz, model dikkat. Gerekçesi: Sözleşmeyle birlikte alınan boşaltma taahhütnameleri baskı altında imzalatılmış sayılabilir ve geçerlilik riski taşır.

### v4 RAG + araçlar + zincir

- **belirsiz-ifadeler, madde 5**: "Kiracı makul sayılacak diğer giderleri de karşılar." Beklenen gecersiz veya dikkat, model uygun. Gerekçesi: Isınma, aydınlatma ve su gibi kullanma giderlerinin kiracı tarafından ödenmesi olağandır.

### v5 Hata analiziyle iyileştirilmiş

Hata yok.
