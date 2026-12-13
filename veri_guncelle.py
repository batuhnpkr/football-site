"""football-data.co.uk verilerini indirip futbol.db (SQLite) dosyasını günceller."""
import csv, io, sqlite3, sys, urllib.request
from datetime import datetime
from pathlib import Path

LIGLER = ["T1", "E0", "SP1", "I1", "D1", "F1"]
SEZONLAR = ["2324", "2425", "2526", "2627"]   # yeni sezonda sona ekleyin
TABAN = "https://www.football-data.co.uk/"
DB = Path(__file__).with_name("futbol.db")


def indir(yol):
    istek = urllib.request.Request(TABAN + yol, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=30) as y:
        ham = y.read()
    try:
        metin = ham.decode("utf-8-sig")
    except UnicodeDecodeError:
        metin = ham.decode("latin-1")
    return list(csv.DictReader(io.StringIO(metin)))


def tarih(s):
    bicim = "%d/%m/%Y" if len(s) == 10 else "%d/%m/%y"
    return datetime.strptime(s, bicim).strftime("%Y-%m-%d")


def sayi(s):
    return int(s) if s and s.strip() else None


def kaydet(db, satirlar):
    n = 0
    for r in satirlar:
        if r.get("Div") not in LIGLER or not r.get("Date") or not r.get("HomeTeam"):
            continue
        db.execute(
            """INSERT INTO maclar VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(lig, tarih, ev, deplasman) DO UPDATE SET
                 saat=excluded.saat,
                 iy_ev=COALESCE(excluded.iy_ev, iy_ev),
                 iy_dep=COALESCE(excluded.iy_dep, iy_dep),
                 ms_ev=COALESCE(excluded.ms_ev, ms_ev),
                 ms_dep=COALESCE(excluded.ms_dep, ms_dep)""",
            (r["Div"], tarih(r["Date"]), r.get("Time"), r["HomeTeam"], r["AwayTeam"],
             sayi(r.get("HTHG")), sayi(r.get("HTAG")),
             sayi(r.get("FTHG")), sayi(r.get("FTAG"))),
        )
        if sayi(r.get("FTHG")) is not None:
            db.execute(
                "INSERT OR REPLACE INTO mac_istatistik VALUES (?,?,?,?,?,?,?,?,?,?)",
                (r["Div"], tarih(r["Date"]), r["HomeTeam"], r["AwayTeam"],
                 *(sayi(r.get(k)) for k in ("HF", "AF", "HY", "AY", "HR", "AR"))),
            )
        n += 1
    return n


def main():
    db = sqlite3.connect(DB)
    db.execute("""CREATE TABLE IF NOT EXISTS maclar (
        lig TEXT, tarih TEXT, saat TEXT, ev TEXT, deplasman TEXT,
        iy_ev INT, iy_dep INT, ms_ev INT, ms_dep INT,
        PRIMARY KEY (lig, tarih, ev, deplasman))""")
    db.execute("DROP VIEW IF EXISTS hakem_istatistik")   # önceki sürümden kalanlar
    db.execute("DROP TABLE IF EXISTS mac_detay")
    db.execute("""CREATE TABLE IF NOT EXISTS mac_istatistik (
        lig TEXT, tarih TEXT, ev TEXT, deplasman TEXT,
        ev_faul INT, dep_faul INT, ev_sari INT, dep_sari INT,
        ev_kirmizi INT, dep_kirmizi INT,
        PRIMARY KEY (lig, tarih, ev, deplasman))""")
    hata = False

    for sezon in SEZONLAR:
        for lig in LIGLER:
            yol = f"mmz4281/{sezon}/{lig}.csv"
            try:
                with db:
                    print(yol, kaydet(db, indir(yol)), "maç")
            except Exception as e:
                hata = True
                print(yol, "HATA:", e)

    # Gelecek maçlar: ertelenenler kalmasın diye oynanmamışlar yenilenir
    try:
        gelecek = indir("fixtures.csv")
        if not any(r.get("Div") for r in gelecek):
            raise ValueError("fikstür dosyası boş veya beklenen biçimde değil")
        with db:
            db.execute("DELETE FROM maclar WHERE ms_ev IS NULL")
            print("fikstür", kaydet(db, gelecek), "maç")
    except Exception as e:
        hata = True
        print("fikstür HATA:", e)

    db.close()
    sys.exit(1 if hata else 0)


if __name__ == "__main__":
    main()
