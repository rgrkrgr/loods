# Data voor het ijken van de loodstocht-tool

Elk half uur (in de praktijk minder vaak, GitHub slaat geplande runs over) haalt een GitHub Action ([archiveer.yml](../.github/workflows/archiveer.yml), script [archiveer.py](../scripts/archiveer.py)) de nieuwste data op. Alleen data van **woensdag t/m zaterdag** (lokale tijd) wordt bewaard. Alle tijden in de CSV-bestanden zijn in **UTC**; lokale tijd is UTC +1 in de winter en +2 in de zomer.

| Bestand | Inhoud | Bron |
|---|---|---|
| `tochten.csv` | Eigen waarnemingen per tocht (tijden lokaal) | handmatig |
| `verwachtingen/JJJJ-MM.csv` | Verwachting bij de Schulpengat verkenner voor de komende 48 uur, per run: wind, stoten, golven, stroming, waterstand, plus wind volgens GFS (het model van Windfinder Texel) ter vergelijking | Open-Meteo |
| `metingen/JJJJ-MM.csv` | Metingen per half uur | Rijkswaterstaat |
| `getij.json` | Astronomisch getij Den Helder: HW/LW van gisteren t/m +7 dagen | Rijkswaterstaat |

**Meetpunten van Rijkswaterstaat**

| Locatie | Wat |
|---|---|
| `texel.hors` | wind (snelheid in m/s, richting); meetpunt staat op de zuidpunt van Texel in open vlakte, dus redelijk representatief voor Marsdiep/Schulpengat |
| `denhoorntexel.waddenzee.gatvandestier` | golven Texelstroom (Hm0 in cm, richting Th0, periode Tm02) |
| `denhelder.waddenzee.mondingnieuwehaven` | golven en stroming in het Marsdiep bij de haven van Den Helder |
| `denhelder.marsdiep` | gemeten waterstand (cm NAP) |

Bij de verkenner zelf meet Rijkswaterstaat niet. Voor de verkenner geldt daarom alleen de verwachting.

Metingen met terugwerkende kracht ophalen (tijden in UTC):

    python scripts/archiveer.py 2026-11-25T15:00 2026-11-25T21:00
