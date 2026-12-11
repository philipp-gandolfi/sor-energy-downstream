## Kurzfassung

Eine Anfrage über 20’000 Liter ULSD kann mehrere kaufmännisch attraktive Bezugsoptionen haben. Für die Disposition zählt zuerst, welche davon das konkrete Terminal und die zugesagte Leistung im vorgegebenen Fenster bedienen kann. Erst dann wird gerechnet. Unter vergleichbaren Optionen bilden die Kundenwerte ein Toleranzband. Im Band entscheidet der All-in-Einkauf einschliesslich der zurechenbaren Opportunitätskosten.

Das Ergebnis ist ein Versorgungsplan mit Gegenstelle, Menge, physischem Weg, Hebe- und Lieferzeit sowie Nominationsfrist. Für eine verbindliche Offerte braucht der Plan zusätzlich einen bestätigten Kundenpreis und eine Reservierung physischer Kapazität. Fällt die Versorgung nach Annahme aus, übernimmt Operations. Eine Ersatzroute darf die bestehende Kundenzusage nur nach dokumentierter Freigabe und Kundenannahme ändern.

<div class="callout"><strong>Evidenz.</strong> Die Rechenwerte, Gegenstellen und Zeitfenster sind erfunden. Das Begleitpaket prüft das Verhalten mit SAMPLE DATA und einer simulierten Kernsystemantwort. Es gibt keinen Nachweis aus einem angebundenen ERP, CTRM oder Terminal und keine Feldmessung.</div>

<div class="cover-index">

| Teil | Seite |
|---|---:|
| Auftrag und Zulässigkeit | 2 |
| Wahl der Bezugsoption | 3 |
| Kundenpreis und Offertenfreigabe | 4 |
| Nomination und Ersatzversorgung | 5 |
| Zuständigkeit und Nachweis | 6 |
| Prüffälle und Pilotentscheidung | 7 |
| Systemgrenzen und Quellen | 8 |

</div>

<!-- page -->
## 1 · Auftrag und Zulässigkeit

Der Intake vergibt eine eindeutige Anfrage-ID. Pricing prüft, ob der Auftrag entscheidbar ist. Das Supply Book liefert datierte Kandidaten. Ein Kandidat verweist auf eine **physische Ressource** wie einen Batch oder einen reservierbaren Slot. Zwei Bezugszeilen können auf dieselbe Ressource verweisen.

| Daten am Auftrag | Prüfung vor der Wahl |
|---|---|
| Anfrage-ID, Kunde, gültige Kundenvereinbarung | Zuordnung und Geltung prüfen. Vereinbarung bestimmt erlaubte Modi, Service und gegebenenfalls Festpreis. |
| Produkt, erforderliche Spezifikation, Menge und Einheit | Mit Spezifikation, Losgrösse und belegbarer Menge abgleichen. |
| Start, Zielterminal, Bereitstellung und späteste Lieferung | Weg und Ende-zu-Ende-Fenster prüfen. Zeitangaben tragen UTC-Offset. |
| Lieferverantwortung und Leistungsumfang | Vor Produktivbetrieb aus der Kundenvereinbarung ableiten. Die Modell-Lane verwendet einen vorgegebenen Leistungsumfang ab Raffinerietor bis Terminal. |

**Prüfreihenfolge.** Der erste verletzte Kandidatentest wird mit Grund protokolliert. Ein ausgeschlossener Kandidat erhält keinen Kundenwert.

| Schritt | Harte Regel |
|---|---|
| Auftrag und Datenstand | Pflichtfelder, Kundenvereinbarung und gültiger Schnappschuss müssen vorliegen. |
| 1 · Produkt, Weg, Leistung | Spezifikation, durchgängige Legs, Ziel, Service und erlaubte Modi müssen passen. |
| 2 · Bezugsvereinbarung und Compliance | Bezugsvereinbarung und Angebot müssen gültig sein. Bei fehlender oder nicht freier Prüfung wird der Kandidat ausgeschlossen. Kreditfreigaben liegen im Betrieb beim führenden System. |
| 3 · Menge, Frist und Leistungstermin | Kandidat braucht eine Ressourcenkennung und ausreichend Menge. Entscheidzeit liegt **vor** Nominationsfrist, diese spätestens bei Hebung. Hebung und Lieferung liegen im Kundenfenster. |
| 4 · Kostenbasis | Komponenten vollständig, je Los und in derselben Währung. Fehlende Kosten werden beim Desk nacherfasst. |

<div class="callout"><strong>Unvollständiges File.</strong> Fehlt das Zielterminal, erhält der Pricing-Desk den Feldnamen. Nach Eingang der Angabe prüft er erneut und speichert eine neue Version. Fehlt die Freigabe einer Gegenstelle, fällt diese Option aus. Ist keine Option übrig, klärt der Pricing-Desk die protokollierten Ausschlüsse.</div>

Eine vorläufige Spezifikation oder Verfügbarkeit erlaubt im Modell höchstens eine bedingte Offerte. Eine Abweichung von der geforderten Spezifikation schliesst die Option aus. Vorläufige und geschätzte Optionen bleiben gegenüber vergleichbaren festen Optionen nachrangig.

<!-- page -->
## 2 · Wahl der Bezugsoption

Die Bewertung läuft innerhalb der besten verfügbaren Offertklasse. Feste Optionen haben Vorrang. Fehlen sie, bewertet der Router die vorläufigen Optionen für eine bedingte Offerte. Sind nur Schätzungen verfügbar, bleibt die Offerte indikativ. Ein fehlender oder nicht freigegebener Kostensatz, der die Wahl beeinflussen kann, geht an den Pricing-Desk.

1. Je Kandidat berechnet der Router den Kundenwert **S** aus Verkaufspreis, Liefertreue, Spezifikationsstatus und Verfügbarkeit. Im Beispiel lauten die Gewichte 0,50 / 0,20 / 0,20 / 0,10. Der Preis-Teilwert ist der niedrigste Verkaufspreis der bewerteten Gruppe geteilt durch den Verkaufspreis des Kandidaten.
2. Im Band bleiben Kandidaten mit **S ≥ Smax − δ**. Im Beispiel beträgt δ 0,03. Gleichstände bei der Bestimmung von Smax werden über tiefere Gesamtkosten und danach über die Options-ID aufgelöst.
3. Minimiere im Band **A + m**. A ist der All-in-Einkauf. m enthält offene Volumenverpflichtungen, Lager-, Hedge- und Qualitätskosten, soweit sie nicht bereits in A stehen. Bei gleichen Gesamtkosten entscheidet der höhere Kundenwert, danach die Options-ID.

### Modellrechnung · 20’000 Liter ULSD

Ein Los von GATE-R1 nach TERM-N1, bereit am 14. Dezember um 08:00 UTC, Lieferung spätestens 18:00 UTC. Bewertet wird am 11. Dezember um 08:00 UTC. CU sind fiktive Währungseinheiten.

| Option | Einkauf A | Verkauf vor Angleich | S | m | Ergebnis |
|---|---:|---:|---:|---:|---|
| A · Vertrag, Lkw | 1’560 | 1’747,20 | 0,965 | 0 | Gewählt |
| B · Spot, Lkw | 1’500 | 1’680,00 | 0,970 | 400 | Beste Kundenoption |
| C · Barge | 1’620 | — | — | — | Vorläufig, getrennte Offertklasse |
| D · Futures + Lkw | 1’480 | — | — | — | Frist 07:00 UTC bereits abgelaufen |

Vertrag A hat 40 zugesagte Lose, 36 bestätigte Hebungen und eine Prognose von drei weiteren Losen. Ein fehlendes Los kostet 400 CU. Im Modell kostet A insgesamt 1’560 CU, B insgesamt 1’900 CU. Ohne die drohende Unterdeckung gewinnt B. Für A erhält der Kunde den Preis von B, **1’680 CU**, weil er die Preisuntergrenze von 1’650 CU und den Einkauf deckt. Das Modell ergibt bei gleichem Verkaufspreis 120 CU beziehungsweise −220 CU nach Opportunitätskosten.

<div class="fine">Quelle · Begleitpaket, <code>reference/sample.py</code> und <code>examples/sample_trace.json</code>. Kundenwerte sind für die Tabelle gerundet. Für die Bandentscheidung gelten die ungerundeten Werte. Alle Zahlen sind SAMPLE DATA.</div>

<!-- page -->
## 3 · Kundenpreis und Offertenfreigabe

Das führende kaufmännische System liefert den endgültigen Kundenbetrag. Der Router übergibt die bezugs- und preisrelevanten Komponenten sowie Vertrags-, Versions-, Währungs- und Rundungskennungen. Der bestätigte Preis bezieht sich auf dieselbe Anfrage, dieselbe Leistung und dieselbe Menge.

Eine gültige Kundenvereinbarung hat Vorrang. Ohne Festpreis gilt All-in plus Aufschlag, mindestens die Preisuntergrenze. Der Preisangleich auf die beste Kundenoption gilt nur, wenn deren tieferer Preis sowohl Preisuntergrenze als auch Einkauf der gewählten Option deckt. Ist der Preisangleich unzulässig, weist die Offerte auf die bessere Alternative hin. Eine Unterschreitung der Freigabegrenze geht an die Pricing-Leitung.

<div class="flow">
<div><strong>01 · Rechnen</strong><span>Preis nach Vereinbarung und Angleich ermitteln.</span></div>
<div><strong>02 · Abgleichen</strong><span>Kundenbetrag des Kernsystems samt Referenz prüfen.</span></div>
<div><strong>03 · Reservieren</strong><span>Menge auf physischer Ressource reservieren.</span></div>
<div><strong>04 · Versenden</strong><span>Offertversion, Frist und Kundenzusage festschreiben.</span></div>
</div>

| Offertstatus | Auslöser | Aktion |
|---|---|---|
| Gesperrt | Pflichtangabe, zulässige Option, Preisfreigabe oder verfügbare Kapazität fehlt | Kein automatischer Versand. Die zuständige Rolle bearbeitet den Sperrgrund. |
| Indikativ | Kosten geschätzt, Preisantwort fehlt oder absolute Abweichung > 0,01 CU | Pricing-Desk klärt Preisgrundlage oder Schnittstelle. Keine Buchung. |
| Mit Vorbehalt | Spezifikation oder Verfügbarkeit ist vorläufig | Operations beschafft die fehlende Bestätigung. Danach neu prüfen. |
| Verbindlich | Feste Leistung, Abgleich innerhalb Toleranz, aktive Reservierung und Freigaben | Versionierte Offerte mit Betrag aus dem führenden System und Ablaufzeit versenden. |

**Kontrollfall.** Für A beträgt der erwartete Kundenbetrag 1’680 CU. Meldet das Kernsystem 1’680 CU, beträgt die Differenz 0,00 CU. Meldet es den Einkauf von 1’560 CU, beträgt sie −120 CU. Nur der erste Fall erfüllt das Preisgate. Die beiden Beträge, die Differenz mit Vorzeichen und die Preisreferenz stehen im Nachweis.

<div class="callout"><strong>Reservierung ist keine Hebung.</strong> Vor Versand blockiert die Reservierung physische Menge bis zur Offertfrist. Eine fristgerechte Annahme hält die Menge für den Auftrag. Erst die bestätigte Hebung zählt zur Vertragserfüllung.</div>

<!-- page -->
## 4 · Nomination und Ersatzversorgung

Operations erhält einen eindeutigen Plan zur angenommenen Offertversion. Er enthält Bezugsvereinbarung und Gegenstelle, Ressourcenkennung, Produkt und Spezifikation, Menge und Einheit, Legs mit Start, Ziel, Partei, Mode und Service sowie Hebezeit, Lieferzeit und Nominationsfrist. Der Nachweis zeigt die zugesagte späteste Lieferung, den Kundenpreis und jede nachfolgende Änderung.

| Übergang | Voraussetzung für die nächste Aktion |
|---|---|
| Offerte → angenommen | Richtiger Kunde und aktuelle Version innerhalb der Frist. Die aktive Reservierung bleibt dem Auftrag zugeordnet. |
| Angenommen → nominiert | Operations prüft Version, Nominationsfrist und aktive Reservierung. Im Betrieb sendet der Adapter mit einem stabilen Schlüssel; Wiederholungen werden mit der Gegenstelle abgeglichen. |
| Nominiert → gehoben | Bestätigung mit Referenz, Zeitpunkt, Vertrag und Menge erfassen. Erst jetzt wird die Vertragsmenge im führenden System fortgeschrieben. |
| Angenommen oder nominiert → gesperrt | Absage oder Kapazitätsverlust. Operations stoppt die Ausführung, erfasst Grund und betroffene Ressource und klärt eine bereits gesendete Nomination. |
| Gesperrt → Ersatzversion | Frischen Schnappschuss prüfen, ausgefallene Ressource ausschliessen und Ersatzmenge reservieren. Kundenzusage erneut prüfen. |

### Der Fall um 06:10

Der Kunde hat A zu 1’680 CU angenommen. Lieferant A sagt ab. Im frischen Schnappschuss steht B als zweite Rate auf **demselben Batch**. Der Auftrag bleibt gesperrt und B wird nicht nominiert. Die Bezugszeile ist neu, die ausgefallene Ressource dieselbe. Die Sperre erfasst auch neue Anfragen mit älterem Datenstand.

Hat B bestätigte, getrennte Kapazität und hält es Ziel, Menge, Spezifikation, Service, Lieferfrist und Preis, reserviert Operations die Menge und gibt eine neue Version zur Nomination frei. Kann B erst nach der zugesagten Frist liefern, bleibt der Auftrag gesperrt. Die Operations-Leitung gibt die Leistungsänderung frei. Ändert sich der Preis, zeichnet auch die Pricing-Leitung. Erst nach dokumentierter Zustimmung des Kunden darf die neue Version nominiert werden.

<div class="callout"><strong>Testbarer Ausgang.</strong> Das Referenzmodell lehnt den Ersatz auf dem ausgefallenen Batch ab. Mit separater Kapazität und unveränderter Zusage schreibt es Version 2. Eine Nomination gegen Version 1 wird abgewiesen.</div>

<div class="fine">Nach einer versandten Nomination muss die Absage oder Stornierung mit Referenz belegt sein, bevor Operations den Ersatz freigibt.</div>

<!-- page -->
## 5 · Zuständigkeit und Nachweis

Die Geschäftsleitung genehmigt die Policy und ihre Grenzen. Eine Freigabe im Einzelfall dokumentiert den Fall, die berechtigte Person, den Grund und die Auswirkung. Harte Produkt-, Compliance- und Kapazitätssperren sind nicht durch einen kaufmännischen Override aufhebbar.

| Auslöser | Zuständig | Nächste Aktion |
|---|---|---|
| Pflichtfeld fehlt, Preisantwort fehlt oder widerspricht der Offerte | Pricing-Desk | Angabe nachfordern oder Preisantwort klären und erneut bewerten. |
| Unklare Bezugsvereinbarung, Kostenbasis oder Volumenregel | Beschaffung | Gültige Quelle oder Regel belegen. Der Pricing-Desk führt den Fall weiter. |
| Compliance-Prüfung offen | Compliance | Fall anhand der konkreten Parteien und Bewegung prüfen. Option bleibt gesperrt. |
| Kapazität fehlt, Lieferant sagt ab, Frist ist abgelaufen | Operations | Nomination stoppen und aktuelle, getrennte Ersatzkapazität nachweisen. |
| Kundenzusage soll geändert werden | Operations-Leitung, bei Preisänderung auch Pricing-Leitung | Änderung genehmigen, Kundenannahme belegen, Ersatzversion freigeben. |
| Preis unter delegierter Untergrenze | Pricing-Leitung | Einzelfall prüfen. Ohne dokumentierte Freigabe gilt die Sperre. |

### Was das Journal belegen muss

- **Vor der Wahl.** Anfrage-ID und Eingabestand, Entscheidzeit, Policy-Version, Herkunft und Schnappschüsse, Währung und Rundung. Sätze haben kaufmännische Gültigkeit und einen Zeitpunkt, ab dem das System sie kannte.
- **Bei der Wahl.** Kandidaten mit Ausschlussgrund oder Teilwerten, Gesamtkosten, Band, Auswahl, Offertklasse, beide Kundenbeträge mit Differenz und Preisreferenz.
- **In der Ausführung.** Offert- und Jobversion, Ressourcenkennung, Annahme, Nomination, Hebung und gegebenenfalls Sperrgrund, Akteur, alte und neue Zusage sowie Freigabe und Kundenreferenz.

Jeder Vorgang ergänzt das Journal. Das Referenzmodell sperrt Änderungen und Löschungen der Ereignistabelle über SQLite-Trigger. Es verknüpft Ereignisse per Hash. Im Betrieb gehören autorisierte Schreibpfade, Aufbewahrung und externe Sicherung zur Abnahme. Interne Einkaufspreise und Vertragsdetails gehören in den geschützten Nachweis und nicht in die Kundensicht.

<div class="fine">Die Referenz prüft Freigabefelder und protokolliert sie. Identitäten, Berechtigungen und externe Annahmereferenzen müssen im Betrieb durch angebundene Systeme verifiziert werden.</div>

<!-- page -->
## 6 · Prüffälle und Pilotentscheidung

Die Python-/SQLite-Referenz prüft Regeln und Übergänge mit erfundenen Daten und Kernsystemantworten.

| Eingabe oder Ereignis | Erwarteter Ausgang |
|---|---|
| Zielterminal oder Bereitstellungszeit fehlt | Gesperrt. Pricing-Desk erhält die fehlenden Felder. |
| Fremdes Terminal, Frist abgelaufen oder Screening ohne Antwort | Betroffene Option ausgeschlossen. |
| Kernsystem liefert 1’680 statt 1’560 CU | 1’680 CU passt. 1’560 CU erzeugt −120 CU Differenz und eine indikative Offerte. |
| Zwei konkurrierende Anfragen für dasselbe letzte Los | Eine Reservierung gewinnt. Die andere Anfrage geht gesperrt an Operations. |
| Lieferabsage nach Annahme, B nutzt denselben Batch | Job gesperrt. Erst unabhängige bestätigte Kapazität erlaubt die Ersatzversion. |
| Ersatz ändert Preis oder Lieferzusage | Blockiert, bis die erforderlichen Freigaben und der Kundenbeleg vorliegen. |
| Nomination gegen alte Version oder erneute Übermittlung | Alte Version wird verworfen. Wiederholung derselben Nomination wird einmal protokolliert. |

### Freigabe für einen Pilotbetrieb

Beginne mit einer Produktfamilie und einer Lane. Beschaffung und Datenverantwortliche zeichnen ab, welche Quellen, Preise, Kapazitätskennungen und Nutzungsrechte vollständig und aktuell sind. Architektur belegt die Schnittstellen für Kundenpreis, Reservierung und Nomination. Operations prüft den Rückfall auf manuelle Disposition.

Im Schattenbetrieb bearbeiten Desk und Modell dieselben geeigneten Anfragen bei gesperrtem Versand. Controlling vergleicht Entscheidzeit, Eskalationen, Zusagetreue, Offerte–Rechnung und Deckungsbeitrag. Fälle ohne Offerte zählen mit. Stichprobe, Vergleich und Schwellen stehen vor dem Start fest.

| Entscheidpunkt | Verantwortung und Termin |
|---|---|
| Schattenbetrieb freigeben | Geschäftsleitung nach gezeichneter Dateninventur und Schnittstellenprobe. Kalendertag vor Start durch den Product Owner einzutragen. |
| Pilot starten, anpassen oder stoppen | Geschäftsleitung mit Operations und Controlling nach dem Schattenbericht. Grundlage sind Vollkosten von Daten, Integration, Betrieb, Desk und Kontrollen sowie gemessene Ergebnisse. |

<div class="fine">Es liegen keine Betriebsdaten, Budgetfreigaben oder terminierten Pilotentscheide vor. Die Fragestellung für einen Pilot ist die sichere Überführung freigegebener Offerten in eine tatsächlich nominierbare Versorgung.</div>

<!-- page -->
## 7 · Systemgrenzen und Quellen

| Führender Gegenstand | Beitrag zur Entscheidung |
|---|---|
| Raffinerieplanung und Blend | Liefert erzeugbare Mengen, Produktgrenzen und Spezifikationen. |
| Inventory-Routing | Liefert physisch mögliche Bewegungen und Kapazität über mehrere Anlagen und Perioden. |
| CTRM oder ERP | Führt Vertrag, Kredit, Kundenpreis, Nomination und Fortschreibung der Hebung. |
| Router und Disposition | Entscheiden und dokumentieren den Einzelfall mit Bezug zu diesen Objekten. Operations prüft und besitzt die physische Ausnahme. |

Der Vergleich mit Smart Order Routing trägt für die Auswahl nach veröffentlichter oder intern genehmigter Regel und für die Rekonstruktion der Entscheidung. Im Downstream-Fall sind Versorgungsangebote privat, können denselben physischen Bestand beanspruchen und hängen von Produktqualität und Nominationsfenstern ab. Die Offerte, ihre Kundenannahme und die Hebung sind eigene Vorgänge. Die rechtliche Bindung und Haftung müssen für den Einsatzbereich geprüft werden.

Das Modell bildet eine standardisierte Lane, diskrete Lose und eine Währung ab. Unsichere Prognosen, gestaffelte Take-or-Pay-Regeln, konkurrierende Standortplanung über mehrere Lanes, Lagersegregation und produktive Integrationen bleiben Gegenstand weiterer Arbeit. Die Zahlen belegen weder Einsparungen noch Serviceverbesserung im Betrieb.

### Quellen und Reproduzierbarkeit

- Gandolfi, P. (2026). *Smart Order Routing für Downstream-Energie*. Gandolfi Insight, Frühere Versandfassungen, deutsche Leitfassung und englische Parallelfassung. Die Veröffentlichungsversion 1.0 überarbeitet Verfahren, Nachweise und Layout.
- Gandolfi, P. (2026). *Smart order routing for forwarders*. Gandolfi Insight Working Paper 2026/23, Version 1.0. [Zenodo](https://doi.org/10.5281/zenodo.25084283) · [Fracht-Offerten-Kit, Commit 01a6c74](https://github.com/philipp-gandolfi/smart-order-routing-kit/tree/01a6c74a96ae864c1a6c05e6aba144286660261f).
- Ende, B., Gomber, P., & Lutat, M. (2009). *Smart order routing technology in the new European equity trading landscape*. [DOI](https://doi.org/10.1007/978-3-642-04280-5_17).
- Coelho, L. C., Cordeau, J.-F., & Laporte, G. (2014). *Thirty years of inventory routing*. [DOI](https://doi.org/10.1287/trsc.2013.0472).

<div class="callout"><strong>Begleitpaket.</strong> Der Quelltext beider Fassungen, die gemeinsame Satzvorlage, die Prüffälle und ein reproduzierbarer Ausführungsnachweis liegen dem Release bei. Die deutsche Fassung ist die Leitfassung.</div>

<div class="fine">Philipp Gandolfi · Gandolfi Insight, Basel · ORCID 0009-0001-6326-384X. Unabhängiges Arbeitspapier ohne Peer-Review. Bei der redaktionellen und technischen Überarbeitung wurden KI-gestützte Werkzeuge eingesetzt. Text und Abbildungen CC BY 4.0, Code Apache-2.0.</div>
