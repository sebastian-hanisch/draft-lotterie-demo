# Draft-Lotterie ohne Tanking? Wie viel Anreiz zum Verlieren bleibt – Streamlit-Demo

<!-- nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-draft-lotterie-demo.streamlit.app/)** -->

Stück der Linie **„Wettbewerbsverzerrung erklärt“** (Konzepte-Reihe, Bereich Wertung und Wahl): Wie verzerrt die **Anordnung** eines Wettbewerbs das Verhalten und das Ergebnis bei gleicher wahrer Stärke? Dieses Stück fragt es für den **Anreiz zum Verlieren in einer Draft-Lotterie**: In einer Liga
mit Draft wählen die Schlechtesten zuerst, ausgelost nach Gewichten. Das Vehikel ist eine **synthetische Liga** mit 30 Mannschaften, Elo-Stärken und einer Saison (keine realen Vereine, keine Felddaten, keine echten Ligaquoten). Die Pickreihenfolge der Lotterie wird **exakt** gerechnet
(Plackett-Luce, Teilmengen-Rekursion); der Anreiz kommt aus simulierten Saisonen mit festen Zufalls-Seeds.

## Kernfrage

In Ligen mit einem Draft kann eine zusätzliche Niederlage den erwarteten Pick verbessern („Tanking“). Wie stark, und verschwindet der Anreiz, wenn die Lotterie die Schlechten nicht mehr begünstigt? Gemessen wird nur der **Gewinn** einer Niederlage (Änderung des erwarteten Pickwerts), nicht ihre **Kosten**
(Playoff-Chancen, Siegprämien, Ruf). **Innenwert** (die Mannschaft stand schon in der Lotterie) und **Randwert** (die Niederlage bringt sie erst in die Lotterie) werden getrennt ausgewiesen und nie in einer Zahl gemischt.

## Ergebnis in Kürze

Alle Zahlen gelten für 30 Mannschaften, 82 Spiele, Elo-Streuung 100, eine Lotterie der K = 14 Schlechtesten mit Gewichten ρ^(j − 1), Pickwert linear (Pick 1 = 1, Pick 14 = 1/14), Gleichstand per Los, soweit nicht anders genannt; Saisonzahlen aus **10.000 Saisonen** (fünf Zufalls-Seeds 101 bis 105 mit je 2.000).
Messwerte stehen mit drei Stellen, weil die vierte zwischen Zufalls-Seeds schwankt (andere fünf Zufalls-Seeds und fünf weitere mit je 4.000 Saisonen weichen in allen 22 Zeilen von ρ-Raster und Pickwert-Form höchstens um 0,0002 beim Innenwert und 0,0006 beim Randwert ab).

- **Befund:** Je stärker die Lotterie die Schlechtesten begünstigt, desto größer ist der Gewinn einer zusätzlichen Niederlage **innerhalb** der Lotterie; eine gleichverteilte Lotterie (ρ = 1) beseitigt diesen Gewinn innerhalb der Lotterie, **am Rand bleibt er**: je Eintritt ist er dort größer als der Innenwert (andere Zählbasis: Eintritte gegen alle Fälle in der Lotterie). Je Platz gerechnet gilt das nicht überall (siehe die Messung zu Platz 15 unten). In diesem Modell ist der Gewinn bei gleichverteilter Lotterie nicht null, er liegt am Rand.
- **Wahrscheinlichkeit, dass die Schlechteste den ersten Pick bekommt** (exakt), bei ρ = 1, 0,9, 0,8, 0,6, 0,3, 0,05: **7,1 %, 13,0 %, 20,9 %, 40,0 %, 70,0 %, 95,0 %.**
- **Innenwert** (mittlere Änderung des erwarteten Pickwerts durch eine zusätzliche Niederlage, nur Mannschaften in der Lotterie), bei denselben ρ: **0,000, 0,015, 0,026, 0,037, 0,042, 0,043** (Pickwert linear); **0,000, 0,007, 0,013, 0,019, 0,022, 0,024** (Pickwert 1/Pick). Bei ρ = 1 ist er null, weil alle Plätze denselben Erwartungswert haben (Beweis im 📐-Expander).
- **Randwert** (mittlerer Gewinn, wenn die Niederlage eine Mannschaft erst in die Lotterie bringt), bei denselben ρ: **0,5357** (exakt, (K + 1) / (2 K)), **0,388, 0,277, 0,172, 0,122, 0,106** (linear); **0,2323** (exakt, Mittel von 1/Pick), **0,162, 0,116, 0,083, 0,076, 0,074** (1/Pick). Er fällt mit kleinerem ρ, bleibt aber auf dem ganzen Raster (11 Werte von ρ, beide Pickwert-Formen) über dem Innenwert (je Eintritt gegen je Fall in der Lotterie gerechnet, siehe unten).
- **Anteil der Eintritte** an den Fällen der Zone (Mannschaft steht in der Lotterie, oder sie tritt durch die Niederlage ein): **6,2 %**, das sind rund 9.200 Eintritte neben 140.000 Fällen innen; **66 %** der Eintritte kommen von der ersten Mannschaft außerhalb der Lotterie (Platz 15), der Rest von den Plätzen 16 bis 20. Der Anteil hängt weder von ρ noch vom Pickwert ab (er kommt aus der Saison), wohl aber von K (siehe unten).
- **Für die erste Mannschaft außerhalb der Lotterie** (Platz 15) ist eine zusätzliche Niederlage im Mittel **0,170** wert bei ρ = 0,8 und **0,327** bei ρ = 1 (Mittel über alle Saisonen, auch wenn sich ihr Platz nicht ändert); an keinem Platz innerhalb der Lotterie ist sie bei ρ = 0,8 mehr als 0,037 wert (Pickwert linear). Das gilt nicht auf dem ganzen Raster; **Messung dieser README, nicht im Test** (dieselben fünf Zufalls-Seeds): bei Pickwert linear liegt Platz 15 auf allen 11 Werten von ρ vorn (bei ρ = 0,05: 0,067 gegen 0,063 am besten Platz innerhalb), bei 1/Pick ab ρ = 0,4 abwärts nicht mehr (bei ρ = 0,05: 0,045 gegen 0,086).
- **Das Raster von ρ** (11 Werte von 1 bis 0,05): Der Innenwert steigt in **10 von 10 Schritten**, der Randwert fällt in **10 von 10 Schritten** (beide Pickwert-Formen).
- **Gewichtsfamilie (Experiment 2):** Bei gleicher Wahrscheinlichkeit des ersten Picks (Raster ρ = 0,9, 0,8, 0,6, 0,3) bringt eine **Potenzfamilie** j^(−s) innen in **4 von 4** Zeilen weniger und am Rand in **4 von 4** mehr als die geometrische (bei ρ = 0,8 und s = 0,68: innen 0,015 gegen 0,026, Rand 0,411 gegen 0,277). Der Befund „innen steigt, wenn die Lotterie die Schlechten begünstigt“ gilt in beiden Familien (Potenzfamilie auf dem Raster s = 0 bis 3 in sieben Werten); die Verteilung zwischen innen und Rand hängt an der Familie.
- **Größe der Lotterie** (ρ = 0,8): von K = 4 bis K = 14 steigt der Innenwert von 0,013 auf 0,026, der Randwert fällt von 0,554 auf 0,277, der Anteil der Eintritte von 12,4 % auf 6,2 %.
- **Saison** (ρ = 0,8, K = 14, je Zeile eine neue Messung mit 10.000 Saisonen): bei 20, 41, 82, 164 Spielen ist der Innenwert **0,084, 0,048, 0,026, 0,014** und der Anteil der Eintritte **18,4 %, 11,2 %, 6,2 %, 3,3 %**; bei Elo-Streuung 25, 50, 100, 150, 200 ist der Innenwert **0,056, 0,042, 0,026, 0,019, 0,016**. Kürzere Saisons und ähnlichere Mannschaften erhöhen den Innenwert; der Randwert ändert sich dabei wenig (0,269 bis 0,318).
- **Probe:** 20.000 gewürfelte Lotterien (Zufalls-Seed 35, ρ = 0,8): die Schlechteste bekam den ersten Pick in 20,95 % gegen exakt 20,92 % (Standardfehler 0,29 Prozentpunkte); der größte Abstand über alle 14 Erwartungswerte und diese Wahrscheinlichkeit beträgt 1,5 Standardfehler; mit den Zufalls-Seeds 1 bis 5 liegen alle fünf Proben unter 2,3 Standardfehlern.
- **Folgerung des Modells:** Umfasst die gleichverteilte Lotterie alle 30 Mannschaften, gibt es keinen Rand, und der Anreiz ist null (die exakte Rekursion rechnet nur bis K = 14; der Fall folgt aus gleichen Erwartungswerten aller Plätze).

## Modell

- **Saison:** 30 Mannschaften mit Elo-Stärken r ~ Normal(0, σ²); jede gewinnt jedes ihrer G Spiele unabhängig mit der Elo-Erwartung gegen eine durchschnittliche Mannschaft, p = 1 / (1 + 10^(−r/400)); die Siege sind binomialverteilt. Rang 1 hat die wenigsten Siege, Gleichstände entscheidet ein
  zufälliger Schlüssel je Mannschaft und Saison (Los). **Alles Annahmen, keine Ligadaten.**
- **Lotterie:** die K schlechtesten Mannschaften; der Platz j der Lotterie (j = 1 schlechteste) hat das Gewicht ρ^(j − 1) (ρ = 1 gleichverteilt, ρ gegen 0 Reihenfolge nach Rang). Die Picks werden nacheinander vergeben, jeweils proportional zum Gewicht der noch übrigen Plätze (**Plackett-Luce**).
  Zweite Familie nur im Experiment 2: Gewichte j^(−s).
- **Pickwert** (Annahme): linear (K + 1 − j) / K oder 1/j für den Pick j; Pick 1 ist immer 1 wert, außerhalb der Lotterie ist der Wert 0.
- **Anreiz:** Eine Mannschaft verliert ein Spiel mehr, alles andere bleibt gleich; ihr Rang fällt von a auf b ≤ a, der Anreiz ist E_b − E_a mit dem Erwartungswert E_k des Platzes k. **Innen** = Mannschaften, die vorher in der Lotterie standen; **Rand** = Mannschaften, die vorher außerhalb standen und danach in der Lotterie.
- Alle Formeln stehen im 📐-Expander der App.

## Methodik

- **Exakte Positionsverteilung:** Rekursion über alle Teilmengen der Lotterie-Plätze (2^K Teilmengen mal K; bei K = 14 rund 5 Millisekunden vektorisiert). Das Restgewicht wird aus den Gewichten der Plätze außerhalb aufsummiert, nicht als Gesamtgewicht minus Teilmenge (siehe Korrekturen).
- **Saisonmessung:** Eine **Übergangszählung** T(a, b): wie oft eine Mannschaft auf Platz a durch eine zusätzliche Niederlage auf Platz b fällt, gezählt über alle Mannschaften und Saisonen (30 × 30 Zellen). Sie hängt nur von Spielen und Elo-Streuung ab, nicht von ρ, K, Pickwert-Form oder Gewichtsfamilie; darum sind alle Sweeps über diese vier billig,
  und nur Saisonlänge und Streuung brauchen neue Saisonen (Knopf mit Spinner, 8 Reihen).
- **Zufall:** SplitMix64 (`dra_rng.py`, wortgleiche Kopie der geprüften Vorlage der Website). Die Saisonen nutzen eine vektorisierte Fassung desselben Stroms (`uniform_block`, Test: bitgleich mit der Klasse); Siege per Umkehrung der Binomial-Verteilungsfunktion (aus Log-Fakultäten), Stärken per Box-Muller. Beispielsaison und Probe benutzen die Klasse selbst.
  Fünf feste Zufalls-Seeds 101 bis 105 (je 2.000 Saisonen) für alle Messwerte; der Zufalls-Seed der Seitenleiste wirkt nur auf die Beispielsaison und die Probe.
- **Beispielsaison:** eine Saison mit der Klasse SplitMix64; zu den untersten K + 3 Plätzen der Platz nach einer zusätzlichen Niederlage und die Änderung des Erwartungswerts.
- **Probe:** 20.000 gewürfelte Lotterien (Plätze nacheinander proportional zum Gewicht der übrigen), Mittel des Pickwerts je Platz gegen den exakten Erwartungswert, in Standardfehlern.
- **Experimente:** (1) ρ-Raster mit beiden Pickwert-Formen, (2) Gewichtsfamilien bei gleicher Wahrscheinlichkeit des ersten Picks (gleiche Zähleinheit: die Potenz s wird so gewählt, dass die Schlechteste gleich oft den ersten Pick bekommt), (3) Lotteriegröße, (4) Saisonlänge und Elo-Streuung.

## Befunde (gemessen, keine Behauptungen)

Zahlen aus den Messungen der Demo; Bänder: halbe Einheit der letzten genannten Stelle plus 0,0001 (Messwerte) bzw. exakt (geschlossene Formeln).

| Frage | Befund | Test |
|---|---|---|
| Wahrscheinlichkeit des ersten Picks für die Schlechteste | 7,1 %, 13,0 %, 20,9 %, 40,0 %, 70,0 %, 95,0 % bei ρ = 1, 0,9, 0,8, 0,6, 0,3, 0,05 | `test_claims.py::test_first_pick_chances` |
| Innenwert, Randwert, Pickwert linear | siehe „Ergebnis in Kürze“ (sechs ρ) | `test_claims.py::test_linear_incentive_table` |
| Innenwert, Randwert, Pickwert 1/Pick | siehe „Ergebnis in Kürze“ (sechs ρ) | `test_claims.py::test_inverse_incentive_table` |
| ρ = 1: Innenwert null, Randwert (K + 1) / (2 K) bzw. mittlerer Kehrwert | 0,000; 0,5357; 0,2323 | `test_claims.py::test_flat_lottery_closed_forms`, `test_oracle_draft_lotterie.py::test_flat_lottery_has_exactly_uniform_positions_and_zero_inside_incentive` |
| Zahl der Fälle | 140.000 innen, rund 9.200 Eintritte, Anteil 6,2 %, 66 % vom Platz 15 | `test_claims.py::test_case_counts_and_entry_shares` |
| Platz 15 gegen Plätze innerhalb | 0,170 bei ρ = 0,8, 0,327 bei ρ = 1; innen höchstens 0,037 | `test_claims.py::test_first_place_outside_the_lottery` |
| ρ-Raster | Innenwert steigt in 10 von 10, Randwert fällt in 10 von 10 Schritten, beide Pickwert-Formen | `test_claims.py::test_rho_grid_monotone_counts` |
| Gewichtsfamilien | Potenz: innen weniger 4 von 4, Rand mehr 4 von 4; ρ = 0,8 / s = 0,68: 0,015 / 0,411 gegen 0,026 / 0,277 | `test_claims.py::test_family_comparison` |
| Größe der Lotterie | K = 4: 0,013 / 0,554 / 12,4 %; K = 14: 0,026 / 0,277 / 6,2 % | `test_claims.py::test_lottery_size` |
| Saisonlänge und Elo-Streuung | Innenwerte und Anteile der Eintritte der acht Zeilen | `test_claims.py::test_season_and_sigma_rows` |
| Probe der Lotterie | 20,95 % gegen 20,92 %, 1,5 Standardfehler; Zufalls-Seeds 1 bis 5 unter 2,3 | `test_claims.py::test_probe_agrees_with_the_exact_values` |
| Stabilität der Messwerte | andere Zufalls-Seeds: höchstens 0,0002 innen, 0,0006 am Rand | `test_claims.py::test_stability_against_other_seeds` |
| Rechenfehler der Vormessung bei ρ = 0,05 | Zeilensummen der Positionsmatrix bis hinunter zu 0,06 statt 1 | `test_claims.py::test_the_old_recursion_lost_its_digits_at_rho_005` |
| Folgerung: gleichverteilte Lotterie über alle 30 Mannschaften | kein Rand, Anreiz null | `test_eigenschaften_draft_lotterie.py::test_lottery_over_all_teams_has_no_edge_and_no_inside_incentive` |

## Befunde und Korrekturen gegenüber dem Plan

- **Rechenfehler der Vormessung bei ρ = 0,05 gefunden.** Die Vormessung nannte für ρ = 0,05 einen Innenwert von 0,0462 und einen Randwert von 0,0445 (Pickwert linear) und 0,0266 / 0,0210 (1/Pick). Ihre Rekursion rechnete das Restgewicht als Gesamtgewicht minus Teilmenge; bei ρ = 0,05 ist w₁₄ ≈ 10⁻¹⁷, die Differenz verliert alle
  Stellen, und die Zeilensummen der Positionsmatrix lagen zwischen 0,058 und 1 statt bei 1 (Test, der die alte Rechnung nachbaut). Mit der richtigen Rekursion (Restgewicht aus den Gewichten außerhalb): **innen 0,043 und am Rand 0,106 (linear), 0,024 und 0,074 (1/Pick).** Der Randwert 0,0445 war außerdem kleiner als der Pickwert 1/14 ≈ 0,0714
  des letzten Platzes, was ein Randübertritt nicht unterschreiten kann. Bei ρ = 0,3 weicht die alte Rekursion erst in der neunten Stelle ab.
- **Der Befund bleibt, wird aber genauer:** Innen steigt mit der Begünstigung (Raster 10 von 10), der Rand fällt (10 von 10); **der Randwert (je Eintritt) bleibt über dem Innenwert (je Fall in der Lotterie) bis ρ = 0,05** (0,106 gegen 0,043 linear, 0,074 gegen 0,024 bei 1/Pick); je Platz gerechnet gilt das nicht überall (siehe oben). Der Plan hatte am unteren Ende ein Kreuzen angedeutet (0,0445 gegen 0,0462); das war der Rechenfehler.
- **Übrige Zahlen des Plans bestätigt, mit 3 Stellen:** Randwert 0,5357 / 0,388 / 0,277 / 0,172 / 0,122 gegen 0,5357 / 0,3876 / 0,2769 / 0,1719 / 0,1222; Anteil der Eintritte 6,2 % (6,18 %). Die Innenwerte der Demo liegen um 0,0003 bis 0,0008 über denen des Plans (0,0149, 0,0261, 0,0367, 0,0416 gegen 0,0146, 0,0256, 0,0360, 0,0408),
  durchweg rund 2 % höher: das ist mit der Streuung eines Einzellaufs mit 4.000 Saisonen und einem anderen Zufallsgenerator vereinbar, aber nicht nachgerechnet; ein systematischer Unterschied ist nicht ausgeschlossen (die Streuung zwischen den fünf Zufalls-Seeds der Demo beträgt bei ρ = 0,8 innen 0,0257 bis 0,0265). Die Plan-Zahlen sind nicht neu gerechnet worden.
- **Neu gegenüber dem Plan:** Familienvergleich bei gleicher Wahrscheinlichkeit des ersten Picks (die Potenzfamilie verschiebt den Anreiz nach außen), Lotteriegröße, Saisonlänge und Elo-Streuung, Mittel je Platz, Aufschlüsselung der Eintritte nach Platz (66 % von Platz 15).
- **Zähleinheit klargestellt:** Die „Fälle der Zone“ sind Beobachtungen (Mannschaft in einer Saison), nicht Saisonen; der Anteil der Eintritte 6,2 % bezieht sich auf Innenfälle plus Eintritte, und ein Eintritt kann über mehrere Plätze springen (aus den Plätzen 16 bis 20 rund 3.100 von rund 9.200 Fällen).

## Abgrenzung

- [`zufallsgremium-demo`](https://github.com/sebastian-hanisch/zufallsgremium-demo) (Abstimmen und Fair Teilen) **optimiert** ein Los über zulässige Gremien unter Quoten, mit dem Ziel gleicher Chancen für alle Freiwilligen (Leximin, Spaltengenerierung). Hier sind die Gewichte des Loses **vorgegeben** und der Wert eines Picks eine Annahme; gefragt ist, welchen Anreiz zum Verlieren die Gewichte erzeugen. Beide losen, aus verschiedenem Grund und mit verschiedener Mathematik.
- [`siegtabelle-demo`](https://sebastianhanisch-siegtabelle-demo.streamlit.app/) (Ranking) misst, wie viel Zufall in einer Tabelle steckt (Stärkster auf Platz 1, Rangkorrelation). Hier ist der Tabellenrang die Eingabe der Lotterie, und Gleichstände entscheiden per Los; die Frage nach dem Rauschen der Tabelle selbst wird nicht gestellt.
- **Wann lohnt Verlieren?** (Stück der Linie, mitgenommene Punkte und Tanking im Turnier) behandelt, was eine Niederlage **kostet**; hier geht es um den **Gewinn** einer Niederlage durch den Pick.

## Ehrliche Grenzen

- **Nur der Gewinn, nicht die Kosten.** Die Zahlen sagen, was eine zusätzliche Niederlage an erwartetem Pickwert bringt, nicht ob sie sich lohnt: Playoff-Chancen, Siegprämien und Ruf kosten etwas und fehlen. Die Höhe der Zahlen hängt an der Skala des Pickwerts (Pick 1 = 1) und an der Form (linear oder 1/Pick: Innenwert und Randwert unterscheiden sich um den Faktor 1,4 bis 2,4).
- **Pickwert, Gewichtsfamilie und Liga sind Annahmen.** Linear und 1/Pick, geometrisch und Potenz sind gewählt; echte Pickwerte und echte Lotterie-Quoten werden **nicht** verwendet, die Demo macht **keine Aussage über eine bestimmte Liga**. Die Lotterie der Demo hat die Form einer gewichteten Ziehung ohne Zurücklegen für die K Schlechtesten, nicht die Regeln einer realen Lotterie.
- **Siege unabhängig, gegen einen Durchschnittsgegner.** Jede Mannschaft gewinnt ihre Spiele einzeln mit der Elo-Erwartung gegen eine Mannschaft der Stärke 0; die Siege summieren sich nicht auf die Zahl der Spiele, wie es in einer echten Liga über die Paarungen der Fall wäre. Gleichstand per Los statt fester Tiebreak-Regeln.
- **Eine Niederlage, alles andere gleich.** Jede Mannschaft wird einzeln betrachtet; wie sich alle zugleich verhalten (Gleichgewicht), wann eine Niederlage überhaupt wählbar ist (Restprogramm, Gegner) und wie sich die anderen Mannschaften anpassen, fehlt.
- **Messwerte mit festen Zufalls-Seeds.** Fünf Messungen mit je 2.000 Saisonen; die Streuung zwischen ihnen steht in der App, eine Fehlergrenze nicht. Die Normalverteilung der Stärken nutzt `log` und `cos` des Systems (numpy), die Zufallszahlen selbst sind plattformfest; ein Unterschied in der letzten Binärstelle könnte ein einzelnes Spiel
  kippen, was die Messwerte voraussichtlich nur im Rundungsbereich ändert (auf anderen Plattformen nicht geprüft).
- **Exakte Rechnung bis K = 14** (2^14 Teilmengen); größere Lotterien werden nicht gerechnet.
- **Andere Lotterie- und Tauschregeln aus der Literatur** (Munro und Banchio, nur aus einem Zeitungsbericht bekannt, Volltext nicht gelesen) und das **Tauschen von Picks** („Trade the Pick“) sind **nicht nachgerechnet**; sie stehen nur als Hinweis hier.
- **Nicht im Browser mit echten Klicks geprüft**, nur mit Streamlits AppTest; kein Linux-Lauf (Docker) durchgeführt.

## Bewusst nicht umgesetzt

- **Kosten einer Niederlage** (Playoff-Wert, Siegprämie, Ruf) und eine Entscheidungsrechnung „lohnt es sich“: Thema des Stücks „Wann lohnt Verlieren?“.
- **Gleichgewicht aller Mannschaften** und ein Restprogramm der Saison.
- **Reale Lotterie-Quoten, reale Ligen, reale Pickwerte:** nicht verwendet, auch nicht als Vergleich.
- **Weitere Gewichtsfamilien** (mehrstufige Gewichte, gedeckelte Gewichte) und eine **Suche nach der tankfreien Lotterie**.
- **Lotterien mit mehr als 14 Mannschaften** (die exakte Rekursion wächst mit 2^K).
- **PDF-Export.**

## Literatur (nicht im Volltext gelesen, Angaben nicht geprüft)

- Plackett, R. L. (1975): The analysis of permutations. *Applied Statistics* 24 (2), 193–202 (Plackett-Luce-Modell; Original nicht eingesehen, aus dem Gedächtnis).
- Luce, R. D. (1959): *Individual Choice Behavior: A Theoretical Analysis*. Wiley (Wahlaxiom; Original nicht eingesehen, aus dem Gedächtnis).
- Munro, Banchio: Arbeit zu Draft-Regeln (nur aus einem Zeitungsbericht bekannt, Volltext nicht gelesen; Titel, Jahr und Inhalt nicht geprüft, keine Aussage über das Ergebnis, **nicht nachgerechnet**).
- Steele, G. L., Lea, D., Flood, C. H. (2014): Fast splittable pseudorandom number generators. *OOPSLA 2014*, 453–472 (SplitMix64; Original nicht eingesehen).

## Verifikation

- **Kern:** Gewichte, Positionsverteilung (Handrechnung mit Gewichten 2, 1, 1 und 2, 1), Pickwerte, Erwartungswerte, Kalibrierung der Familien; Rang, Rang nach einer Niederlage und Übergangszählung an einer Mini-Saison mit vier Mannschaften von Hand; Randfälle (ein und zwei Plätze, Reglerecken, leere Zählung, Gleichstände).
- **Orakel** (`tests/test_oracle_draft_lotterie.py`): (1) **Aufzählung aller Permutationen** in exakten Brüchen gegen die Teilmengen-Rekursion (12 Zufallsinstanzen mit 3 bis 5 Plätzen, dazu geometrische Gewichte), das Orakel vorher an Gewichten 2, 1, 1 und an der Regel P(i vor j) = w_i / (w_i + w_j) geprüft; bei K = 14 die
  **Wettlauf-Darstellung** mit exponentialverteilten Zeiten (numpy-Generator, 120.000 Läufe, 5 Standardfehler); (2) **Rangübergänge:** Aufzählung aller Siegvektoren und aller 24 Losreihenfolgen für vier Mannschaften mit `scipy.stats.binom`, gegen die Zählung aus 150.000 gewürfelten Saisonen; Siegverteilung gegen `scipy.stats.binom`;
  (3) **Probe** mit dem Generator der Demo; Randfälle ρ = 1 (gleichverteilt, Innenwert null, Randwert geschlossen) und ρ gegen 0. **Messung dieser README, nicht im Test:** ein Scratch-Lauf mit 300 Zufallsinstanzen (2 bis 6 Plätze; je ein Drittel Bruchgewichte, geometrische Gewichte, gleiche Gewichte) gegen die Aufzählung ergab einen größten Abstand von 4,4 · 10⁻¹⁶.
- **Eigenschaften** (`tests/test_eigenschaften_draft_lotterie.py`): doppelt stochastische Positionsmatrix, Umbenennen der Plätze, absteigende Gewichte ergeben nicht aufsteigende Erwartungswerte, Verschieben und Skalieren der Pickwerte wirken wie erwartet auf Innen- und Randwert, bei absteigenden Gewichten senkt ein Verlust den Erwartungswert nie, der Anteil der Eintritte hängt nicht von ρ ab, gleicher Zufalls-Seed gleiches Ergebnis, Folgerung für die Lotterie über alle Mannschaften.
- **Zahlen und Verdikte:** `tests/test_claims.py` (alle Zahlen dieser README), `tests/test_verdicts.py` (Schwellen und Zahlen der Verdikte), `tests/test_presets.py`, `tests/test_layout.py`, `tests/test_app.py` (jedes Preset, jeder Regler an beiden Grenzen, Probe- und Saison-Knopf), Footer und Laufzeit-Importe.

## Tests

257 Tests, rund 150 Sekunden seriell und rund 80 Sekunden mit `-n 8` (gemessen auf einem Rechner, auf dem gleichzeitig andere Sitzungen liefen).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App: Beispielsaison, Ergebnis, Kernfrage, vier Experimente, Probe |
| `dra_algorithm.py` | Kern: Gewichtsfamilien, exakte Positionsverteilung (Plackett-Luce), Pickwerte, Erwartungswerte, Kalibrierung |
| `dra_scenario.py` | Saison: Zufallsstrom, Siege, Rang, Rang nach einer Niederlage, Übergangszählung, Beispielsaison |
| `dra_rng.py` | SplitMix64, wörtliche Kopie der Vorlage der Website |
| `dra_evaluation.py` | Einstellungen, Lotterie, Anreiz aus der Zählung, Sweeps, Beispiel, Probe, Verdikte |
| `dra_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `dra_presets.py`, `dra_constants.py` | Permalink, Presets, Reglergrenzen und Annahmen |
| `dra_layout.py` | fester Kopf |
| `tests/` | Einheiten-, Orakel-, Eigenschafts-, Claims-, Verdikt-, Layout- und App-Tests |

## Lokal ausführen

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt` und `python -m pytest tests -q` (CI: Python 3.12).

Gebaut mit Streamlit, Plotly, NumPy und pandas; Gegenproben mit SciPy.

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Wettbewerbsverzerrung: Reihenfolge und Anreize](https://sebastianhanisch.net/konzepte-wettbewerbsverzerrung.html).
