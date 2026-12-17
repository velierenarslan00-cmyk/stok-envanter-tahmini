/* Rafta: akıllı stok ve sipariş planlama · istemci uygulaması */
"use strict";

/* ------------------------------------------------------------------ yardımcılar */
const $ = (s, k = document) => k.querySelector(s);
const $$ = (s, k = document) => [...k.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const sayi = (x, b = 0) => x == null || Number.isNaN(x) ? "–" : Number(x).toLocaleString("tr-TR", {minimumFractionDigits: b, maximumFractionDigits: b});
const para = (x, b = 0) => x == null ? "–" : "₺" + sayi(x, b);
const tarih = s => s ? new Date(s).toLocaleDateString("tr-TR") : "–";
const yuzde = x => "%" + sayi(x * 100, 0);
const sade = s => String(s ?? "").toLocaleLowerCase("tr").replace(/[çğıöşüâîû]/g, c => "cgiosuaiu"["çğıöşüâîû".indexOf(c)]);
const DURUM = {acil: "Acil sipariş", siparis: "Sipariş ver", yeterli: "Stok yeterli"};
const rozet = d => `<span class="rozet ${d}">${DURUM[d]}</span>`;
const abc = s => `<span class="abc ${s}" title="ABC sınıfı ${s}">${s}</span>`;

const IK = {
  kutu: '<path d="M21 8 12 3 3 8v8l9 5 9-5V8z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
  uyari: '<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17h.01"/>',
  sepet: '<path d="M3 4h2l2.4 11h11.2L21 7H6.2"/><circle cx="9" cy="19" r="1.4"/><circle cx="18" cy="19" r="1.4"/>',
  para: '<rect x="3" y="6" width="18" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 9v.01M18 15v.01"/>',
  devir: '<path d="M20 11a8 8 0 0 0-14.9-3M4 13a8 8 0 0 0 14.9 3"/><path d="M4 4v4h4M20 20v-4h-4"/>',
  yukari: '<path d="M4 17l6-6 4 4 6-6"/><path d="M15 9h5v5"/>',
  asagi: '<path d="M4 7l6 6 4-4 6 6"/><path d="M15 15h5v-5"/>',
  notr: '<path d="M4 12h16M14 6l6 6-6 6"/>',
  dalga: '<path d="M2 12c2.5-5 5-5 7.5 0s5 5 7.5 0 3.5-3 5-1"/>',
  saat: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  bilgi: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  ara: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  indir: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
  cop: '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>',
  hedef: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  kalkan: '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6l-8-3z"/>',
  kamyon: '<path d="M3 6h11v10H3zM14 10h4l3 3v3h-7"/><circle cx="7" cy="18" r="1.6"/><circle cx="17" cy="18" r="1.6"/>',
  model: '<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="5"/>',
  veri: '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
};
const ikon = (ad, ek = "") => `<svg class="ik ${ek}" viewBox="0 0 24 24">${IK[ad]}</svg>`;

const kpi = (simge, renk, deger, ad, alt = "") =>
  `<div class="kart kpi"><div class="simge ${renk}">${ikon(simge)}</div><div><div class="deger">${deger}</div><div class="ad">${ad}</div>${alt ? `<div class="alt-yazi">${alt}</div>` : ""}</div></div>`;
const kartBas = (baslik, alt = "", sag = "") =>
  `<div class="kart-bas"><div><h3>${baslik}</h3>${alt ? `<p>${alt}</p>` : ""}</div>${sag ? `<div class="sag">${sag}</div>` : ""}</div>`;

function bildir(mesaj) {
  const b = $("#bildirim");
  b.textContent = mesaj; b.classList.add("goster");
  clearTimeout(bildir.t); bildir.t = setTimeout(() => b.classList.remove("goster"), 2600);
}

async function api(yol, govde) {
  const y = await fetch(yol, govde ? {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(govde)} : undefined);
  const veri = await y.json().catch(() => ({}));
  if (!y.ok) {
    const d = veri.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map(x => `${x.loc.at(-1)}: ${x.msg}`).join(" · ") : "Sunucu hatası");
  }
  return veri;
}

function csvIndir(ad, basliklar, satirlar) {
  const hucre = v => { const s = String(v ?? ""); return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  const metin = "﻿" + [basliklar, ...satirlar].map(r => r.map(hucre).join(";")).join("\n");
  const a = Object.assign(document.createElement("a"), {href: URL.createObjectURL(new Blob([metin], {type: "text/csv;charset=utf-8"})), download: ad});
  a.click(); URL.revokeObjectURL(a.href);
  bildir(`${ad} indirildi`);
}

/* ------------------------------------------------------------------ durum */
const D = {
  servis: localStorage.getItem("rafta.servis") || "0.95",
  onbellek: {},
  sonUrun: localStorage.getItem("rafta.sonUrun"),
  hesaplaOn: null,
  plan: {q: "", durum: "gerekli", grup: "", abc: "", sira: "o", yon: 1, sayfa: 0},
};
async function bellek(anahtar, yol) {
  if (!D.onbellek[anahtar]) D.onbellek[anahtar] = api(yol).catch(e => { delete D.onbellek[anahtar]; throw e; });
  return D.onbellek[anahtar];
}
const planGetir = () => bellek("plan" + D.servis, `/api/siparis-plani?servis_seviyesi=${D.servis}`);
const panelGetir = () => bellek("panel" + D.servis, `/api/panel?servis_seviyesi=${D.servis}`);
const gecmisOku = () => JSON.parse(localStorage.getItem("rafta.gecmis") || "[]");
const gecmisYaz = l => localStorage.setItem("rafta.gecmis", JSON.stringify(l.slice(0, 200)));

/* ------------------------------------------------------------------ grafikler */
let GRAFIKLER = [];
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const RENK = () => ({
  metin: css("--metin-2"), cizgi: css("--cizgi"), vurgu: css("--vurgu"), mavi: css("--mavi"), yesil: css("--yesil"),
  turuncu: css("--turuncu"), kirmizi: css("--kirmizi"), zemin: css("--yuzey"),
  seri: ["#f5a524", "#4f9cf9", "#2fbf71", "#e86bb0", "#9b7bf7", "#38c6d9", "#f0525d", "#a3b1bf"],
});
function grafik(id, ayar) {
  if (!window.Chart) { const el = document.getElementById(id); if (el) el.parentElement.innerHTML = `<p class="not">Grafikler için internet bağlantısı gerekiyor.</p>`; return; }
  const r = RENK();
  Chart.defaults.color = r.metin; Chart.defaults.borderColor = r.cizgi;
  Chart.defaults.font.family = css("--font"); Chart.defaults.font.size = 12;
  Chart.defaults.plugins.legend.labels.boxWidth = 10; Chart.defaults.plugins.legend.labels.boxHeight = 10;
  Chart.defaults.plugins.tooltip.padding = 10; Chart.defaults.plugins.tooltip.cornerRadius = 8;
  Chart.defaults.maintainAspectRatio = false;
  const g = new Chart(document.getElementById(id), ayar);
  GRAFIKLER.push(g);
  return g;
}
const eksenSayi = {ticks: {callback: v => sayi(v)}};

/* ------------------------------------------------------------------ arama bileşeni */
function aramaKur(girdi, kutu, secince) {
  let zaman, sonuc = [], sec = -1;
  const ciz = () => {
    const ust = girdi.value.trim() ? `<div class="not" style="padding:6px 10px;margin:0">${sonuc.length} ürün bulundu</div>` : `<div class="not" style="padding:6px 10px;margin:0">En çok satan ürünler</div>`;
    kutu.innerHTML = ust + (sonuc.length ? sonuc.map((u, i) => `<button data-i="${i}" class="${i === sec ? "secili" : ""}"><b>${esc(u.aciklama)}</b><small>${esc(u.StockCode)} · ${esc(u.urun_grubu)} · ${u.abc_sinifi} sınıfı</small></button>`).join("")
      : `<div class="not" style="padding:10px">Sonuç bulunamadı. Ürün adı, kodu ya da kategori yazabilirsiniz.</div>`);
    kutu.classList.add("acik");
    $$("button", kutu).forEach(b => b.onmousedown = e => { e.preventDefault(); bitir(sonuc[b.dataset.i]); });
  };
  const bitir = u => { kutu.classList.remove("acik"); girdi.value = ""; girdi.blur(); secince(u); };
  girdi.addEventListener("input", () => {
    clearTimeout(zaman);
    const q = girdi.value.trim();
    zaman = setTimeout(async () => { sonuc = await api(`/api/urunler?limit=${q ? 600 : 8}&q=${encodeURIComponent(q)}`); if (girdi.value.trim() !== q) return; sec = -1; ciz(); }, 180);
  });
  girdi.addEventListener("focus", () => girdi.dispatchEvent(new Event("input")));
  girdi.addEventListener("blur", () => setTimeout(() => kutu.classList.remove("acik"), 120));
  girdi.addEventListener("keydown", e => {
    if (!kutu.classList.contains("acik")) return;
    const kaydir = () => $(`button[data-i="${sec}"]`, kutu)?.scrollIntoView({block: "nearest"});
    if (e.key === "ArrowDown") { sec = Math.min(sec + 1, sonuc.length - 1); ciz(); kaydir(); e.preventDefault(); }
    if (e.key === "ArrowUp") { sec = Math.max(sec - 1, 0); ciz(); kaydir(); e.preventDefault(); }
    if (e.key === "Enter" && sonuc.length) bitir(sonuc[Math.max(sec, 0)]);
    if (e.key === "Escape") kutu.classList.remove("acik");
  });
}

/* ================================================================== SAYFALAR */
const SAYFALAR = {
  panel: {baslik: "Genel Bakış", alt: "Stok durumu, satış trendi ve acil aksiyonlar", ciz: panelSayfa},
  plan: {baslik: "Sipariş Planı", alt: "Tüm katalog için önerilen sipariş miktarları", ciz: planSayfa},
  urun: {baslik: "Ürün Kartı", alt: "Ürün bazında satış geçmişi, tahmin ve sipariş önerisi", ciz: urunSayfa},
  hesapla: {baslik: "Sipariş Hesapla", alt: "Stok ve satış bilgisine göre ne kadar sipariş verileceğini hesaplayın", ciz: hesaplaSayfa},
  kategoriler: {baslik: "Kategori Analizi", alt: "Ürün gruplarına göre stok devir hızı, mevsimsellik ve ciro", ciz: kategoriSayfa},
  model: {baslik: "Tahmin Modeli", alt: "Tahminleri üreten makine öğrenmesi modelinin başarısı", ciz: modelSayfa},
  gecmis: {baslik: "Hesaplama Geçmişi", alt: "Bu tarayıcıda yaptığınız sipariş hesaplamaları", ciz: gecmisSayfa},
  hakkinda: {baslik: "Hakkında", alt: "Rafta nasıl çalışır, hangi veriyi kullanır, sınırları nelerdir", ciz: hakkindaSayfa},
};

let oncekiSayfa = null;
async function yonlendir() {
  const [ad, param] = (location.hash.slice(1) || "panel").split("/");
  // Sayfa değişince üstteki arama kutusu ve önceki sayfanın metin filtresi temizlenir
  $("#genelArama").value = ""; $("#genelOneri").classList.remove("acik");
  if (oncekiSayfa && oncekiSayfa !== ad) D.plan.q = "";
  oncekiSayfa = ad;
  const s = SAYFALAR[ad] || SAYFALAR.panel;
  GRAFIKLER.forEach(g => g.destroy()); GRAFIKLER = [];
  $$("#menu a").forEach(a => a.classList.toggle("aktif", a.dataset.sayfa === (SAYFALAR[ad] ? ad : "panel")));
  $("#baslik").textContent = s.baslik; $("#altBaslik").textContent = s.alt;
  document.title = `${s.baslik} · Rafta`;
  $("#yan").classList.remove("acik");
  const icerik = $("#icerik");
  icerik.innerHTML = `<div class="izgara k4">${'<div class="kart"><div class="iskelet" style="width:60%;height:26px"></div><div class="iskelet" style="margin-top:10px"></div></div>'.repeat(4)}</div>`;
  try {
    const html = await s.ciz(param);
    if (typeof html === "string") { icerik.innerHTML = `<div class="sayfa">${html}</div>`; s.sonra?.(); }
  } catch (e) {
    icerik.innerHTML = `<div class="kart bos"><div class="simge">${ikon("uyari")}</div><h3>Bir sorun oluştu</h3><p>${esc(e.message)}</p></div>`;
  }
  window.scrollTo(0, 0);
}

/* ------------------------------------------------------------------ Genel Bakış */
async function panelSayfa() {
  const p = await panelGetir(), k = p.kpi;
  SAYFALAR.panel.sonra = () => {
    const r = RENK();
    const trend = (tur) => grafik("trendGrafik", {
      type: "line",
      data: {labels: p.trend.hafta.map(tarih), datasets: [{label: tur === "ciro" ? "Haftalık ciro (₺)" : "Haftalık satış (adet)",
        data: p.trend[tur], borderColor: r.vurgu, backgroundColor: r.vurgu + "22", fill: true, tension: .35, pointRadius: 0, borderWidth: 2}]},
      options: {interaction: {mode: "index", intersect: false}, plugins: {legend: {display: false},
        tooltip: {callbacks: {label: c => tur === "ciro" ? para(c.raw) : sayi(c.raw) + " adet"}}},
        scales: {x: {ticks: {maxTicksLimit: 10}, grid: {display: false}}, y: eksenSayi}},
    });
    let tg = trend("adet");
    $$("#trendSec button").forEach(b => b.onclick = () => {
      $$("#trendSec button").forEach(x => x.classList.toggle("aktif", x === b));
      tg.destroy(); GRAFIKLER = GRAFIKLER.filter(g => g !== tg); tg = trend(b.dataset.v);
    });
    grafik("durumGrafik", {
      type: "doughnut",
      data: {labels: Object.values(DURUM), datasets: [{data: [k.acil, k.siparis, k.yeterli], backgroundColor: [r.kirmizi, r.turuncu, r.yesil], borderColor: r.zemin, borderWidth: 3}]},
      options: {cutout: "72%", plugins: {legend: {position: "bottom"}}},
    });
    grafik("grupGrafik", {
      type: "bar",
      data: {labels: p.grup_durum.grup, datasets: [
        {label: DURUM.acil, data: p.grup_durum.acil, backgroundColor: r.kirmizi},
        {label: DURUM.siparis, data: p.grup_durum.siparis, backgroundColor: r.turuncu},
        {label: DURUM.yeterli, data: p.grup_durum.yeterli, backgroundColor: r.yesil + "99"}]},
      options: {indexAxis: "y", plugins: {legend: {position: "bottom"}}, scales: {x: {stacked: true}, y: {stacked: true, grid: {display: false}}},
        onClick: (_, el) => { if (el.length) { D.plan = {...D.plan, grup: p.grup_durum.grup[el[0].index], durum: "", sayfa: 0}; location.hash = "#plan"; } }},
    });
    $$(".kritik").forEach(x => x.onclick = () => location.hash = "#urun/" + x.dataset.kod);
  };
  return `
    <div class="bilgi-serit">${ikon("bilgi")}<span>Planlama <b>${tarih(k.son_veri_haftasi)}</b> haftasındaki stok durumuna göre yapıldı · Servis seviyesi <b>%${D.servis * 100}</b>. Servis seviyesini sağ üstten değiştirebilirsiniz.</span></div>
    <div class="izgara k5">
      ${kpi("kutu", "vurgu", sayi(k.urun_sayisi), "Takip edilen ürün", `${p.abc.A} A · ${p.abc.B} B · ${p.abc.C} C sınıfı`)}
      ${kpi("uyari", "kirmizi", sayi(k.acil), "Acil sipariş", "Gelene kadar stok tükenebilir")}
      ${kpi("sepet", "turuncu", sayi(k.siparis), "Sipariş önerilen", "Hedef stok altında")}
      ${kpi("para", "yesil", para(k.toplam_tutar), "Önerilen sipariş tutarı", `${sayi(k.toplam_adet)} adet`)}
      ${kpi("devir", "", sayi(k.devir_hizi, 1), "Medyan stok devir hızı", `≈ ${sayi(k.stokta_kalma_gun)} gün rafta · %${sayi(k.karsilama, 1)} talep karşılama`)}
    </div>
    <div class="izgara k21">
      <div class="kart">${kartBas("Satış trendi", "Tüm ürünlerin haftalık toplam satışı", `<div class="segment" id="trendSec"><button class="aktif" data-v="adet">Adet</button><button data-v="ciro">Ciro</button></div>`)}
        <div class="grafik-kap"><canvas id="trendGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Stok durumu", "Ürünlerin sipariş durumuna göre dağılımı")}<div class="grafik-kap"><canvas id="durumGrafik"></canvas></div></div>
    </div>
    <div class="izgara k21">
      <div class="kart">${kartBas("Kategorilere göre stok durumu", "Bir çubuğa tıklayarak o kategorinin sipariş planını açın")}<div class="grafik-kap"><canvas id="grupGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Öncelikli ürünler", "Stoğu en kısa sürede bitecek ürünler", `<a class="dugme kucuk" href="#plan">Tümü</a>`)}
        ${p.kritik.length ? p.kritik.map(u => `<div class="kritik" data-kod="${esc(u.kod)}">${abc(u.abc)}<div class="bilgi"><b>${esc(u.aciklama)}</b><small>${esc(u.grup)} · ${sayi(u.yetme_gun)} gün yeter</small></div>
          <div class="sag"><b>${sayi(u.siparis)} adet</b>${rozet(u.durum)}</div></div>`).join("") : `<p class="not">Şu an sipariş gerektiren ürün yok.</p>`}
      </div>
    </div>`;
}

/* ------------------------------------------------------------------ Sipariş Planı */
async function planSayfa() {
  const p = await planGetir();
  const gruplar = [...new Set(p.liste.map(u => u.grup))].sort();
  SAYFALAR.plan.sonra = () => {
    const f = D.plan;
    $("#fAra").value = f.q; $("#fDurum").value = f.durum; $("#fGrup").value = f.grup; $("#fAbc").value = f.abc;
    const guncelle = () => { f.sayfa = 0; planTablo(p); };
    $("#fAra").oninput = e => { f.q = e.target.value; guncelle(); };
    $("#fDurum").onchange = e => { f.durum = e.target.value; guncelle(); };
    $("#fGrup").onchange = e => { f.grup = e.target.value; guncelle(); };
    $("#fAbc").onchange = e => { f.abc = e.target.value; guncelle(); };
    $("#csvPlan").onclick = () => csvIndir(`rafta_siparis_plani_%${D.servis * 100}.csv`,
      ["Ürün kodu", "Ürün", "Kategori", "ABC", "Eldeki stok", "Yoldaki", "Haftalık satış", "Yetme süresi (gün)", "Hedef stok", "Sipariş (adet)", "Birim fiyat (₺)", "Tutar (₺)", "Durum"],
      planFiltrele(p).map(u => [u.kod, u.aciklama, u.grup, u.abc, u.mevcut_stok, u.yoldaki, u.haftalik_talep, u.yetme_gun, u.hedef_stok, u.siparis, u.fiyat, u.tutar, DURUM[u.durum]]));
    planTablo(p);
  };
  const o = p.ozet;
  return `
    <div class="izgara k4">
      ${kpi("uyari", "kirmizi", sayi(o.acil || 0), "Acil sipariş")}
      ${kpi("sepet", "turuncu", sayi(o.siparis || 0), "Sipariş önerilen")}
      ${kpi("kalkan", "yesil", sayi(o.yeterli || 0), "Stoğu yeterli")}
      ${kpi("para", "vurgu", para(p.toplam_tutar), "Toplam sipariş tutarı", `Servis seviyesi %${D.servis * 100}`)}
    </div>
    <div class="kart">
      <div class="filtre" style="margin-bottom:14px">
        <input id="fAra" placeholder="Ürün adı veya kodu ile filtrele…">
        <select id="fDurum"><option value="gerekli">Sipariş gerekenler</option><option value="">Tüm durumlar</option><option value="acil">Acil sipariş</option><option value="siparis">Sipariş ver</option><option value="yeterli">Stok yeterli</option></select>
        <select id="fGrup"><option value="">Tüm kategoriler</option>${gruplar.map(g => `<option>${esc(g)}</option>`).join("")}</select>
        <select id="fAbc"><option value="">Tüm ABC sınıfları</option><option>A</option><option>B</option><option>C</option></select>
        <button class="dugme" id="csvPlan" style="margin-left:auto">${ikon("indir")}CSV indir</button>
      </div>
      <div class="tablo-kap"><table id="planTablo"></table></div>
      <div class="sayfalama" id="planSayfalama"></div>
    </div>`;
}
function planFiltrele(p) {
  const f = D.plan, kelimeler = sade(f.q).split(/\s+/).filter(Boolean);
  let l = p.liste.filter(u => (!kelimeler.length || kelimeler.every(k => sade(`${u.kod} ${u.aciklama} ${u.grup}`).includes(k)))
    && (!f.durum || (f.durum === "gerekli" ? u.durum !== "yeterli" : u.durum === f.durum)) && (!f.grup || u.grup === f.grup) && (!f.abc || u.abc === f.abc));
  if (f.sira !== "o") l = [...l].sort((a, b) => (a[f.sira] > b[f.sira] ? 1 : a[f.sira] < b[f.sira] ? -1 : 0) * f.yon);
  return l;
}
function planTablo(p) {
  const f = D.plan, l = planFiltrele(p), N = 20, top = Math.max(1, Math.ceil(l.length / N));
  f.sayfa = Math.min(f.sayfa, top - 1);
  const sutun = [["aciklama", "Ürün"], ["grup", "Kategori"], ["abc", "ABC"], ["mevcut_stok", "Eldeki", 1], ["yoldaki", "Yolda", 1], ["haftalik_talep", "Haftalık satış", 1],
    ["yetme_gun", "Yeter (gün)", 1], ["hedef_stok", "Hedef stok", 1], ["siparis", "Sipariş", 1], ["tutar", "Tutar", 1], ["durum", "Durum"]];
  $("#planTablo").innerHTML = `<thead><tr>${sutun.map(([k, ad, s]) => `<th class="siralanir ${s ? "s" : ""}" data-k="${k}">${ad}${f.sira === k ? `<span class="ok-isaret">${f.yon > 0 ? "▲" : "▼"}</span>` : ""}</th>`).join("")}</tr></thead>
    <tbody>${l.slice(f.sayfa * N, f.sayfa * N + N).map(u => `<tr class="tik" data-kod="${esc(u.kod)}">
      <td class="urun"><b>${esc(u.aciklama)}</b><small>${esc(u.kod)} · ₺${sayi(u.fiyat, 2)}</small></td><td>${esc(u.grup)}</td><td>${abc(u.abc)}</td>
      <td class="s">${sayi(u.mevcut_stok)}</td><td class="s">${sayi(u.yoldaki)}</td><td class="s">${sayi(u.haftalik_talep, 1)}</td>
      <td class="s">${sayi(u.yetme_gun)}</td><td class="s">${sayi(u.hedef_stok)}</td><td class="s"><b>${sayi(u.siparis)}</b></td><td class="s">${para(u.tutar, 2)}</td><td>${rozet(u.durum)}</td></tr>`).join("")
      || `<tr><td colspan="11" class="not" style="text-align:center;padding:30px">Filtrelere uyan ürün yok.</td></tr>`}</tbody>`;
  $$("#planTablo th").forEach(th => th.onclick = () => { f.yon = f.sira === th.dataset.k ? -f.yon : (th.classList.contains("s") ? -1 : 1); f.sira = th.dataset.k; planTablo(p); });
  $$("#planTablo tr.tik").forEach(tr => tr.onclick = () => location.hash = "#urun/" + tr.dataset.kod);
  const toplam = l.reduce((t, u) => t + u.tutar, 0);
  $("#planSayfalama").innerHTML = `<span>${sayi(l.length)} ürün · seçili ürünlerin sipariş tutarı <b>${para(toplam, 2)}</b></span>
    <span class="dugmeler" style="margin:0"><button class="dugme kucuk" id="onceki" ${f.sayfa ? "" : "disabled"}>‹ Önceki</button>
    <span style="align-self:center">${f.sayfa + 1} / ${top}</span><button class="dugme kucuk" id="sonraki" ${f.sayfa < top - 1 ? "" : "disabled"}>Sonraki ›</button></span>`;
  $("#onceki").onclick = () => { f.sayfa--; planTablo(p); };
  $("#sonraki").onclick = () => { f.sayfa++; planTablo(p); };
}

/* ------------------------------------------------------------------ Ürün Kartı */
async function urunSayfa(kod) {
  kod = kod ? decodeURIComponent(kod) : D.sonUrun;
  if (!kod) {
    const oneriler = await api("/api/urunler?limit=10");
    SAYFALAR.urun.sonra = () => {
      aramaKur($("#urunAra"), $("#urunAraOneri"), u => location.hash = "#urun/" + u.StockCode);
      $$(".cipler button").forEach(b => b.onclick = () => location.hash = "#urun/" + b.dataset.kod);
    };
    return `<div class="kart bos"><div class="simge">${ikon("kutu")}</div><h3>Bir ürün seçin</h3><p>Ürünün satış geçmişini, tahminini ve sipariş önerisini görmek için arayın.</p>
      <div class="arama" style="margin:18px auto 0;width:min(420px,100%)">${ikon("ara")}<input id="urunAra" placeholder="Ürün adı veya kodu…" autocomplete="off"><div class="oneri-kutu" id="urunAraOneri"></div></div>
      <div class="cipler">${oneriler.map(u => `<button data-kod="${esc(u.StockCode)}">${esc(u.aciklama)}</button>`).join("")}</div>
      <p class="not">En yüksek cirolu ürünler</p></div>`;
  }
  const u = await api(`/api/urun/${encodeURIComponent(kod)}?servis_seviyesi=${D.servis}`), o = u.oneri;
  D.sonUrun = kod; localStorage.setItem("rafta.sonUrun", kod);
  const ufuk = u.tedarik_suresi_hafta + 1, eldeki = o.mevcut_stok + o.yoldaki;
  SAYFALAR.urun.sonra = () => {
    const r = RENK(), n = u.gecmis.hafta.length;
    const son = new Date(u.gecmis.hafta[n - 1]);
    const ileri = Array.from({length: ufuk}, (_, i) => new Date(son.getTime() + (i + 1) * 7 * 864e5).toISOString().slice(0, 10));
    const bos = Array(n - 1).fill(null);
    const hiz = o.haftalik_talep, std = u.satis_std;
    grafik("urunGrafik", {
      type: "line",
      data: {labels: [...u.gecmis.hafta, ...ileri].map(tarih), datasets: [
        {label: "Gerçekleşen satış", data: u.gecmis.talep, borderColor: r.mavi, backgroundColor: r.mavi + "1f", fill: true, tension: .3, pointRadius: 0, borderWidth: 2},
        {label: "Tahmin", data: [...bos, u.gecmis.talep[n - 1], ...Array(ufuk).fill(hiz)], borderColor: r.vurgu, borderDash: [6, 4], pointRadius: 0, borderWidth: 2},
        {label: "Belirsizlik aralığı", data: [...bos, null, ...Array(ufuk).fill(hiz + std)], borderColor: "transparent", backgroundColor: r.vurgu + "22", fill: "+1", pointRadius: 0},
        {label: "alt", data: [...bos, null, ...Array(ufuk).fill(Math.max(0, hiz - std))], borderColor: "transparent", pointRadius: 0}]},
      options: {interaction: {mode: "index", intersect: false},
        plugins: {legend: {position: "bottom", labels: {filter: i => i.text !== "alt"}}, tooltip: {filter: i => i.dataset.label !== "alt" && i.raw != null}},
        scales: {x: {ticks: {maxTicksLimit: 12}, grid: {display: false}}, y: {...eksenSayi, beginAtZero: true}}},
    });
    $("#hesaplayiciyaAc").onclick = () => {
      D.hesaplaOn = {mod: "urun", kod: u.kod, ad: u.aciklama, stok: o.mevcut_stok, yolda: o.yoldaki, hiz: u.haftalik_satis_hizi, std: u.satis_std, tedarik: u.tedarik_suresi_hafta};
      location.hash = "#hesapla";
    };
  };
  const top = Math.max(o.hedef_stok, eldeki) * 1.08 || 1, w = x => Math.max(0, Math.min(100, x / top * 100));
  return `
    <div class="izgara k21">
      <div class="kart">
        <div class="kart-bas"><div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px">${abc(u.abc)}<span class="cip">${esc(u.grup)}</span><span class="cip">Kod ${esc(u.kod)}</span><span class="cip">₺${sayi(u.birim_fiyat, 2)} / adet</span><span class="cip">${ikon("kamyon")} ${u.tedarik_suresi_hafta} hafta tedarik</span></div>
          <h3 style="font-size:20px;letter-spacing:-.3px">${esc(u.aciklama)}</h3></div>
          <div class="sag"><button class="dugme kucuk" id="hesaplayiciyaAc">${ikon("hedef")}Hesaplayıcıda aç</button></div></div>
        <div class="izgara k4" style="margin:4px 0 0">
          ${miniKpi("Haftalık satış hızı", sayi(u.haftalik_satis_hizi, 1), `12 hafta ort. ${sayi(u.ort_12h, 1)}`)}
          ${miniKpi("Satış dalgalanması (std)", sayi(u.satis_std, 1), "son 8 hafta")}
          ${miniKpi("Stok devir hızı", sayi(u.stok_devir_hizi, 1), `kategori medyanı ${sayi(u.grup_devir_hizi, 1)}`)}
          ${miniKpi("Talep karşılama", "%" + sayi(u.karsilama_orani, 1), `yıllık ciro ${para(u.ciro / 2)}`)}
        </div>
      </div>
      <div class="kart oneri-kart ${o.durum}">
        ${kartBas("Sipariş önerisi", `Servis seviyesi %${D.servis * 100} · ${ufuk} haftalık plan`, rozet(o.durum))}
        <div class="buyuk-sayi">${sayi(o.siparis)}<small>adet</small></div>
        <p class="not" style="margin-top:6px">Tahmini tutar <b>${para(o.tutar, 2)}</b> · Mevcut stok ${o.yetme_gun != null ? `<b>${sayi(o.yetme_gun)} gün</b> yeter` : "–"}</p>
        <div class="stok-cubuk"><div class="cizgi-ad"><span>Eldeki + yoldaki</span><b>${sayi(eldeki)}</b></div><div class="bar"><div style="width:${w(o.mevcut_stok)}%;background:var(--mavi)"></div><div style="width:${w(o.yoldaki)}%;background:var(--mavi);opacity:.5"></div></div></div>
        <div class="stok-cubuk"><div class="cizgi-ad"><span>Hedef stok</span><b>${sayi(o.hedef_stok)}</b></div><div class="bar"><div style="width:${w(o.stok_ihtiyaci)}%;background:var(--vurgu)"></div><div style="width:${w(o.guvenlik_stogu)}%;background:var(--vurgu);opacity:.45"></div></div></div>
        <div class="lejant"><span><i style="background:var(--mavi)"></i>Eldeki</span><span><i style="background:var(--mavi);opacity:.5"></i>Yolda</span><span><i style="background:var(--vurgu)"></i>Tahmini ihtiyaç</span><span><i style="background:var(--vurgu);opacity:.45"></i>Güvenlik stoğu</span></div>
      </div>
    </div>
    <div class="izgara k21">
      <div class="kart">${kartBas("Satış geçmişi ve tahmin", "Haftalık satışlar, önümüzdeki dönemin tahmini ve belirsizlik aralığı")}<div class="grafik-kap uzun"><canvas id="urunGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Neden bu öneri?", "Tahmini etkileyen başlıca faktörler")}${etkenListe(u.etkenler)}
        <div class="liste-satir" style="margin-top:8px"><span>Tahmini ihtiyaç (${ufuk} hafta)</span><b>${sayi(o.stok_ihtiyaci)}</b></div>
        <div class="liste-satir"><span>+ Güvenlik stoğu</span><b>${sayi(o.guvenlik_stogu)}</b></div>
        <div class="liste-satir"><span>− Eldeki ve yoldaki stok</span><b>${sayi(eldeki)}</b></div>
        <div class="liste-satir"><span>= Önerilen sipariş</span><b style="color:var(--vurgu)">${sayi(o.siparis)} adet</b></div>
      </div>
    </div>`;
}
const miniKpi = (ad, deger, alt) => `<div style="background:var(--yuzey-2);border:1px solid var(--cizgi);border-radius:11px;padding:12px 14px"><div class="not" style="margin:0">${ad}</div><div style="font-size:20px;font-weight:700">${deger}</div><div class="not" style="margin:0;font-size:11.5px">${alt}</div></div>`;
const etkenListe = l => l.map(e => `<div class="etken ${e.tip}"><div class="simge">${ikon(e.tip === "uyari" ? "dalga" : e.tip === "yukari" ? "yukari" : e.tip === "asagi" ? "asagi" : "notr")}</div><div><b>${esc(e.baslik)}</b><span>${esc(e.metin)}</span></div></div>`).join("");

/* ------------------------------------------------------------------ Sipariş Hesapla */
async function hesaplaSayfa() {
  const gruplar = (await bellek("kategoriler", "/api/kategoriler")).tedarik_varsayimi;
  const on = D.hesaplaOn || {mod: "urun"}; D.hesaplaOn = null;
  SAYFALAR.hesapla.sonra = () => {
    let mod = on.mod, secili = on.kod ? {kod: on.kod, ad: on.ad} : null;
    const modAyarla = m => {
      mod = m; $$("#modSec button").forEach(b => b.classList.toggle("aktif", b.dataset.v === m));
      $("#urunAlani").hidden = m !== "urun"; $("#grupAlani").hidden = m !== "manuel";
    };
    const seciliGoster = () => $("#seciliUrun").innerHTML = secili ? `${ikon("kutu")} <b>${esc(secili.ad)}</b> <span class="not" style="margin:0">(${esc(secili.kod)})</span>` : `<span class="not" style="margin:0">Henüz ürün seçilmedi</span>`;
    const doldur = v => Object.entries(v).forEach(([k, x]) => { if (x != null && $("#h_" + k)) $("#h_" + k).value = x; });
    $$("#modSec button").forEach(b => b.onclick = () => modAyarla(b.dataset.v));
    aramaKur($("#hUrunAra"), $("#hUrunOneri"), async u => {
      const d = await api(`/api/urun/${encodeURIComponent(u.StockCode)}`);
      secili = {kod: d.kod, ad: d.aciklama}; seciliGoster();
      doldur({stok: d.mevcut_stok, yolda: d.yoldaki_siparis, hiz: d.haftalik_satis_hizi, std: d.satis_std, tedarik: d.tedarik_suresi_hafta});
    });
    $("#ornekDoldur").onclick = () => { modAyarla("manuel"); doldur({grup: "Mutfak & Sofra", stok: 300, yolda: 0, hiz: 120, std: "", tedarik: 3}); };
    $("#temizle").onclick = () => { secili = null; seciliGoster(); ["stok", "yolda", "hiz", "std", "tedarik"].forEach(k => $("#h_" + k).value = ""); $("#sonuc").innerHTML = bosSonuc; };
    $("#h_tarih").value = new Date().toISOString().slice(0, 10);
    $("#hesaplaForm").onsubmit = async e => {
      e.preventDefault();
      const n = id => $("#h_" + id).value === "" ? null : Number($("#h_" + id).value);
      const g = {mevcut_stok: n("stok") ?? 0, yoldaki_siparis: n("yolda") ?? 0, haftalik_satis_hizi: n("hiz"), satis_std: n("std"),
        tedarik_suresi_hafta: n("tedarik"), servis_seviyesi: D.servis, tarih: $("#h_tarih").value || null};
      if (mod === "urun") { if (!secili) return bildir("Lütfen önce bir ürün seçin"); g.urun_kodu = secili.kod; } else g.urun_grubu = $("#h_grup").value;
      try {
        const r = await api("/api/tahmin", g);
        $("#sonuc").innerHTML = sonucKarti(r);
        const l = gecmisOku();
        l.unshift({zaman: new Date().toISOString(), urun: r.urun.aciklama, kod: r.urun.kod, grup: r.urun.grup, stok: g.mevcut_stok, yolda: g.yoldaki_siparis,
          hiz: g.haftalik_satis_hizi, tedarik: r.ufuk_hafta - 1, servis: D.servis, siparis: r.siparis_miktari, tutar: r.tahmini_siparis_tutari, durum: r.durum_kodu, std: g.satis_std, mod});
        gecmisYaz(l);
      } catch (err) { $("#sonuc").innerHTML = `<div class="kart bos"><div class="simge">${ikon("uyari")}</div><h3>Hesaplanamadı</h3><p>${esc(err.message)}</p></div>`; }
    };
    modAyarla(mod); seciliGoster(); doldur(on);
    if (on.otomatik || on.kod) $("#hesaplaForm").requestSubmit();
  };
  const bosSonuc = `<div class="kart bos"><div class="simge">${ikon("hedef")}</div><h3>Sonuç burada görünecek</h3><p>Bir ürün seçin ya da bilgileri elle girin ve <b>Hesapla</b>'ya basın.</p></div>`;
  window.bosSonuc = bosSonuc;
  return `
    <div class="izgara k12">
      <form class="kart" id="hesaplaForm" autocomplete="off">
        ${kartBas("Stok bilgileri", "", `<div class="segment" id="modSec"><button type="button" data-v="urun">Katalogdan</button><button type="button" data-v="manuel">Manuel</button></div>`)}
        <div id="urunAlani"><div class="alan"><label>Ürün</label><div class="arama" style="width:100%">${ikon("ara")}<input id="hUrunAra" placeholder="Ürün adı veya kodu…"><div class="oneri-kutu" id="hUrunOneri"></div></div></div>
          <p id="seciliUrun" style="margin:-4px 0 12px;display:flex;gap:6px;align-items:center;font-size:13px"></p></div>
        <div id="grupAlani" hidden><div class="alan"><label>Ürün kategorisi</label><select id="h_grup">${Object.keys(gruplar).map(g => `<option>${esc(g)}</option>`).join("")}</select></div></div>
        <div class="satir2">
          <div class="alan"><label>Eldeki stok (adet)</label><input id="h_stok" type="number" min="0" required></div>
          <div class="alan"><label>Yoldaki sipariş (adet)</label><input id="h_yolda" type="number" min="0" placeholder="0"></div>
          <div class="alan"><label>Haftalık satış hızı</label><input id="h_hiz" type="number" min="0" step="any" placeholder="geçmişten"></div>
          <div class="alan"><label>Satış dalgalanması (std)</label><input id="h_std" type="number" min="0" step="any" placeholder="otomatik"></div>
          <div class="alan"><label>Tedarik süresi (hafta)</label><input id="h_tedarik" type="number" min="1" max="12" placeholder="varsayılan"></div>
          <div class="alan"><label>Planlama tarihi</label><input id="h_tarih" type="date"></div>
        </div>
        <p class="not" style="margin:0 0 12px">Servis seviyesi: <b>%${D.servis * 100}</b> (sağ üstten değiştirilebilir)</p>
        <button class="dugme ana-d" style="width:100%" type="submit">${ikon("hedef")}Hesapla</button>
        <div class="dugmeler"><button type="button" class="dugme kucuk" id="ornekDoldur">Örnek değerleri doldur</button><button type="button" class="dugme kucuk" id="temizle">Temizle</button></div>
      </form>
      <div id="sonuc">${bosSonuc}</div>
    </div>`;
}
function sonucKarti(r) {
  const top = Math.max(r.hedef_stok, r.eldeki_ve_yoldaki) * 1.08 || 1, w = x => Math.max(0, Math.min(100, x / top * 100));
  return `<div class="kart oneri-kart ${r.durum_kodu}">
    ${kartBas("Sipariş önerisi", `${esc(r.urun.aciklama)} · ${esc(r.urun.grup)}`, rozet(r.durum_kodu))}
    <div class="izgara k2" style="margin:0">
      <div><div class="buyuk-sayi">${sayi(r.siparis_miktari)}<small>adet</small></div>
        <p class="not" style="margin-top:8px">${r.tahmini_siparis_tutari != null ? `Tahmini tutar <b>${para(r.tahmini_siparis_tutari, 2)}</b> · ` : ""}${r.stok_yetme_suresi_gun != null ? `Mevcut stok <b>${sayi(r.stok_yetme_suresi_gun)} gün</b> yeter` : ""}</p>
        <p style="color:var(--metin-2);font-size:13px">${esc(r.aciklama)}</p>
        <div class="stok-cubuk"><div class="cizgi-ad"><span>Eldeki + yoldaki</span><b>${sayi(r.eldeki_ve_yoldaki)}</b></div><div class="bar"><div style="width:${w(r.eldeki_ve_yoldaki)}%;background:var(--mavi)"></div></div></div>
        <div class="stok-cubuk"><div class="cizgi-ad"><span>Hedef stok</span><b>${sayi(r.hedef_stok)}</b></div><div class="bar"><div style="width:${w(r.stok_ihtiyaci)}%;background:var(--vurgu)"></div><div style="width:${w(r.guvenlik_stogu)}%;background:var(--vurgu);opacity:.45"></div></div></div>
        <div class="lejant"><span><i style="background:var(--vurgu)"></i>Tahmini ihtiyaç</span><span><i style="background:var(--vurgu);opacity:.45"></i>Güvenlik stoğu</span></div>
      </div>
      <div>
        <div class="liste-satir"><span>Tahmini haftalık satış</span><b>${sayi(r.tahmini_haftalik_talep, 1)}</b></div>
        <div class="liste-satir"><span>Planlama ufku</span><b>${r.ufuk_hafta} hafta</b></div>
        <div class="liste-satir"><span>Tahmini ihtiyaç</span><b>${sayi(r.stok_ihtiyaci)}</b></div>
        <div class="liste-satir"><span>+ Güvenlik stoğu</span><b>${sayi(r.guvenlik_stogu)}</b></div>
        <div class="liste-satir"><span>− Eldeki ve yoldaki</span><b>${sayi(r.eldeki_ve_yoldaki)}</b></div>
        <div class="liste-satir"><span>= Sipariş</span><b style="color:var(--vurgu)">${sayi(r.siparis_miktari)} adet</b></div>
        <div class="liste-satir"><span>Model</span><b>${esc(r.model)}</b></div>
      </div>
    </div>
    <h3 style="font-size:14px;margin:18px 0 4px">Neden bu öneri?</h3>${etkenListe(r.etkenler)}
  </div>`;
}

/* ------------------------------------------------------------------ Kategori Analizi */
async function kategoriSayfa() {
  const k = await bellek("kategoriler", "/api/kategoriler");
  const ist = [...k.istatistik];
  SAYFALAR.kategoriler.sonra = () => {
    const r = RENK(), aylar = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
    grafik("devirGrafik", {
      type: "bar",
      data: {labels: ist.map(x => x.urun_grubu), datasets: [
        {label: "Ortalama devir hızı", data: ist.map(x => x.devir_hizi_ort), backgroundColor: r.vurgu, borderRadius: 6},
        {label: "Standart sapma", data: ist.map(x => x.devir_hizi_std), backgroundColor: r.mavi + "88", borderRadius: 6}]},
      options: {plugins: {legend: {position: "bottom"}}, scales: {x: {grid: {display: false}, ticks: {autoSkip: false, maxRotation: 30}}}},
    });
    const gruplar = Object.keys(k.mevsimsellik).filter(x => x !== "ay");
    grafik("mevsimGrafik", {
      type: "line",
      data: {labels: k.mevsimsellik.ay.map(a => aylar[a - 1]), datasets: gruplar.map((g, i) => ({label: g, data: k.mevsimsellik[g], borderColor: r.seri[i], backgroundColor: r.seri[i], tension: .35, pointRadius: 2, borderWidth: 2}))},
      options: {interaction: {mode: "index", intersect: false}, plugins: {legend: {position: "bottom"}, tooltip: {callbacks: {label: c => `${c.dataset.label}: ${sayi(c.raw, 2)}`}}},
        scales: {y: {title: {display: true, text: "Talep endeksi (1 = yıllık ortalama)"}}, x: {grid: {display: false}}}},
    });
    const ciro = Object.entries(k.ciro);
    grafik("ciroGrafik", {
      type: "doughnut",
      data: {labels: ciro.map(c => c[0]), datasets: [{data: ciro.map(c => c[1]), backgroundColor: r.seri, borderColor: r.zemin, borderWidth: 2}]},
      options: {cutout: "62%", plugins: {legend: {position: "right"}, tooltip: {callbacks: {label: c => `${c.label}: ${para(c.raw)}`}}}},
    });
    grafik("paretoGrafik", {
      type: "line",
      data: {labels: k.pareto.urun_yuzde.map(x => "%" + sayi(x)), datasets: [
        {label: "Kümülatif ciro payı", data: k.pareto.ciro_yuzde, borderColor: r.vurgu, backgroundColor: r.vurgu + "1f", fill: true, pointRadius: 0, tension: .3},
        {label: "%80 (A)", data: k.pareto.urun_yuzde.map(() => 80), borderColor: r.kirmizi, borderDash: [5, 5], pointRadius: 0, borderWidth: 1},
        {label: "%95 (B)", data: k.pareto.urun_yuzde.map(() => 95), borderColor: r.mavi, borderDash: [5, 5], pointRadius: 0, borderWidth: 1}]},
      options: {plugins: {legend: {position: "bottom"}}, scales: {x: {ticks: {maxTicksLimit: 10}, title: {display: true, text: "Ürünlerin yüzdesi (cirosu yüksekten düşüğe)"}}, y: {max: 100, ticks: {callback: v => "%" + v}}}},
    });
    const kor = Object.entries(k.korelasyon);
    const adlar = {ort_8h: "8 hf ortalama", ort_4h: "4 hf ortalama", ort_12h: "12 hf ortalama", gecen_yil_ayni_donem: "Geçen yıl aynı dönem", std_8h: "Satış dalgalanması",
      onceki_hafta: "Geçen hafta", tedarik_suresi_hafta: "Tedarik süresi", satis_sikligi_12h: "Satış sıklığı", trend: "Trend", birim_fiyat: "Birim fiyat", hafta_sin: "Mevsim (sin)", hafta_cos: "Mevsim (cos)"};
    grafik("korGrafik", {
      type: "bar",
      data: {labels: kor.map(x => adlar[x[0]] || x[0]), datasets: [{data: kor.map(x => x[1]), backgroundColor: kor.map(x => x[1] >= 0 ? r.vurgu : r.mavi), borderRadius: 5}]},
      options: {indexAxis: "y", plugins: {legend: {display: false}}, scales: {x: {min: -0.2, max: 1}, y: {grid: {display: false}}}},
    });
    const tablo = () => {
      $("#istTablo").innerHTML = `<thead><tr>${[["urun_grubu", "Kategori"], ["urun_sayisi", "Ürün", 1], ["devir_hizi_ort", "Devir hızı ort.", 1], ["devir_hizi_std", "Std", 1], ["devir_hizi_medyan", "Medyan", 1],
        ["devir_hizi_min", "Min", 1], ["devir_hizi_max", "Max", 1], ["stokta_kalma_gun_ort", "Rafta kalma (gün)", 1], ["haftalik_talep_ort", "Haftalık talep", 1], ["karsilama_orani_ort", "Karşılama", 1], ["tedarik_suresi_ort", "Tedarik (hf)", 1]]
        .map(([key, ad, s]) => `<th class="siralanir ${s ? "s" : ""}" data-k="${key}">${ad}</th>`).join("")}</tr></thead>
        <tbody>${ist.map(x => `<tr><td><b>${esc(x.urun_grubu)}</b></td><td class="s">${x.urun_sayisi}</td><td class="s"><b>${sayi(x.devir_hizi_ort, 2)}</b></td><td class="s">${sayi(x.devir_hizi_std, 2)}</td>
          <td class="s">${sayi(x.devir_hizi_medyan, 2)}</td><td class="s">${sayi(x.devir_hizi_min, 2)}</td><td class="s">${sayi(x.devir_hizi_max, 2)}</td><td class="s">${sayi(x.stokta_kalma_gun_ort, 1)}</td>
          <td class="s">${sayi(x.haftalik_talep_ort, 1)}</td><td class="s">%${sayi(x.karsilama_orani_ort * 100, 0)}</td><td class="s">${sayi(x.tedarik_suresi_ort, 1)}</td></tr>`).join("")}</tbody>`;
      $$("#istTablo th").forEach(th => th.onclick = () => { const kk = th.dataset.k; const yon = tablo.k === kk ? -tablo.yon : -1; tablo.k = kk; tablo.yon = yon; ist.sort((a, b) => (a[kk] > b[kk] ? 1 : -1) * yon); tablo(); });
    };
    tablo();
  };
  const enHizli = ist[0], enYavas = ist.at(-1), toplamCiro = Object.values(k.ciro).reduce((a, b) => a + b, 0);
  return `
    <div class="izgara k4">
      ${kpi("kutu", "vurgu", ist.length, "Ürün kategorisi", `${sayi(ist.reduce((t, x) => t + x.urun_sayisi, 0))} ürün`)}
      ${kpi("yukari", "yesil", esc(enHizli.urun_grubu), "En hızlı dönen", `yılda ${sayi(enHizli.devir_hizi_ort, 1)} kez`)}
      ${kpi("saat", "kirmizi", esc(enYavas.urun_grubu), "En yavaş dönen", `≈ ${sayi(enYavas.stokta_kalma_gun_ort)} gün rafta`)}
      ${kpi("para", "", para(toplamCiro / 2), "Yıllık ortalama ciro", `${k.abc.A} ürün cironun %80'ini yapıyor`)}
    </div>
    <div class="izgara k2">
      <div class="kart">${kartBas("Stok devir hızı", "Bir yılda stoğun kaç kez yenilendiği; yüksek değer, ürünün rafta az beklediğini gösterir")}<div class="grafik-kap"><canvas id="devirGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Mevsimsellik", "Aylara göre talep endeksi · lejanttan kategori gizleyip açabilirsiniz")}<div class="grafik-kap"><canvas id="mevsimGrafik"></canvas></div></div>
    </div>
    <div class="izgara k3">
      <div class="kart">${kartBas("Ciro payı", "Kategorilerin toplam cirodaki payı")}<div class="grafik-kap kisa"><canvas id="ciroGrafik"></canvas></div></div>
      <div class="kart">${kartBas("ABC analizi", `A: ${k.abc.A} · B: ${k.abc.B} · C: ${k.abc.C} ürün`)}<div class="grafik-kap kisa"><canvas id="paretoGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Stok ihtiyacını belirleyen etkenler", "Özelliklerin stok ihtiyacıyla korelasyonu")}<div class="grafik-kap kisa"><canvas id="korGrafik"></canvas></div></div>
    </div>
    <div class="kart">${kartBas("Kategori istatistikleri", "Sütun başlıklarına tıklayarak sıralayın")}<div class="tablo-kap"><table id="istTablo"></table></div>
      <p class="not">Stok devir hızı = yıllık satış / ortalama stok. Değerler, haftalık gözden geçirmeli hedef stok politikasıyla yapılan stok simülasyonundan hesaplanır.</p></div>`;
}

/* ------------------------------------------------------------------ Tahmin Modeli */
async function modelSayfa() {
  const m = await bellek("model", "/api/model"), d = m.degerlendirme, gv = d.grafik_verisi;
  const sec = d.sonuclar.find(s => `${s.model} (${s.asama})` === d.secilen_model), ref = d.sonuclar[0];
  const modeller = d.sonuclar.filter(s => s.asama !== "Referans"), adlar = [...new Set(modeller.map(s => s.model))];
  SAYFALAR.model.sonra = () => {
    const r = RENK(), bul = (a, s) => modeller.find(x => x.model === a && x.asama === s);
    grafik("rmseGrafik", {
      type: "bar",
      data: {labels: adlar, datasets: [
        {label: "Temel", data: adlar.map(a => bul(a, "Temel").RMSE), backgroundColor: r.mavi + "77", borderRadius: 6},
        {label: "İyileştirilmiş", data: adlar.map(a => bul(a, "İyileştirilmiş").RMSE), backgroundColor: r.vurgu, borderRadius: 6},
        {label: "Basit kural", type: "line", data: adlar.map(() => ref.RMSE), borderColor: r.kirmizi, borderDash: [6, 4], pointRadius: 0, borderWidth: 1.5}]},
      options: {plugins: {legend: {position: "bottom"}}, scales: {y: {beginAtZero: true, title: {display: true, text: "Test RMSE (adet)"}}, x: {grid: {display: false}}}},
    });
    const katlar = Object.keys(d.cv_r2_katlar).filter(k => k.includes("İyileştirilmiş"));
    grafik("cvGrafik", {
      type: "bar",
      data: {labels: d.cv_kat_donemleri.map((p, i) => `Kat ${i + 1}`), datasets: katlar.map((k, i) => ({label: k.replace(" (İyileştirilmiş)", ""), data: d.cv_r2_katlar[k], backgroundColor: [r.mavi, r.seri[4], r.vurgu][i], borderRadius: 4}))},
      options: {plugins: {legend: {position: "bottom"}, tooltip: {callbacks: {title: c => `${c[0].label}: ${d.cv_kat_donemleri[c[0].dataIndex]}`, label: c => `${c.dataset.label}: R² ${sayi(c.raw, 3)}`}}},
        scales: {y: {min: -0.2, max: 1, title: {display: true, text: "R²"}}, x: {grid: {display: false}}}},
    });
    const zaman = Object.keys(gv.zaman).filter(k => !["hafta", "gercek"].includes(k));
    grafik("zamanGrafik", {
      type: "line",
      data: {labels: gv.zaman.hafta.map(tarih), datasets: [
        {label: "Gerçekleşen", data: gv.zaman.gercek, borderColor: r.metin, borderWidth: 2.5, pointRadius: 0, tension: .3},
        ...zaman.map((k, i) => ({label: k.replace(" (İyileştirilmiş)", ""), data: gv.zaman[k], borderColor: [r.mavi, r.seri[4], r.vurgu][i], borderDash: k === d.secilen_model ? [] : [5, 4], borderWidth: k === d.secilen_model ? 2.5 : 1.5, pointRadius: 0, tension: .3}))]},
      options: {interaction: {mode: "index", intersect: false}, plugins: {legend: {position: "bottom"}}, scales: {y: eksenSayi, x: {grid: {display: false}}}},
    });
    const lim = Math.ceil(Math.max(...gv.dagilim.gercek) * 0.6 / 500) * 500;
    grafik("dagilimGrafik", {
      type: "scatter",
      data: {datasets: [{label: "Ürün-hafta", data: gv.dagilim.gercek.map((g, i) => ({x: g, y: gv.dagilim.tahmin[i]})), backgroundColor: r.vurgu + "66", pointRadius: 2.5},
        {label: "Mükemmel tahmin", type: "line", data: [{x: 0, y: 0}, {x: lim, y: lim}], borderColor: r.kirmizi, borderDash: [6, 4], pointRadius: 0, borderWidth: 1.5}]},
      options: {plugins: {legend: {position: "bottom"}}, scales: {x: {max: lim, ...eksenSayi, title: {display: true, text: "Gerçek stok ihtiyacı"}}, y: {max: lim, ...eksenSayi, title: {display: true, text: "Tahmin"}}}},
    });
    grafik("hataGrafik", {
      type: "bar",
      data: {labels: gv.hata_histogram.orta.map(x => sayi(x)), datasets: [{data: gv.hata_histogram.sayi, backgroundColor: gv.hata_histogram.orta.map(x => x >= 0 ? r.vurgu : r.mavi), barPercentage: 1, categoryPercentage: 1}]},
      options: {plugins: {legend: {display: false}}, scales: {x: {ticks: {maxTicksLimit: 8}, title: {display: true, text: "Hata (gerçek − tahmin), adet"}, grid: {display: false}}, y: {title: {display: true, text: "Gözlem sayısı"}}}},
    });
    grafik("kGrafik", {
      type: "line",
      data: {labels: gv.knn_k.k, datasets: [{label: "CV RMSE", data: gv.knn_k.cv_rmse, borderColor: r.vurgu, backgroundColor: r.vurgu, pointRadius: 4, tension: .3}]},
      options: {plugins: {legend: {display: false}}, scales: {x: {title: {display: true, text: "Komşu sayısı (k)"}}, y: {title: {display: true, text: "CV RMSE"}}}},
    });
    grafik("grupHataGrafik", {
      type: "bar",
      data: {labels: d.grup_hatalari.map(g => g.urun_grubu), datasets: [{label: "R²", data: d.grup_hatalari.map(g => g.R2), backgroundColor: r.yesil, borderRadius: 5}]},
      options: {indexAxis: "y", plugins: {legend: {display: false}}, scales: {x: {min: 0, max: 1}, y: {grid: {display: false}}}},
    });
  };
  const fark = (1 - sec.CV_RMSE_ort / (d.sonuclar.find(s => s.model === "Doğrusal Regresyon" && s.asama === "Temel").CV_RMSE_ort)) * 100;
  return `
    <div class="izgara k4">
      ${kpi("model", "vurgu", esc(sec.model.replace(" Regresyon", "")), "Kullanılan model", "en düşük çapraz doğrulama hatası")}
      ${kpi("hedef", "yesil", sayi(sec.R2, 2), "Test R²", "talepteki değişimin açıklanan oranı")}
      ${kpi("dalga", "", sayi(sec.MAE, 0) + " adet", "Ortalama mutlak hata", `WAPE %${sayi(sec.WAPE, 1)}`)}
      ${kpi("devir", "", sayi(sec.CV_R2_ort, 2) + " ± " + sayi(sec.CV_R2_std, 2), "Çapraz doğrulama R²", `${d.cv_kat} katlı, zamana göre`)}
    </div>
    <div class="izgara k2">
      <div class="kart metin">${kartBas("Model nasıl çalışır?")}
        <p>Her ürün ve hafta için <b>son 4, 8 ve 12 haftanın satış ortalamaları</b>, satışların dalgalanması, satış sıklığı, <b>geçen yılın aynı dönemi</b>, yılın haftası,
        tedarik süresi, fiyat ve kategori bilgisi hesaplanır. Model bu bilgilerden <b>önümüzdeki dönemin haftalık satış hızını</b> öğrenir; tahmin, tedarik süresi + 1 haftalık
        plan ufkuyla çarpılarak stok ihtiyacına dönüştürülür.</p>
        <p>Üç algoritma (Doğrusal, Polinomsal ve KNN regresyon) varsayılan ve iyileştirilmiş ayarlarla karşılaştırıldı. Seçim, test verisine bakılmadan
        <b>zamana göre çapraz doğrulama</b> hatasına göre yapıldı.</p>
        <p class="not">Eğitim: ${sayi(d.egitim_satiri)} ürün-hafta · Test: ${sayi(d.test_satiri)} ürün-hafta (${tarih(d.test_baslangic)} sonrası)</p></div>
      <div class="kart">${kartBas("Test RMSE karşılaştırması", "Kırmızı çizgi: son 8 haftanın ortalamasını kullanan basit kural")}<div class="grafik-kap kisa"><canvas id="rmseGrafik"></canvas></div></div>
    </div>
    <div class="kart">${kartBas("Model karşılaştırması", "Vurgulu satır kullanılan model")}<div class="tablo-kap"><table>
      <thead><tr><th>Model</th><th>Sürüm</th><th class="s">RMSE</th><th class="s">MAE</th><th class="s">R²</th><th class="s">WAPE</th><th class="s">CV RMSE</th><th class="s">CV R²</th><th>Ayarlar</th></tr></thead>
      <tbody>${d.sonuclar.map(s => `<tr class="${s === sec ? "vurgulu" : ""}"><td><b>${esc(s.model)}</b></td><td>${esc(s.asama)}</td><td class="s">${sayi(s.RMSE, 1)}</td><td class="s">${sayi(s.MAE, 1)}</td>
        <td class="s">${sayi(s.R2, 3)}</td><td class="s">%${sayi(s.WAPE, 1)}</td><td class="s">${s.CV_RMSE_ort ? sayi(s.CV_RMSE_ort, 1) : "–"}</td>
        <td class="s">${s.CV_R2_ort != null ? `${sayi(s.CV_R2_ort, 3)} ± ${sayi(s.CV_R2_std, 3)}` : "–"}</td>
        <td class="not" style="margin:0">${s.parametreler ? Object.entries(s.parametreler).map(([k, v]) => `${k}=${v}`).join(", ") || "varsayılan" : "–"}</td></tr>`).join("")}</tbody></table></div>
      <p class="not">Seçilen model, çapraz doğrulama hatasını varsayılan doğrusal modele göre %${sayi(fark, 1)} azaltır. İyileştirme: GridSearchCV ile hiperparametre ayarı, aykırı özellik kırpma ve tahmin üst sınırı.</p></div>
    <div class="izgara k2">
      <div class="kart">${kartBas("Test döneminde toplam stok ihtiyacı", "Tüm ürünlerin haftalık toplamı: gerçekleşen ve tahmin")}<div class="grafik-kap"><canvas id="zamanGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Zaman serisi çapraz doğrulama", "Her katta R² · bir çubuğun üzerine gelerek dönemi görün")}<div class="grafik-kap"><canvas id="cvGrafik"></canvas></div></div>
    </div>
    <div class="izgara k3">
      <div class="kart">${kartBas("Gerçek ve tahmin", `${esc(d.secilen_model)} · 800 örnek`)}<div class="grafik-kap kisa"><canvas id="dagilimGrafik"></canvas></div></div>
      <div class="kart">${kartBas("Hata dağılımı", "Hataların sıfır çevresinde toplanması beklenir")}<div class="grafik-kap kisa"><canvas id="hataGrafik"></canvas></div></div>
      <div class="kart">${kartBas("KNN: komşu sayısı seçimi", "Küçük k gürültüye duyarlı, büyük k aşırı düzleşir")}<div class="grafik-kap kisa"><canvas id="kGrafik"></canvas></div></div>
    </div>
    <div class="kart">${kartBas("Kategorilere göre tahmin başarısı", "Test dönemi R²")}<div class="grafik-kap kisa"><canvas id="grupHataGrafik"></canvas></div></div>`;
}

/* ------------------------------------------------------------------ Geçmiş */
function gecmisSayfa() {
  const l = gecmisOku();
  SAYFALAR.gecmis.sonra = () => {
    $("#gecmisCsv")?.addEventListener("click", () => csvIndir("rafta_hesaplama_gecmisi.csv", ["Tarih", "Ürün", "Kod", "Kategori", "Eldeki", "Yolda", "Haftalık satış", "Tedarik (hf)", "Servis", "Sipariş", "Tutar (₺)", "Durum"],
      l.map(g => [new Date(g.zaman).toLocaleString("tr-TR"), g.urun, g.kod || "", g.grup, g.stok, g.yolda, g.hiz ?? "", g.tedarik, "%" + g.servis * 100, g.siparis, g.tutar, DURUM[g.durum]])));
    $("#gecmisSil")?.addEventListener("click", () => { if (confirm("Tüm hesaplama geçmişi silinsin mi?")) { gecmisYaz([]); yonlendir(); } });
    $$("[data-ac]").forEach(b => b.onclick = () => {
      const g = l[b.dataset.ac];
      D.hesaplaOn = {mod: g.mod || (g.kod ? "urun" : "manuel"), kod: g.kod, ad: g.urun, grup: g.grup, stok: g.stok, yolda: g.yolda, hiz: g.hiz, std: g.std, tedarik: g.tedarik, otomatik: true};
      location.hash = "#hesapla";
    });
    $$("[data-sil]").forEach(b => b.onclick = () => { l.splice(b.dataset.sil, 1); gecmisYaz(l); yonlendir(); });
  };
  if (!l.length) return `<div class="kart bos"><div class="simge">${ikon("saat")}</div><h3>Henüz hesaplama yok</h3><p>Sipariş Hesapla sayfasında yaptığınız hesaplamalar burada listelenir.</p>
    <div class="cipler"><button onclick="location.hash='#hesapla'">Sipariş hesapla</button></div></div>`;
  return `<div class="kart">${kartBas("Hesaplamalar", "Yalnızca bu tarayıcıda saklanır, sunucuya gönderilmez",
    `<div class="dugmeler" style="margin:0"><button class="dugme kucuk" id="gecmisCsv">${ikon("indir")}CSV indir</button><button class="dugme kucuk tehlike" id="gecmisSil">${ikon("cop")}Geçmişi temizle</button></div>`)}
    <div class="tablo-kap"><table><thead><tr><th>Tarih</th><th>Ürün</th><th class="s">Eldeki</th><th class="s">Haftalık satış</th><th class="s">Tedarik</th><th class="s">Servis</th><th class="s">Sipariş</th><th class="s">Tutar</th><th>Durum</th><th></th></tr></thead>
    <tbody>${l.map((g, i) => `<tr><td>${new Date(g.zaman).toLocaleString("tr-TR", {dateStyle: "short", timeStyle: "short"})}</td><td class="urun"><b>${esc(g.urun)}</b><small>${esc(g.kod || "manuel")} · ${esc(g.grup)}</small></td>
      <td class="s">${sayi(g.stok)}</td><td class="s">${g.hiz != null ? sayi(g.hiz, 1) : "geçmişten"}</td><td class="s">${g.tedarik} hf</td><td class="s">%${g.servis * 100}</td><td class="s"><b>${sayi(g.siparis)}</b></td><td class="s">${para(g.tutar, 2)}</td>
      <td>${rozet(g.durum)}</td><td class="s" style="white-space:nowrap"><button class="dugme kucuk" data-ac="${i}">Aç</button> <button class="dugme kucuk tehlike" data-sil="${i}">Sil</button></td></tr>`).join("")}</tbody></table></div></div>`;
}

/* ------------------------------------------------------------------ Hakkında */
async function hakkindaSayfa() {
  const m = await bellek("model", "/api/model"), t = m.temizlik, h = m.ham, y = t.yerellestirme;
  const kategoriler = await bellek("kategoriler", "/api/kategoriler");
  return `
    <div class="kart metin" style="margin-bottom:16px">
      <div style="display:flex;gap:16px;align-items:center;margin-bottom:6px"><div class="logo-isaret" style="width:48px;height:48px;border-radius:14px"><svg class="ik" viewBox="0 0 24 24" style="width:26px;height:26px"><path d="M3 8h18M3 18h18M6 8V5h5v3M13 18v-4h5v4M6 18v-6h4v6"/></svg></div>
        <div><h2 style="margin:0;font-size:22px;color:var(--metin)">Rafta</h2><span class="not" style="margin:0">Akıllı stok ve sipariş planlama</span></div></div>
      <p>Rafta, perakende ve toptan satış yapan işletmelerin <b>her ürün için ne zaman ve ne kadar sipariş vermesi gerektiğini</b> belirlemesine yardımcı olan bir karar destek uygulamasıdır.
      Geçmiş satış hızını, mevsimselliği ve tedarik süresini makine öğrenmesiyle birleştirerek stok ihtiyacını tahmin eder; eldeki stokla karşılaştırıp sipariş önerisi üretir.</p>
      <p>Amaç iki maliyet arasında denge kurmaktır: <b>stoksuz kalıp satış kaçırmak</b> ve <b>gereğinden fazla stokla sermaye bağlamak</b>.</p>
    </div>
    <div class="kart" style="margin-bottom:16px">${kartBas("Nasıl çalışır?")}
      <div class="adimlar">
        <div class="adim"><div class="no">1</div><b>Satış verisi temizlenir</b><p>Tekrar eden kayıtlar, iptal ve iadeler, hatalı fiyatlar ve stok düzeltmeleri ayıklanır; satışlar ürün-hafta bazında toplanır.</p></div>
        <div class="adim"><div class="no">2</div><b>Talep sinyalleri çıkarılır</b><p>Son 4, 8, 12 haftanın satış hızı, dalgalanma, geçen yılın aynı dönemi ve yılın haftası hesaplanır.</p></div>
        <div class="adim"><div class="no">3</div><b>İhtiyaç tahmin edilir</b><p>Makine öğrenmesi modeli, sipariş gelene kadar ve bir sonraki kontrole kadar satılacak miktarı tahmin eder.</p></div>
        <div class="adim"><div class="no">4</div><b>Sipariş önerilir</b><p>İhtiyaca güvenlik stoğu eklenir, eldeki ve yoldaki stok çıkarılır; ürün acil, sipariş ver veya yeterli olarak işaretlenir.</p></div>
      </div></div>
    <div class="izgara k2">
      <div class="kart metin">${kartBas("Formüller")}
        <div class="liste-satir"><span>Planlama ufku</span><b>tedarik süresi + 1 hafta</b></div>
        <div class="liste-satir"><span>Stok ihtiyacı</span><b>model tahmini (ufuk boyunca satış)</b></div>
        <div class="liste-satir"><span>Güvenlik stoğu</span><b>z × σ × √ufuk</b></div>
        <div class="liste-satir"><span>Hedef stok</span><b>ihtiyaç + güvenlik stoğu</b></div>
        <div class="liste-satir"><span>Sipariş</span><b>hedef − eldeki − yoldaki</b></div>
        <div class="liste-satir"><span>Servis seviyesi z</span><b>%90 → 1,28 · %95 → 1,65 · %99 → 2,33</b></div>
        <p class="not">σ, son 8 haftanın satışlarının standart sapmasıdır. Servis seviyesi, sipariş dönemi boyunca stoğun bitmeme olasılığıdır.</p></div>
      <div class="kart metin">${kartBas("Veri")}
        <p>Uygulama, bir hediyelik eşya ve ev ürünleri toptancısının <b>${tarih(y.uyarlanmis_donem[0])} – ${tarih(y.uyarlanmis_donem[1])}</b> dönemine ait
        <b>${sayi(t.temiz_satir)}</b> satış hareketiyle çalışmaktadır.</p>
        <ul><li>En düzenli satılan <b>${t.urun_sayisi} ürün</b> × ${t.hafta_sayisi} hafta</li>
        <li>${Object.keys(kategoriler.tedarik_varsayimi).length} ürün kategorisi, ABC sınıflandırması</li>
        <li>Fiyatlar Türk lirası (₺) cinsindendir</li></ul>
        <p class="not">Kaynak: ${esc(y.kaynak)} (${sayi(h.satir_sayisi)} gerçek işlem, ${tarih(h.tarih_araligi[0])} – ${tarih(h.tarih_araligi[1])}).
        Veri Türkiye pazarına uyarlanmıştır: tarihler ${y.tarih_kaydirma_hafta} hafta (~15 yıl) ileri kaydırılmış, ürün adları Türkçeleştirilmiş,
        fiyatlar TL'ye çevrilmiştir (£ × ${y.fiyat_carpani}, mağaza fiyatına yuvarlanmış). Satış adetleri değiştirilmemiştir.</p></div>
    </div>
    <div class="izgara k2">
      <div class="kart metin">${kartBas("Varsayımlar ve sınırlar")}
        <ul><li>Veri setinde <b>tedarik süresi</b> bulunmadığından kategori bazında 1–4 hafta varsayılmıştır.</li>
        <li>Veri setinde <b>stok seviyesi</b> bulunmadığından güncel stok, stok devir hızı ve karşılama oranı simülasyonla üretilmiştir.</li>
        <li>Tahminler geçmiş satış örüntülerine dayanır; kampanya, fiyat değişikliği gibi olağandışı durumları öngöremez.</li>
        <li>Öneriler karar desteği içindir; son karar planlamacıya aittir.</li></ul></div>
      <div class="kart metin">${kartBas("Geliştiriciler için")}
        <p>Tüm hesaplamalar REST API üzerinden de kullanılabilir. Örneğin bir ERP veya e-ticaret sistemi, <code>POST /api/tahmin</code> ile ürünün stok ve satış bilgisini gönderip sipariş önerisi alabilir.</p>
        <div class="dugmeler"><a class="dugme" href="/docs" target="_blank">API dokümantasyonu</a></div></div>
    </div>`;
}

/* ================================================================== açılış introsu */
function introOynat() {
  const intro = $("#intro");
  if (!intro) return;
  const kapat = () => { intro.remove(); document.documentElement.classList.add("intro-yok"); };
  if (document.documentElement.classList.contains("intro-yok")) { kapat(); return; }
  sessionStorage.setItem("rafta.intro", "1");
  const azHareket = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!azHareket) {  // aşağıdan yükselen küçük kutular
    $("#introParcacik").innerHTML = Array.from({length: 18}, () => {
      const b = 6 + Math.random() * 14;
      return `<span style="left:${Math.random() * 100}%;width:${b}px;height:${b}px;animation-duration:${3.5 + Math.random() * 3}s;animation-delay:${Math.random() * 1.5}s"></span>`;
    }).join("");
  }
  let bitti = false;
  const bitir = () => {
    if (bitti) return; bitti = true;
    intro.classList.add("bitti");
    setTimeout(kapat, 850);
  };
  setTimeout(bitir, azHareket ? 1200 : 3600);
  intro.addEventListener("click", bitir);
  document.addEventListener("keydown", bitir, {once: true});
}

/* ================================================================== başlangıç */
introOynat();
function servisAyarla(v) {
  D.servis = v; localStorage.setItem("rafta.servis", v);
  $$("#servisSec button").forEach(b => b.classList.toggle("aktif", b.dataset.v === v));
}
function temaAyarla(t) {
  document.documentElement.dataset.tema = t; localStorage.setItem("rafta.tema", t);
  $("#temaDugme span").textContent = t === "koyu" ? "Açık temaya geç" : "Koyu temaya geç";
}
async function acilSayaci() {
  try { const p = await panelGetir(); const s = $("#acilSayac"); s.textContent = p.kpi.acil; s.hidden = !p.kpi.acil; } catch { /* yoksay */ }
}

servisAyarla(D.servis);
temaAyarla(document.documentElement.dataset.tema);
$$("#servisSec button").forEach(b => b.onclick = () => { if (b.dataset.v === D.servis) return; servisAyarla(b.dataset.v); acilSayaci(); yonlendir(); bildir(`Servis seviyesi %${b.dataset.v * 100} olarak ayarlandı`); });
$("#temaDugme").onclick = () => { temaAyarla(document.documentElement.dataset.tema === "koyu" ? "acik" : "koyu"); yonlendir(); };
$("#mobilMenu").onclick = () => $("#yan").classList.toggle("acik");
aramaKur($("#genelArama"), $("#genelOneri"), u => location.hash = "#urun/" + u.StockCode);
window.addEventListener("hashchange", yonlendir);
api("/api/saglik").then(s => {
  $("#sistemNokta").classList.add("ok"); $("#sistemYazi").textContent = "Sistem çalışıyor";
  $("#sistemAlt").textContent = `${s.urun_sayisi} ürün · model hazır`;
}).catch(() => { $("#sistemYazi").textContent = "Sunucuya ulaşılamıyor"; });
acilSayaci();
yonlendir();
