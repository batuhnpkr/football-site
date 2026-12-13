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


SAYFALAR = set()   # maç sayfası üretilecek dosya adları


def mac_dosyasi(m):
    return f"{m['lig']}-{m['tarih']}-{dosya(m['ev'])[:-5]}-{dosya(m['deplasman'])}".lower()


def mac_bag(m, yazi, yol="mac/"):
    """Maçın sayfası varsa yazıyı bağlantıya çevirir."""
    f = mac_dosyasi(m)
    return f'<a href="{yol}{f}">{yazi}</a>' if f in SAYFALAR else yazi


def yuzde(adet, n):
    return f"%{round(100 * adet / n)}" if n else "-"


def isaret(a, b):
    return "1" if a > b else "X" if a == b else "2"


def lig_istatistikleri(db, kod, sezon, yil):
    n = len(sezon)
    say = lambda kosul: yuzde(sum(bool(kosul(m)) for m in sezon), n)
    genel = [(n, f"{sum(m['ms_ev'] + m['ms_dep'] for m in sezon) / n:.2f}",
              say(lambda m: m["ms_ev"] > m["ms_dep"]), say(lambda m: m["ms_ev"] == m["ms_dep"]),
              say(lambda m: m["ms_ev"] < m["ms_dep"]), say(lambda m: m["ms_ev"] + m["ms_dep"] > 1),
              say(lambda m: m["ms_ev"] + m["ms_dep"] > 2), say(lambda m: m["ms_ev"] + m["ms_dep"] > 3),
              say(lambda m: m["ms_ev"] > 0 and m["ms_dep"] > 0))]
    html = ("<h2>Lig istatistikleri</h2>"
            + tablo(["Maç", "Gol ort.", "Ev", "Berabere", "Dep.", "1,5 üst", "2,5 üst", "3,5 üst", "KG var"], genel))

    iyli = [m for m in sezon if m["iy_ev"] is not None]
    sayac = {f"{a}/{b}": 0 for a in "1X2" for b in "1X2"}
    for m in iyli:
        sayac[f"{isaret(m['iy_ev'], m['iy_dep'])}/{isaret(m['ms_ev'], m['ms_dep'])}"] += 1
    html += ("<h2>Lig İY/MS oranları</h2><small>1: ev sahibi, X: beraberlik, 2: deplasman</small>"
             + tablo(list(sayac), [[yuzde(v, len(iyli)) for v in sayac.values()]]))

    k = db.execute("""SELECT AVG(ev_faul + dep_faul), AVG(ev_sari + dep_sari),
                             AVG(ev_kirmizi + dep_kirmizi)
                      FROM mac_istatistik WHERE lig=? AND tarih>=?""", (kod, f"{yil}-07-01")).fetchone()
    if any(v is not None for v in k):
        html += ("<h2>Maç başı faul ve kart</h2>"
                 + tablo(["Faul", "Sarı kart", "Kırmızı kart"],
                         [["-" if v is None else f"{v:.2f}" for v in k]]))
    return html


def mac_listesi(maclar, takim=None):
    """Oynanmış maçlar tablosu; takim verilirse sonuç rozeti de eklenir."""
    satirlar = []
    for m in maclar:
        s = [mac_bag(m, bicim(zaman(m["tarih"], m["saat"]), False), ""), bag(m["ev"], "../takim/"),
             mac_bag(m, f"<b>{skor(m['ms_ev'], m['ms_dep'])}</b>", ""), bag(m["deplasman"], "../takim/"),
             skor(m["iy_ev"], m["iy_dep"])]
        if takim:
            s.append(rozet(sonuc(m, takim)))
        satirlar.append(s)
    return tablo(["Tarih", "Ev", "MS", "Deplasman", "İY"] + ([""] if takim else []), satirlar)


def sonuc(m, takim):
    at, ye = (m["ms_ev"], m["ms_dep"]) if m["ev"] == takim else (m["ms_dep"], m["ms_ev"])
    return "G" if at > ye else "B" if at == ye else "M"


def v_bag(m, yol="mac/"):
    return mac_bag(m, '<span class="v">v</span>', yol)


def takim_ozeti(db, takim, kod, liste):
    """liste: takımın oynanmış maçları. (etiket -> değer) sözlüğü döndürür."""
    n = len(liste)
    g, b, y = (sum(sonuc(x, takim) == h for x in liste) for h in "GBM")
    at = [x["ms_ev"] if x["ev"] == takim else x["ms_dep"] for x in liste]
    ye = [x["ms_dep"] if x["ev"] == takim else x["ms_ev"] for x in liste]
    ort = lambda toplam, adet: f"{toplam / adet:.2f}" if adet else "-"
    kartlar = []
    for x in liste:
        d = db.execute("SELECT * FROM mac_istatistik WHERE lig=? AND tarih=? AND ev=? AND deplasman=?",
                       (kod, x["tarih"], x["ev"], x["deplasman"])).fetchone()
        taraf = "ev" if x["ev"] == takim else "dep"
        if d and d[f"{taraf}_sari"] is not None:
            kartlar.append(d[f"{taraf}_sari"])
    return {
        "Maç": n, "Galibiyet": g, "Beraberlik": b, "Mağlubiyet": y,
        "Puan ort.": ort(3 * g + b, n), "Attığı gol ort.": ort(sum(at), n),
        "Yediği gol ort.": ort(sum(ye), n),
        "2,5 üst": yuzde(sum(x["ms_ev"] + x["ms_dep"] > 2 for x in liste), n),
        "KG var": yuzde(sum(x["ms_ev"] > 0 and x["ms_dep"] > 0 for x in liste), n),
        "Gol yemediği": yuzde(sum(v == 0 for v in ye), n),
        "Sarı kart ort.": ort(sum(kartlar), len(kartlar)),
    }


def karsi_tablo(sol, sag):
    satirlar = "".join(f"<tr><td>{sol[k]}</td><th>{k}</th><td>{sag[k]}</td></tr>" for k in sol)
    return f'<table class="karsi">{satirlar}</table>'


def kisa_liste(takim, liste):
    satirlar = []
    for x in liste:
        evde = x["ev"] == takim
        rakip = x["deplasman"] if evde else x["ev"]
        satirlar.append((mac_bag(x, bicim(zaman(x["tarih"], x["saat"]), False), ""),
                         f'{bag(rakip, "../takim/")} <small>({"İ" if evde else "D"})</small>',
                         mac_bag(x, f"<b>{skor(x['ms_ev'], x['ms_dep'])}</b>", ""),
                         rozet(sonuc(x, takim))))
    return tablo(["Tarih", "Rakip", "Skor", ""], satirlar)


def karsilastirma_sayfasi(db, m, once):
    """Oynanmamış maç: iki takım sağlı sollu."""
    ev, dep, kod = m["ev"], m["deplasman"], m["lig"]
    yil = sezon_yili(m["tarih"])
    t = zaman(m["tarih"], m["saat"])
    takimin = {tk: [x for x in reversed(once) if tk in (x["ev"], x["deplasman"])] for tk in (ev, dep)}
    bu_sezon = {tk: [x for x in takimin[tk] if sezon_yili(x["tarih"]) == yil] for tk in (ev, dep)}

    html = (f'<p><a href="../index.html#{kod}">← {LIGLER[kod]}</a></p>'
            f'<div class="iki baslik"><h1>{bag(ev, "../takim/")}</h1><span class="v">v</span>'
            f'<h1>{bag(dep, "../takim/")}</h1></div>'
            f'<p class="orta"><small>{bicim(t, bool(m["saat"]))} (TSİ)</small></p>')

    bolumler = (
        (f"{sezon_adi(yil)} genel", bu_sezon[ev], bu_sezon[dep]),
        (f"{sezon_adi(yil)}: ev sahibi iç sahada, konuk deplasmanda",
         [x for x in bu_sezon[ev] if x["ev"] == ev], [x for x in bu_sezon[dep] if x["deplasman"] == dep]),
        ("Veritabanındaki tüm sezonlar", takimin[ev], takimin[dep]),
    )
    for baslik, sol, sag in bolumler:
        html += (f'<h2 class="orta">{baslik}</h2>'
                 + karsi_tablo(takim_ozeti(db, ev, kod, sol), takim_ozeti(db, dep, kod, sag)))

    html += '<h2 class="orta">Son 10 maç</h2><div class="iki sutun">'
    for takim in (ev, dep):
        html += f"<div><h3>{escape(ad(takim))}</h3>{kisa_liste(takim, takimin[takim][:10])}</div>"
    html += "</div>"

    aralarinda = [x for x in reversed(once) if {x["ev"], x["deplasman"]} == {ev, dep}]
    html += '<h2 class="orta">Aralarındaki maçlar</h2>'
    if aralarinda:
        g, b, y = (sum(sonuc(x, ev) == h for x in aralarinda) for h in "GBM")
        html += (f'<p class="orta">{escape(ad(ev))} {g} · Beraberlik {b} · {escape(ad(dep))} {y}</p>'
                 + mac_listesi(aralarinda))
    else:
        html += '<p class="orta">Veritabanında önceki karşılaşma yok.</p>'
    return html


def mac_sayfasi(db, m, maclar):
    """maclar: aynı ligin tüm maçları. Karşılaştırmalar bu maçtan öncekilerle yapılır."""
    ev, dep, kod = m["ev"], m["deplasman"], m["lig"]
    an = (m["tarih"], m["saat"] or "")
    once = [x for x in maclar if x["ms_ev"] is not None and (x["tarih"], x["saat"] or "") < an]
    if m["ms_ev"] is None:
        return karsilastirma_sayfasi(db, m, once)
    yil = sezon_yili(m["tarih"])
    t = zaman(m["tarih"], m["saat"])
    orta = skor(m["ms_ev"], m["ms_dep"]) if m["ms_ev"] is not None else "-"

    html = (f'<p><a href="../index.html#{kod}">← {LIGLER[kod]}</a></p>'
            f'<h1>{bag(ev, "../takim/")} {orta} {bag(dep, "../takim/")}</h1>'
            f'<small>{bicim(t, bool(m["saat"]))} (TSİ)'
            + (f' · İlk yarı {skor(m["iy_ev"], m["iy_dep"])}' if m["iy_ev"] is not None else "")
            + "</small>")

    d = db.execute("SELECT * FROM mac_istatistik WHERE lig=? AND tarih=? AND ev=? AND deplasman=?",
                   (kod, m["tarih"], ev, dep)).fetchone()
    if d:
        satirlar = [(etiket, "-" if d[f"ev_{k}"] is None else d[f"ev_{k}"],
                     "-" if d[f"dep_{k}"] is None else d[f"dep_{k}"])
                    for etiket, k in (("Faul", "faul"), ("Sarı kart", "sari"), ("Kırmızı kart", "kirmizi"))]
        html += "<h2>Maç istatistikleri</h2>" + tablo(["", escape(ad(ev)), escape(ad(dep))], satirlar)

    # Sezon karşılaştırması: ev sahibinin iç saha, konuğun deplasman satırı ayrıca verilir
    satirlar = []
    for takim, evde, etiket in ((ev, None, "genel"), (ev, True, "iç saha"),
                                (dep, None, "genel"), (dep, False, "deplasman")):
        liste = [x for x in once if sezon_yili(x["tarih"]) == yil and takim in (x["ev"], x["deplasman"])
                 and (evde is None or (x["ev"] == takim) == evde)]
        n = len(liste)
        g, b, y = (sum(sonuc(x, takim) == h for x in liste) for h in "GBM")
        at = sum(x["ms_ev"] if x["ev"] == takim else x["ms_dep"] for x in liste)
        ye = sum(x["ms_dep"] if x["ev"] == takim else x["ms_ev"] for x in liste)
        satirlar.append((f"{escape(ad(takim))} ({etiket})", n, g, b, y, at, ye,
                         yuzde(sum(x["ms_ev"] + x["ms_dep"] > 2 for x in liste), n),
                         yuzde(sum(x["ms_ev"] > 0 and x["ms_dep"] > 0 for x in liste), n)))
    html += (f"<h2>{sezon_adi(yil)} karşılaştırma (maç öncesi)</h2>"
             + tablo(["", "O", "G", "B", "M", "AG", "YG", "2,5 üst", "KG var"], satirlar))

    aralarinda = [x for x in reversed(once) if {x["ev"], x["deplasman"]} == {ev, dep}]
    html += "<h2>Aralarındaki maçlar</h2>"
    if aralarinda:
        g, b, y = (sum(sonuc(x, ev) == h for x in aralarinda) for h in "GBM")
        html += (f"<p>{len(aralarinda)} maç: {escape(ad(ev))} {g} galibiyet, {b} beraberlik, "
                 f"{escape(ad(dep))} {y} galibiyet</p>" + mac_listesi(aralarinda))
    else:
        html += "<p>Veritabanında önceki karşılaşma yok.</p>"

    for takim in (ev, dep):
        son = [x for x in reversed(once) if takim in (x["ev"], x["deplasman"])][:10]
        html += f"<h2>{escape(ad(takim))}: önceki 10 maç</h2>" + mac_listesi(son, takim)
    return html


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

    sonuclar = [(mac_bag(m, bicim(zaman(m["tarih"], m["saat"]), False)), bag(m["ev"]),
                 mac_bag(m, f"<b>{skor(m['ms_ev'], m['ms_dep'])}</b>"), bag(m["deplasman"]),
                 skor(m["iy_ev"], m["iy_dep"]))
                for m in reversed(sezon[-20:])]

    bekleyen, gelecek = bekleyen_ve_gelecek(hepsi, simdi)
    satir = lambda liste: [(bicim(t, bool(m["saat"])), bag(m["ev"]), v_bag(m), bag(m["deplasman"]))
                           for t, m in liste]
    basliklar = ["Tarih (TSİ)", "Ev", "", "Deplasman"]
    bekleyen_html = ("<h2>Sonuç bekleniyor</h2>" + tablo(basliklar, satir(bekleyen))) if bekleyen else ""

    return (f"<h2>Puan durumu {sezon_adi(yil)}</h2>"
            + tablo(["#", "Takım", "O", "G", "B", "M", "AG", "YG", "AV", "P", "Son 5"], puan)
            + lig_istatistikleri(db, kod, sezon, yil)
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
    basliklar = ["Tarih (TSİ)", "Ev", "", "Deplasman"]
    satir = lambda liste: [(bicim(t, bool(m["saat"])), bag(m["ev"], ""), v_bag(m, "../mac/"), bag(m["deplasman"], ""))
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
        liste = [(mac_bag(m, bicim(zaman(m["tarih"], m["saat"]), False), "../mac/"), bag(m["ev"], ""),
                  mac_bag(m, f"<b>{skor(m['ms_ev'], m['ms_dep'])}</b>", "../mac/"), bag(m["deplasman"], ""),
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
h1{margin:0 0 4px}h1 a{color:inherit}h2{font-size:17px;margin:28px 0 8px}small{color:#8b9bab}
nav{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
button{background:#1b2733;color:inherit;border:0;border-radius:6px;padding:8px 12px;cursor:pointer}
button.secili{background:#1f9d55}
.kaydir{overflow-x:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}
th,td{padding:6px 8px;text-align:left;border-bottom:1px solid #243242}th{color:#8b9bab;font-weight:500}
i{display:inline-block;width:18px;margin-right:2px;border-radius:3px;text-align:center;font-style:normal;font-size:12px}
a{color:#6cb6ff;text-decoration:none}a:hover{text-decoration:underline}
.v{display:inline-block;min-width:28px;line-height:24px;border-radius:12px;background:#1f9d55;color:#fff;text-align:center;font-weight:700}
.orta{text-align:center}h3{font-size:15px;margin:8px 0}
.iki{display:grid;gap:12px}.baslik{grid-template-columns:1fr auto 1fr;align-items:center;text-align:center}
.sutun{grid-template-columns:repeat(2,minmax(0,1fr))}.sutun th,.sutun td{padding:5px 4px;font-size:13px}
.karsi td{width:35%;text-align:center;font-weight:600}.karsi th{text-align:center}
@media(max-width:700px){.sutun{grid-template-columns:1fr}.baslik h1{font-size:20px}}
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
    # Güncel sezonun maçları ve skoru olmayan maçlar için sayfa üretilir
    secilen = []
    for kod in LIGLER:
        maclar = db.execute("SELECT * FROM maclar WHERE lig=? ORDER BY tarih, saat", (kod,)).fetchall()
        oynanan = [m for m in maclar if m["ms_ev"] is not None]
        if oynanan:
            yil = sezon_yili(oynanan[-1]["tarih"])
            secilen += [(m, maclar) for m in maclar if m["ms_ev"] is None or sezon_yili(m["tarih"]) == yil]
    SAYFALAR.update(mac_dosyasi(m) for m, _ in secilen)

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
    (KOK / "docs" / "mac").mkdir(exist_ok=True)
    for m, maclar in secilen:
        baslik = f"{ad(m['ev'])} - {ad(m['deplasman'])}"
        yaz(KOK / "docs" / "mac" / mac_dosyasi(m), baslik, mac_sayfasi(db, m, maclar))
    print(f"docs/index.html, {sayi} takım ve {len(secilen)} maç sayfası yazıldı")


if __name__ == "__main__":
    main()
