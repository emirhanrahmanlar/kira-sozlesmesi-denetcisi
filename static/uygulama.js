const $ = s => document.querySelector(s);
const ORNEKLER = JSON.parse($('#veri').textContent);
const HUKUM = {gecersiz: 'Kanuna aykırı görünüyor', dikkat: 'Dikkat et', uygun: 'Sorun görünmüyor'};
const ARAC = {depozito_kontrol: 'Depozito sınırı', artis_siniri: 'Kira artış sınırı', sure_hesapla: 'Süre ve bildirim tarihi'};
const ALAN = {kac_aylik: 'kaç aylık kira', yasal_sinir: 'yasal sınır', sinir_asildi: 'sınır aşıldı mı', asan_tutar: 'aşan tutar', bitis: 'bitiş',
  ilk_yenileme: 'ilk yenileme', kiracinin_son_bildirim_gunu: 'kiracının son bildirim günü', donem: 'dönem', oran_aciklandi: 'oran açıklandı mı',
  en_yuksek_oran: 'en yüksek oran', en_yuksek_kira: 'en yüksek kira', istenen_oran: 'istenen oran', istenen_kira: 'istenen kira', dayanak: 'dayanak', hata: 'hata'};
let durum = {};

function el(ad, ozellik = {}, ...cocuk) {
  const e = Object.assign(document.createElement(ad), ozellik);
  e.append(...cocuk.filter(c => c != null));
  return e;
}
function hataGoster(kutu, metin) { kutu.textContent = metin; kutu.hidden = !metin; }
function goster(ad) { for (const b of ['giris', 'ilerleme', 'sonuc']) $('#' + b).hidden = b !== ad; }

function adim(metin) { $('#adimlar').append(el('li', {textContent: metin})); }

function isle(o) {
  durum[o.tur] = o;
  if (o.tur === 'bolme') adim(`${o.madde_sayisi} madde ayrıldı. Sözleşmedeki bilgiler okunuyor...`);
  if (o.tur === 'cikarim') adim('Kira, süre ve depozito okundu. Hesaplar yapılıyor...');
  if (o.tur === 'arac') adim(`${o.hesaplar.length} hesap yapıldı. İlgili kanun maddeleri aranıyor...`);
  if (o.tur === 'getirme') adim(`${o.kaynaklar.length} kanun maddesi bulundu. Maddeler karşılaştırılıyor...`);
  if (o.tur === 'hata') throw new Error(o.hata);
}

/* Alıntıyı büyük-küçük harf ve boşluk farkına takılmadan maddede bulur */
function isaretle(metin, alinti) {
  if (!alinti) return [metin];
  const kalip = alinti.trim().split(/\s+/).map(k => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('\\s+');
  const m = new RegExp(kalip, 'iu').exec(metin);
  return m ? [metin.slice(0, m.index), el('mark', {textContent: m[0]}), metin.slice(m.index + m[0].length)] : [metin];
}

function sonucGoster(kayit) {
  const maddeler = durum.sonuc.maddeler, say = k => maddeler.filter(m => m.karar === k).length;
  const g = say('gecersiz'), d = say('dikkat');
  $('#karar').textContent = g ? `${maddeler.length} maddenin ${g} tanesi kanuna aykırı görünüyor` + (d ? `, ${d} tanesi dikkat istiyor` : '')
    : d ? `Kanuna aykırı madde görünmüyor, ${d} madde dikkat istiyor` : `${maddeler.length} maddede sorun görünmüyor`;
  $('#ozet').textContent = durum.sonuc.ozet;
  $('#kaynak-bilgi').textContent = kayit ? `Kayıtlı sonuç: ${new Date(kayit.tarih).toLocaleDateString('tr-TR')}, ${kayit.model}` : '';
  const kaynak = Object.fromEntries((durum.getirme?.kaynaklar || []).map(k => [k.id, k]));
  $('#belge').replaceChildren(...maddeler.map(m => {
    const dayanak = m.karar === 'uygun' ? [] : m.dayanak.map(id => {
      const k = kaynak[id];
      return el('details', {}, el('summary', {textContent: `${id}: ${k?.baslik || ''}`}), el('p', {textContent: k?.ozet || ''}),
        k ? el('a', {href: k.kaynak, target: '_blank', rel: 'noopener', textContent: 'Resmî metni aç'}) : null);
    });
    return el('div', {className: 'satir ' + m.karar},
      el('p', {className: 'madde'}, el('b', {textContent: m.no + '.'}), el('span', {}, ...isaretle(m.metin, m.alinti))),
      el('div', {className: 'not'}, el('p', {className: 'hukum', textContent: HUKUM[m.karar]}),
        m.karar === 'uygun' ? null : el('p', {textContent: m.gerekce}),
        m.karar !== 'uygun' && m.oneri ? el('p', {textContent: m.oneri}) : null, ...dayanak));
  }));
  surecGoster();
  $('#mesaj-yaz').hidden = !(g + d); $('#mesaj-alani').hidden = true; hataGoster($('#mesaj-hata'), '');
  $('#suz').checked = false; $('#belge').classList.remove('suzulu'); $('#suz').parentElement.hidden = !(g + d);
  goster('sonuc'); $('#karar').focus(); scrollTo(0, 0);
}

function surecGoster() {
  const kutu = $('#surec-icerik'), sayi = n => typeof n === 'number' ? n.toLocaleString('tr-TR') : n;
  const deger = v => v === true ? 'evet' : v === false ? 'hayır' : sayi(v);
  const maske = Object.entries(durum.bolme.maske).map(([k, n]) => `${k} (${n})`).join(', ');
  const cagri = durum.bitti?.cagrilar || [];
  const uyari = durum.sonuc.maddeler.filter(m => m.uyarilar.length);
  kutu.replaceChildren(
    el('h3', {textContent: 'Metin hazırlığı'}), el('p', {textContent: `${durum.bolme.madde_sayisi} madde ayrıldı. ` + (maske ? `Gönderilmeden silinen bilgiler: ${maske}.` : 'Silinecek kimlik veya iletişim numarası bulunmadı.')}),
    el('h3', {textContent: 'Hesaplar (tool calling)'}),
    durum.arac.hesaplar.length ? el('ul', {}, ...durum.arac.hesaplar.map(h => el('li', {textContent: `${ARAC[h.arac] || h.arac}: ` +
      Object.entries(h.sonuc).filter(([k]) => k !== 'not').map(([k, v]) => `${ALAN[k] || k}: ${deger(v)}`).join(', ')}))) : el('p', {textContent: 'Hesap için yeterli bilgi yoktu.'}),
    el('h3', {textContent: 'Getirilen kanun maddeleri (RAG)'}), el('ul', {}, ...Object.entries(durum.getirme.getirilen).map(([no, ids]) => el('li', {textContent: `Madde ${no}: ${ids.join(', ') || 'ilgili madde bulunamadı'}`}))),
    el('h3', {textContent: 'Kodla doğrulama'}), el('p', {textContent: uyari.length ? uyari.map(m => `Madde ${m.no}: ${m.uyarilar.join('; ').replaceAll('_', ' ')}`).join('. ') : 'Her madde değerlendirildi; alıntılar sözleşmede, dayanaklar getirilen maddelerde bulundu.'}),
    cagri.length ? el('h3', {textContent: 'Model istekleri'}) : null,
    cagri.length ? el('p', {textContent: `${durum.bitti.model}: ${cagri.length} istek, ${sayi(cagri.reduce((t, c) => t + c.girdi_token + c.cikti_token, 0))} token, ${sayi(Math.round(cagri.reduce((t, c) => t + c.sure, 0)))} saniye.`}) : null);
}

$('#form').addEventListener('submit', async e => {
  e.preventDefault();
  const metin = $('#metin').value;
  if (metin.trim().length < 80) return hataGoster($('#hata'), 'Sözleşmenin tamamını yapıştır veya bir dosya aç.');
  hataGoster($('#hata'), ''); durum = {}; $('#adimlar').replaceChildren(); adim('Metin hazırlanıyor...'); goster('ilerleme');
  try {
    const c = await fetch('/api/incele', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({metin})});
    if (!c.ok) throw new Error((await c.json()).hata);
    const okuyucu = c.body.pipeThrough(new TextDecoderStream()).getReader();
    for (let tampon = ''; ;) {
      const {value, done} = await okuyucu.read();
      if (done) break;
      const satirlar = (tampon + value).split('\n'); tampon = satirlar.pop();
      satirlar.filter(Boolean).forEach(s => isle(JSON.parse(s)));
    }
    if (!durum.bitti) throw new Error('Bağlantı yarıda kesildi. Yeniden dene.');
    sonucGoster();
  } catch (h) {
    goster('giris'); hataGoster($('#hata'), h instanceof TypeError ? 'Sunucuya ulaşılamadı. app.py çalışıyor mu?' : h.message);
  }
});

document.querySelectorAll('[data-ornek]').forEach(b => b.addEventListener('click', () => {
  const o = ORNEKLER[b.dataset.ornek];
  $('#metin').value = o.metin; hataGoster($('#hata'), '');
  if (!o.kayit) return $('#metin').focus();
  durum = {}; o.kayit.olaylar.forEach(x => durum[x.tur] = x);
  durum.bitti = {model: o.kayit.model, cagrilar: o.kayit.cagrilar}; sonucGoster(o.kayit);
}));

$('#dosya').addEventListener('change', async e => {
  const d = e.target.files[0]; if (!d) return;
  const f = new FormData(); f.append('dosya', d); e.target.value = '';
  try {
    const c = await fetch('/api/dosya', {method: 'POST', body: f}), v = await c.json();
    hataGoster($('#hata'), v.hata || ''); if (v.metin) $('#metin').value = v.metin;
  } catch { hataGoster($('#hata'), 'Dosya yüklenemedi.'); }
});

$('#mesaj-yaz').addEventListener('click', async e => {
  const b = e.currentTarget; b.disabled = true; b.textContent = 'Mesaj yazılıyor...'; hataGoster($('#mesaj-hata'), '');
  try {
    const c = await fetch('/api/mesaj', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({bulgular: durum.sonuc.maddeler.filter(m => m.karar !== 'uygun')})});
    const v = await c.json(); if (!c.ok) throw new Error(v.hata);
    $('#mesaj').value = v.mesaj; $('#mesaj-alani').hidden = false; $('#mesaj').focus();
  } catch (h) { hataGoster($('#mesaj-hata'), h instanceof TypeError ? 'Sunucuya ulaşılamadı.' : h.message); }
  b.disabled = false; b.textContent = 'Ev sahibine mesaj yaz';
});
$('#kopyala').addEventListener('click', async e => {
  const b = e.currentTarget;
  try { await navigator.clipboard.writeText($('#mesaj').value); b.textContent = 'Mesaj kopyalandı'; } catch { $('#mesaj').select(); b.textContent = 'Ctrl+C ile kopyala'; }
  setTimeout(() => b.textContent = 'Mesajı kopyala', 2000);
});
$('#suz').addEventListener('change', e => $('#belge').classList.toggle('suzulu', e.target.checked));
$('#yeni').addEventListener('click', () => { goster('giris'); $('#metin').focus(); });
