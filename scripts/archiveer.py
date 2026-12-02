"""Archiveert verwachtingen (Open-Meteo) en metingen (Rijkswaterstaat) voor het ijken van de loodstocht-tool.

Bewaart alleen woensdag t/m zaterdag (lokale tijd), metingen per half uur.
Draait periodiek via GitHub Actions (.github/workflows/archiveer.yml). Alleen standaardbibliotheek.

Uitvoer (alle tijden in UTC):
  data/metingen/JJJJ-MM.csv      tijd_utc,locatie,grootheid,hoedanigheid,eenheid,waarde
  data/getij.json               astronomisch getij Den Helder (HW/LW, -1 t/m +7 dagen)
  data/verwachtingen/JJJJ-MM.csv run_utc,tijd_utc,wind_kn,wind_richting,windstoot_kn,golf_m,golf_richting,golf_periode_s,stroom_kmh,stroom_richting,waterstand_m,gfs_wind_kn,gfs_wind_richting,gfs_windstoot_kn
"""
import csv
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
RWS = "https://ddapi20-waterwebservices.rijkswaterstaat.nl/ONLINEWAARNEMINGENSERVICES/OphalenWaarnemingen"
TERUG_UREN = 48  # ruime overlap: GitHub slaat geplande runs regelmatig over
VAARDAGEN = {2, 3, 4, 5}  # wo, do, vr, za (lokale tijd); andere dagen worden niet bewaard
MINUTEN = {0, 30}         # metingen: alleen hele en halve uren bewaren

# RWS-meetpunten rond de route
METINGEN = {
    "texel.hors": ["WINDSHD", "WINDRTG"],                                       # wind Texel Hors
    "denhoorntexel.waddenzee.gatvandestier": ["Hm0", "Th0", "Tm02"],            # golven Texelstroom
    "denhelder.waddenzee.mondingnieuwehaven": ["Hm0", "Th0", "STROOMSHD", "STROOMRTG"],  # golven/stroom Marsdiep
    "denhelder.marsdiep": ["WATHTE"],                                           # waterstand Den Helder
}

VERKENNER = (52.885, 4.615)   # Schulpengat verkenner (ongeveer)
MARSDIEP = (52.975, 4.760)    # voor waterstand/getij


def http_json(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "loodstocht-archief"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def iso_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def lokaal(dt):
    """UTC -> Nederlandse tijd (CET/CEST: zomertijd van laatste zondag maart tot laatste zondag oktober, 01:00 UTC)."""
    def laatste_zondag(jaar, maand):
        d = datetime(jaar, maand, 31, 1, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    zomer = laatste_zondag(dt.year, 3) <= dt < laatste_zondag(dt.year, 10)
    return dt.astimezone(timezone(timedelta(hours=2 if zomer else 1)))


def op_vaardag(tijd_utc):
    return lokaal(datetime.fromisoformat(tijd_utc.replace("Z", "+00:00"))).weekday() in VAARDAGEN


def bewaar_meting(r):
    return op_vaardag(r["tijd_utc"]) and int(r["tijd_utc"][14:16]) in MINUTEN


def bewaar_verwachting(r):
    return op_vaardag(r["tijd_utc"])


def merge_csv(path, header, rows, key_cols, bewaar=lambda r: True):
    """Voegt rijen toe aan een CSV en ontdubbelt op key_cols (nieuwe waarde wint)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    existing = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                existing[tuple(r[k] for k in key_cols)] = r
    for r in rows:
        existing[tuple(str(r[k]) for k in key_cols)] = r
    out = sorted((r for r in existing.values() if bewaar(r)), key=lambda r: tuple(str(r[k]) for k in key_cols))
    if not out:
        if os.path.exists(path):
            os.remove(path)
        return 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(out)
    return sum(1 for r in rows if bewaar(r))


def per_maand(rows, tijdkolom):
    groepen = {}
    for r in rows:
        groepen.setdefault(r[tijdkolom][:7], []).append(r)
    return groepen


def haal_metingen(nu, begin=None):
    begin = begin or nu - timedelta(hours=TERUG_UREN)
    fmt = lambda d: d.astimezone(timezone(timedelta(hours=1))).strftime("%Y-%m-%dT%H:%M:%S.000+01:00")
    rows = []
    for loc, grootheden in METINGEN.items():
        for g in grootheden:
            body = {
                "Locatie": {"Code": loc},
                "AquoPlusWaarnemingMetadata": {"AquoMetadata": {"Grootheid": {"Code": g}}},
                "Periode": {"Begindatumtijd": fmt(begin), "Einddatumtijd": fmt(nu)},
            }
            try:
                d = http_json(RWS, body)
            except Exception as e:  # één meetpunt mag falen zonder de rest te blokkeren
                print(f"RWS {loc} {g}: {e}")
                continue
            for serie in d.get("WaarnemingenLijst", []):
                meta = serie["AquoMetadata"]
                if meta.get("ProcesType") != "meting":
                    continue
                for m in serie.get("MetingenLijst", []):
                    v = m.get("Meetwaarde", {}).get("Waarde_Numeriek")
                    if v is None or abs(v) > 1e8:  # 999999999 = ontbrekend
                        continue
                    rows.append({
                        "tijd_utc": iso_utc(datetime.fromisoformat(m["Tijdstip"])),
                        "locatie": loc,
                        "grootheid": g,
                        "hoedanigheid": meta.get("Hoedanigheid", {}).get("Code", ""),
                        "eenheid": meta.get("Eenheid", {}).get("Code", ""),
                        "waarde": v,
                    })
    header = ["tijd_utc", "locatie", "grootheid", "hoedanigheid", "eenheid", "waarde"]
    n = 0
    for maand, r in per_maand(rows, "tijd_utc").items():
        n += merge_csv(os.path.join(ROOT, "metingen", f"{maand}.csv"), header, r, ["tijd_utc", "locatie", "grootheid", "hoedanigheid"], bewaar_meting)
    print(f"metingen: {n} waarden")


def haal_verwachting(nu):
    q = "&timezone=GMT&forecast_days=3"
    lat, lon = VERKENNER
    wind = http_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                     f"&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m&wind_speed_unit=kn{q}")["hourly"]
    gfs = http_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                    f"&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m&wind_speed_unit=kn&models=gfs_seamless{q}")["hourly"]
    zee = http_json(f"https://marine-api.open-meteo.com/v1/marine?latitude={lat}&longitude={lon}"
                    f"&hourly=wave_height,wave_direction,wave_period,ocean_current_velocity,ocean_current_direction{q}")["hourly"]
    lat, lon = MARSDIEP
    getij = http_json(f"https://marine-api.open-meteo.com/v1/marine?latitude={lat}&longitude={lon}"
                      f"&hourly=sea_level_height_msl{q}")["hourly"]
    idx = lambda h: {t: i for i, t in enumerate(h["time"])}
    zi, gi, fi = idx(zee), idx(getij), idx(gfs)
    get = lambda h, ix, key, t: h[key][ix[t]] if t in ix else None
    run = iso_utc(nu.replace(minute=0, second=0, microsecond=0))
    rows = []
    for i, t in enumerate(wind["time"]):
        tijd = t + ":00Z"
        if tijd < run or tijd > iso_utc(nu + timedelta(hours=48)):
            continue
        rows.append({
            "run_utc": run, "tijd_utc": tijd,
            "wind_kn": wind["wind_speed_10m"][i], "wind_richting": wind["wind_direction_10m"][i],
            "windstoot_kn": wind["wind_gusts_10m"][i],
            "golf_m": get(zee, zi, "wave_height", t), "golf_richting": get(zee, zi, "wave_direction", t),
            "golf_periode_s": get(zee, zi, "wave_period", t),
            "stroom_kmh": get(zee, zi, "ocean_current_velocity", t), "stroom_richting": get(zee, zi, "ocean_current_direction", t),
            "waterstand_m": get(getij, gi, "sea_level_height_msl", t),
            # GFS (model van Windfinder Texel) ter vergelijking
            "gfs_wind_kn": get(gfs, fi, "wind_speed_10m", t), "gfs_wind_richting": get(gfs, fi, "wind_direction_10m", t),
            "gfs_windstoot_kn": get(gfs, fi, "wind_gusts_10m", t),
        })
    header = list(rows[0].keys()) if rows else []
    n = 0
    for maand, r in per_maand(rows, "run_utc").items():
        n += merge_csv(os.path.join(ROOT, "verwachtingen", f"{maand}.csv"), header, r, ["run_utc", "tijd_utc"], bewaar_verwachting)
    print(f"verwachting: {n} uren")


def haal_getij(nu):
    """Astronomisch getij Den Helder (RWS) -> data/getij.json met HW/LW van gisteren t/m +7 dagen."""
    tz = timezone(timedelta(hours=1))
    fmt = lambda d: d.astimezone(tz).strftime("%Y-%m-%dT%H:%M:%S.000+01:00")
    body = {
        "Locatie": {"Code": "denhelder.marsdiep"},
        "AquoPlusWaarnemingMetadata": {"AquoMetadata": {"Grootheid": {"Code": "WATHTE"}, "ProcesType": "astronomisch"}},
        "Periode": {"Begindatumtijd": fmt(nu - timedelta(days=1)), "Einddatumtijd": fmt(nu + timedelta(days=7))},
    }
    d = http_json(RWS, body)
    reeks = []
    for serie in d.get("WaarnemingenLijst", []):
        if serie["AquoMetadata"].get("ProcesType") != "astronomisch":
            continue
        for m in serie["MetingenLijst"]:
            v = m["Meetwaarde"].get("Waarde_Numeriek")
            if v is not None and abs(v) < 1e8:
                reeks.append((datetime.fromisoformat(m["Tijdstip"]), v))
    reeks.sort()
    venster = 18  # 18 x 10 min = 3 uur aan weerszijden
    extremen = []
    for i in range(venster, len(reeks) - venster):
        t, v = reeks[i]
        buren = [x[1] for x in reeks[i - venster:i + venster + 1]]
        soort = "HW" if v == max(buren) else "LW" if v == min(buren) else None
        if soort and not (extremen and extremen[-1]["type"] == soort and t - extremen[-1]["_t"] < timedelta(hours=3)):
            extremen.append({"type": soort, "tijd_utc": iso_utc(t), "cm_nap": v, "_t": t})
    for e in extremen:
        del e["_t"]
    os.makedirs(ROOT, exist_ok=True)
    pad = os.path.join(ROOT, "getij.json")
    if os.path.exists(pad):  # alleen herschrijven als er iets verandert (scheelt commits)
        with open(pad, encoding="utf-8") as f:
            if json.load(f).get("extremen") == extremen:
                print("getij: ongewijzigd")
                return
    with open(pad, "w", encoding="utf-8") as f:
        json.dump({"bron": "RWS astronomisch getij Den Helder", "bijgewerkt_utc": iso_utc(nu), "extremen": extremen}, f, indent=1)
    print(f"getij: {len(extremen)} HW/LW")


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3:  # metingen met terugwerkende kracht: archiveer.py 2026-11-25T15:00 2026-11-25T22:00 (UTC)
        van, tot = (datetime.fromisoformat(a).replace(tzinfo=timezone.utc) for a in sys.argv[1:])
        haal_metingen(tot, van)
        raise SystemExit(0)
    nu = datetime.now(timezone.utc)
    fouten = 0
    for stap in (haal_metingen, haal_verwachting, haal_getij):
        try:
            stap(nu)
        except Exception as e:
            print(f"{stap.__name__} mislukt: {e}")
            fouten += 1
    raise SystemExit(1 if fouten == 3 else 0)
