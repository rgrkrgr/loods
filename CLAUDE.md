# Loodstocht-tool De Vrijheid – samenvatting voor nieuwe sessies

Communiceer in het Nederlands. De gebruiker vaart met de tenderboot **De Vrijheid** loodstochten vanuit Oudeschild (Texel) en is geen programmeur: leg uitkomsten uit in gewone taal.

## Context
- Schepen: **Tavastland** of **Tundraland**. Ontmoetingspunt: nabij de boei **Schulpengat verkenner** (vaak iets verder of meer zee op).
- **Wegbrengen** (meestal wo/do, vaak avond/vroege ochtend): Oudeschild → haven Den Helder (loods aan boord) → Verkenner → Oudeschild. Opgegeven tijd = tijd in Den Helder.
- **Ophalen** (meestal za, soms 's nachts): Oudeschild → Verkenner (loods van boord) → Den Helder → Oudeschild. Opgegeven tijd = tijd bij de Verkenner.
- Wekker gaat 30 min vóór vertrek Oudeschild. Gebruiker zet zelf de wekker (koppeling met MacroDroid geprobeerd en weer verwijderd: te veel gedoe).
- Golfrichting t.o.v. koers bepaalt vooral de vaartijd; stroming is maar een paar knopen verschil.
- Meetpunt Texel Hors staat op de zuidpunt van Texel in open vlakte: redelijk representatief voor Marsdiep/Schulpengat.

## Repository en hosting
- GitHub: https://github.com/rgrkrgr/loods (openbaar), app op **https://rgrkrgr.github.io/loods/** (GitHub Pages, branch main).
- Commits als `user.name="Rogier"` met het e-mailadres van de gebruiker; push via git (gh CLI is niet geïnstalleerd). Eerst `git pull --rebase`, want de archief-bot commit regelmatig.
- `.claude/` staat in `.gitignore` (lokale skill, hoort niet in de openbare repo).

## App: `index.html` (één bestand, vanilla JS)
- Keuze wegbrengen/ophalen, datum (springt naar eerstvolgende do/za), tijd, omstandigheden (auto/mooi/normaal/slecht/zwaar).
- Schema wegbrengen: Vertrek Oudeschild · Den Helder · Schulpengat verkenner · Aankomst Oudeschild. Ophalen: Vertrek Oudeschild · Schulpengat verkenner · Den Helder · Aankomst Oudeschild.
- Afronding: vertrek naar beneden op 5 min, opgegeven tijd exact, overige tijden op dichtstbijzijnde 5 min.
- Standaard vaartijden bij normaal weer: Oudeschild↔Den Helder **25**, Den Helder↔Verkenner **40**, Verkenner↔Oudeschild **45**, extra Verkenner→schip **12** (telt mee ná de Verkenner, bij beide soorten tochten). Weerfactoren mooi 0,85 / normaal 1,0 / slecht 1,2 / zwaar 1,3.
- Auto-indeling (max over tochtvenster ±1 u, bij de verkenner): zwaar bij golf ≥1,75 m of ≥7 Bft; slecht ≥1,1 m of ≥6 Bft; normaal ≥0,6 m of ≥4 Bft; anders mooi.
- Golfcorrectie per deel: `1 + 0,10 × golfhoogte × cos(koers − golfrichting) × blootstelling`, blootstelling Den Helder↔Verkenner 1,0 / Verkenner↔Oudeschild 0,7 / Oudeschild↔Den Helder 0,3; minimum 0,8.
- Weerdata live van Open-Meteo (wind incl. KNMI-model, golven/stroming marine-API) bij de verkenner (52.885, 4.615). Getij (HW/LW) uit `data/getij.json` (RWS astronomisch getij Den Helder); het zeemodel-getij van Open-Meteo bleek uren af te wijken en wordt niet meer gebruikt.
- Instellingen (vaartijden, factoren, schip-keuze) in localStorage per apparaat; knop "Standaardwaarden terugzetten".
- Bronnenlijst onderaan, o.a. RWS-links, Windfinder Marsdiep (Superforecast) en Windfinder Texel (GFS, tot 10 dagen), KNMI kustverwachting.
- Wens gebruiker: voorkant niet onnodig aanpassen; wind, golven en stroming bij de verkenner zijn het belangrijkst.

## Archief (ijkdata) – zie `data/README.md`
- `scripts/archiveer.py` via GitHub Action `.github/workflows/archiveer.yml` (cron 17,47 elk uur; GitHub slaat veel runs over, metingen worden daarom 48 uur terug opgehaald). Handmatig achteraf: `python scripts/archiveer.py <van> <tot>` (UTC).
- Alleen **woensdag t/m zaterdag** (lokale tijd) bewaard, metingen per **half uur**. ~0,8 MB/maand.
- `data/verwachtingen/JJJJ-MM.csv`: Open-Meteo bij de verkenner per run (wind, stoot, golf, richting, periode, stroom, waterstand) + GFS-wind (model van Windfinder Texel) ter vergelijking.
- `data/metingen/JJJJ-MM.csv`: RWS wind Texel Hors, golven Gat van de Stier (Texelstroom), golven+stroom monding Nieuwe Haven Den Helder, waterstand Den Helder. Bij de verkenner zelf meet RWS niet.
- `data/getij.json`: astronomisch getij Den Helder, −1 t/m +7 dagen.
- `data/tochten.csv` + `logboek.md`: eigen waarnemingen per tocht met vergelijking.

## Gevaren tochten tot nu toe
| Datum | Soort | Oordeel | Bevindingen |
|---|---|---|---|
| 2026-11-25 wo-avond | wegbrengen | slecht-zwaar | Vertrek 17:40, DH 18:15, Verkenner 19:00, schip 10–15 min verder, terug ±20:15. Oostenwind 5–6 Bft, 0,9 m golf; Texelstroom 0,7–0,8 m. Leidde tot huidige vaartijden. |
| 2026-11-28 za-nacht | ophalen | normaal | Vertrek 02:30; 45 min tot Verkenner was genoeg. ZZO 4–5 Bft, weinig zee. Tool klopte. |
| 2026-12-02 wo-avond | wegbrengen (Tavastland) | normaal-slecht | Vertrek 20:45, DH 21:15, Verkenner 22:00, terug ±22:50. Schip dicht bij verkenner. Deining 0,9–1,1 m WZW (net onder grens "slecht"), heen golven tegen ±15 kn, terug mee ±22 kn. Tool op enkele minuten na goed; niets aangepast. |

## Open punten
- Na elke tocht vragen om: vertrek Oudeschild, Den Helder, Verkenner, bij schip, aankomst Oudeschild en oordeel (mooi/normaal/slecht/zwaar). Vergelijken met archief, vastleggen in `logboek.md` en `data/tochten.csv`, pas daarna instellingen bijstellen.
- Te toetsen met meer tochten: 12 min extra naar schip (varieert 0–15), de 10%/m golfcorrectie, grenzen slecht/zwaar, normale tochtduur (komt nu ±2:00 uit; gebruiker noemde eerder 1:45), KNMI vs GFS bij de verkenner.
