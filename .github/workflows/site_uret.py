"""futbol.db dosyasından docs/index.html sayfasını üretir."""
import sqlite3
from datetime import datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

KOK = Path(__file__).resolve().parent
LIGLER = {"T1": "Süper Lig", "E0": "Premier Lig", "SP1": "La Liga",
          "I1": "Serie A", "D1": "Bundesliga", "F1": "Ligue 1"}
# Kaynaktaki yazım -> sitede görünen ad (listede olmayanlar aynen gösterilir)
ADLAR = {
    "Ad. Demirspor": "Adana Demirspor", "Amedspor": "Amed SK", "Ankaragucu": "Ankaragücü",
    "Besiktas": "Beşiktaş", "Buyuksehyr": "Başakşehir", "Corum": "Çorum FK",
    "Eyupspor": "Eyüpspor", "Fenerbahce": "Fenerbahçe", "Gaziantep": "Gaziantep FK",
    "Genclerbirligi": "Gençlerbirliği", "Goztep": "Göztepe", "Istanbulspor": "İstanbulspor",
    "Karagumruk": "Karagümrük", "Kasimpasa": "Kasımpaşa",
    "Man City": "Manchester City", "Man United": "Manchester United",
    "Nott'm Forest": "Nottingham Forest", "Hull": "Hull City", "Wolves": "Wolverhampton",
    "Ath Bilbao": "Athletic Bilbao", "Ath Madrid": "Atlético Madrid", "Alaves": "Alavés",
    "Almeria": "Almería", "Cadiz": "Cádiz", "Espanol": "Espanyol", "La Coruna": "Deportivo La Coruña",
    "Leganes": "Leganés", "Malaga": "Málaga", "Santander": "Racing Santander",
    "Sociedad": "Real Sociedad", "Vallecano": "Rayo Vallecano",
    "Ein Frankfurt": "Eintracht Frankfurt", "FC Koln": "Köln", "M'gladbach": "Mönchengladbach",
    "Paris SG": "Paris Saint-Germain", "St Etienne": "Saint-Étienne",
}
TR, UK = ZoneInfo("Europe/Istanbul"), ZoneInfo("Europe/London")


def zaman(tarih, saat):
    """Kaynaktaki İngiltere saatini Türkiye saatine çevirir."""
    t = datetime.strptime(f"{tarih} {saat or '12:00'}", "%Y-%m-%d %H:%M")
    return t.replace(tzinfo=UK).astimezone(TR)


def bicim(t, saatli=True):
    return t.strftime("%d.%m.%Y %H:%M" if saatli else "%d.%m.%Y")


def tablo(basliklar, satirlar):
    if not satirlar:
        return "<p>Kayıt yok.</p>"
    h = "".join(f"<th>{b}</th>" for b in basliklar)
    g = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in s) + "</tr>" for s in satirlar)
    return f'<div class="kaydir"><table><tr>{h}</tr>{g}</table></div>'


def ad(takim):
    return ADLAR.get(takim, takim)


def dosya(takim):
    return "".join(c if c.isalnum() else "-" for c in takim.lower()) + ".html"


def bag(takim, yol="takim/"):
    return f'<a href="{yol}{dosya(takim)}">{escape(ad(takim))}</a>'


def skor(a, b):
    return "-" if a is None else f"{a}-{b}"


def sezon_yili(tarih):
    return int(tarih[:4]) - (int(tarih[5:7]) < 7)


def sezon_adi(yil):
    return f"{yil}/{(yil + 1) % 100:02d}"


def rozet(sonuclar):
    return "".join(f'<i class="{f}">{f}</i>' for f in sonuclar)


def bekleyen_ve_gelecek(maclar, simdi):
    """Skoru olmayan maçları (başlamış olanlar, başlamamış olanlar) diye ayırır."""
    liste = sorted(((zaman(m["tarih"], m["saat"]), m) for m in maclar if m["ms_ev"] is None),
                   key=lambda x: x[0])
    return [x for x in liste if x[0] <= simdi], [x for x in liste if x[0] > simdi]


def puan_durumu(maclar):
    """maclar: tarihe göre sıralı, oynanmış maçlar."""
    t = {}
    for m in maclar:
        for takim, at, ye in ((m["ev"], m["ms_ev"], m["ms_dep"]),
                              (m["deplasman"], m["ms_dep"], m["ms_ev"])):
            s = t.setdefault(takim, dict(o=0, g=0, b=0, m=0, a=0, y=0, p=0, form=[]))
            sonuc = "G" if at > ye else "B" if at == ye else "M"
            s["o"] += 1
            s[sonuc.lower()] += 1
            s["a"] += at
            s["y"] += ye
            s["p"] += {"G": 3, "B": 1, "M": 0}[sonuc]
            s["form"].append(sonuc)
    return sorted(t.items(), key=lambda x: (-x[1]["p"], x[1]["y"] - x[1]["a"], -x[1]["a"], x[0]))


def lig_bolumu(db, kod, simdi):
    hepsi = db.execute("SELECT * FROM maclar WHERE lig=? ORDER BY tarih, saat", (kod,)).fetchall()
    oynanan = [m for m in hepsi if m["ms_ev"] is not None]
    if not oynanan:
        return "<p>Veri yok.</p>"
    yil = sezon_yili(oynanan[-1]["tarih"])
    sezon = [m for m in oynanan if m["tarih"] >= f"{yil}-07-01"]

    puan = [(i, bag(takim), v["o"], v["g"], v["b"], v["m"], v["a"], v["y"], v["a"] - v["y"],
             f"<b>{v['p']}</b>", rozet(v["form"][-5:]))
            for i, (takim, v) in enumerate(puan_durumu(sezon), 1)]

    sonuclar = [(bicim(zaman(m["tarih"], m["saat"]), False), bag(m["ev"]),
                 f"<b>{skor(m['ms_ev'], m['ms_dep'])}</b>", bag(m["deplasman"]),
                 skor(m["iy_ev"], m["iy_dep"]))
                for m in reversed(sezon[-20:])]

    bekleyen, gelecek = bekleyen_ve_gelecek(hepsi, simdi)
    satir = lambda liste: [(bicim(t, bool(m["saat"])), bag(m["ev"]), bag(m["deplasman"]))
                           for t, m in liste]
    basliklar = ["Tarih (TSİ)", "Ev", "Deplasman"]
    bekleyen_html = ("<h2>Sonuç bekleniyor</h2>" + tablo(basliklar, satir(bekleyen))) if bekleyen else ""

    return (f"<h2>Puan durumu {sezon_adi(yil)}</h2>"
            + tablo(["#", "Takım", "O", "G", "B", "M", "AG", "YG", "AV", "P", "Son 5"], puan)
            + bekleyen_html
            + "<h2>Gelecek maçlar</h2>" + tablo(basliklar, satir(gelecek))
            + "<h2>Son sonuçlar</h2>" + tablo(["Tarih", "Ev", "MS", "Deplasman", "İY"], sonuclar))


def takim_sayfasi(takim, kod, maclar, sezon, simdi):
    """maclar: takımın tüm maçları (tarihe göre sıralı). sezon: ligin güncel sezon yılı."""
    oynanan = [m for m in maclar if m["ms_ev"] is not None]
    bu_sezon = [m for m in oynanan if sezon_yili(m["tarih"]) == sezon]

    def bakis(m):
        evde = m["ev"] == takim
        at, ye = (m["ms_ev"], m["ms_dep"]) if evde else (m["ms_dep"], m["ms_ev"])
        return evde, at, ye, "G" if at > ye else "B" if at == ye else "M"

    ozet = []
    for etiket, secim in (("Genel", None), ("İç saha", True), ("Deplasman", False)):
        liste = [bakis(m) for m in bu_sezon if secim is None or bakis(m)[0] == secim]
        n = len(liste)
        g, b, y = (sum(x[3] == h for x in liste) for h in "GBM")
        oran = lambda adet: f"%{round(100 * adet / n)}" if n else "-"
        ozet.append((etiket, n, g, b, y, sum(x[1] for x in liste), sum(x[2] for x in liste),
                     oran(sum(x[1] + x[2] > 2 for x in liste)),
                     oran(sum(x[1] > 0 and x[2] > 0 for x in liste))))

    # İY/MS takımın gözünden: ilk harf ilk yarı, ikinci harf maç sonu
    sayac = {f"{a}/{b}": 0 for a in "GBM" for b in "GBM"}
    for m in bu_sezon:
        if m["iy_ev"] is None:
            continue
        evde, _, _, ms = bakis(m)
        at, ye = (m["iy_ev"], m["iy_dep"]) if evde else (m["iy_dep"], m["iy_ev"])
        iy = "G" if at > ye else "B" if at == ye else "M"
        sayac[f"{iy}/{ms}"] += 1

    bekleyen, gelecek = bekleyen_ve_gelecek(maclar, simdi)
    basliklar = ["Tarih (TSİ)", "Ev", "Deplasman"]
    satir = lambda liste: [(bicim(t, bool(m["saat"])), bag(m["ev"], ""), bag(m["deplasman"], ""))
                           for t, m in liste]

    html = (f'<p><a href="../index.html#{kod}">← {LIGLER[kod]}</a></p><h1>{escape(ad(takim))}</h1>'
            f"<h2>{sezon_adi(sezon)} özeti</h2>"
            + (tablo(["", "O", "G", "B", "M", "AG", "YG", "2,5 üst", "KG var"], ozet)
               if bu_sezon else "<p>Bu sezon bu ligde maç kaydı yok.</p>"))
    if bu_sezon:
        html += ("<h2>İY/MS dağılımı</h2><small>G: galibiyet, B: beraberlik, M: mağlubiyet</small>"
                 + tablo(list(sayac), [list(sayac.values())]))
    if bekleyen:
        html += "<h2>Sonuç bekleniyor</h2>" + tablo(basliklar, satir(bekleyen))
    html += "<h2>Gelecek maçlar</h2>" + tablo(basliklar, satir(gelecek))

    for yil in sorted({sezon_yili(m["tarih"]) for m in oynanan}, reverse=True):
        liste = [(bicim(zaman(m["tarih"], m["saat"]), False), bag(m["ev"], ""),
                  f"<b>{skor(m['ms_ev'], m['ms_dep'])}</b>", bag(m["deplasman"], ""),
                  skor(m["iy_ev"], m["iy_dep"]), rozet(bakis(m)[3]))
                 for m in reversed(oynanan) if sezon_yili(m["tarih"]) == yil]
        html += (f"<h2>{sezon_adi(yil)} maçları</h2>"
                 + tablo(["Tarih", "Ev", "MS", "Deplasman", "İY", ""], liste))
    return html


SABLON = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__BASLIK__</title>
<style>
body{font:15px system-ui,sans-serif;margin:0 auto;max-width:860px;padding:16px;background:#0f1720;color:#e6edf3}
h1{margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}small{color:#8b9bab}
nav{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
button{background:#1b2733;color:inherit;border:0;border-radius:6px;padding:8px 12px;cursor:pointer}
button.secili{background:#1f9d55}
.kaydir{overflow-x:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}
th,td{padding:6px 8px;text-align:left;border-bottom:1px solid #243242}th{color:#8b9bab;font-weight:500}
i{display:inline-block;width:18px;margin-right:2px;border-radius:3px;text-align:center;font-style:normal;font-size:12px}
a{color:#6cb6ff;text-decoration:none}a:hover{text-decoration:underline}
.G{background:#1f9d55}.B{background:#8a7a1f}.M{background:#b3403a}
</style></head><body>
__GOVDE__
</body></html>"""


ANA = """<h1>Futbol Skor</h1><small>Güncelleme: __ZAMAN__ (TSİ) · Kaynak: football-data.co.uk</small>
<nav>__DUGMELER__</nav>
__BOLUMLER__
<script>
const d=document.querySelectorAll('nav button'),s=document.querySelectorAll('section');
function sec(i){d.forEach((x,n)=>x.classList.toggle('secili',n===i));s.forEach((x,n)=>x.hidden=n!==i)}
const k=__KODLAR__;
d.forEach((x,i)=>x.onclick=()=>{sec(i);history.replaceState(null,'','#'+k[i])});
sec(Math.max(0,k.indexOf(location.hash.slice(1))));
</script>"""


def yaz(yol, baslik, govde):
    yol.write_text(SABLON.replace("__BASLIK__", escape(baslik)).replace("__GOVDE__", govde),
                   encoding="utf-8")


def main():
    db = sqlite3.connect(KOK / "futbol.db")
    db.row_factory = sqlite3.Row
    simdi = datetime.now(TR)
    ana = (ANA.replace("__ZAMAN__", bicim(simdi))
           .replace("__KODLAR__", str(list(LIGLER)))
           .replace("__DUGMELER__", "".join(f"<button>{a}</button>" for a in LIGLER.values()))
           .replace("__BOLUMLER__", "".join(f"<section>{lig_bolumu(db, k, simdi)}</section>"
                                            for k in LIGLER)))
    klasor = KOK / "docs" / "takim"
    klasor.mkdir(parents=True, exist_ok=True)
    yaz(KOK / "docs" / "index.html", "Futbol Skor", ana)

    sayi = 0
    for kod in LIGLER:
        maclar = db.execute("SELECT * FROM maclar WHERE lig=? ORDER BY tarih, saat", (kod,)).fetchall()
        oynanan = [m for m in maclar if m["ms_ev"] is not None]
        if not oynanan:
            continue
        sezon = sezon_yili(oynanan[-1]["tarih"])
        for takim in sorted({m[k] for m in maclar for k in ("ev", "deplasman")}):
            kendi = [m for m in maclar if takim in (m["ev"], m["deplasman"])]
            yaz(klasor / dosya(takim), ad(takim), takim_sayfasi(takim, kod, kendi, sezon, simdi))
            sayi += 1
    print(f"docs/index.html ve {sayi} takım sayfası yazıldı")


if __name__ == "__main__":
    main()
