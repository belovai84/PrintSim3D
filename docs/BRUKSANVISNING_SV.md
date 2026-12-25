# PrintSim 3D v1.4 RC – bruksanvisning

[English user guide](USER_GUIDE_EN.md) · [Till startsidan](../README.md) · [Detaljerad installationsguide på svenska](INSTALLATION_SV.md)

## 1. Vad programmet är till för

PrintSim 3D hjälper dig som 3D-printar att undersöka om delar krockar, om en axel kan passera ett hål, om en montering kan föras ihop och hur en mekanism kan röra sig. Programmet kan också göra en förenklad uppskattning av böjning, axiallast och vridning i en massiv balk. Målet är att hitta fel före utskrift, inte att garantera att en konstruktion håller i verkligheten.

### Välj rätt verktyg

| Fråga | Verktyg | Vad det mäter |
|---|---|---|
| Överlappar några delar? | Simulering → Analysera alla delar | Volymöverlapp i aktuellt läge (mm³) |
| Vilken axel passar i vilket hål? | Montering → Identifiera axlar och hål / Automontera vald del | Runda facetterade ytor, spel och geometriska monteringsförslag |
| Kan flera delar monteras? | Montering → Montera flera delar | Provade raka insättningsvägar och ordning |
| Kan jag flytta delarna så de slutar krocka? | Montering → Föreslå positionsjustering / Förbättra flera delar | Provade slutlägen och överlapp före/efter |
| Rör sig flera delar utan geometrisk kollision? | Simulering → Simulera rotation | Samplad rotation med angivna axlar och utväxlingar |
| Kan ett hjul faktiskt driva ett annat genom kontakt? | Simulering → Fysiksimulering | Numerisk stel-kroppsdynamik, kontakt, friktion och moment |
| Hur mycket böjer sig en idealiserad PLA-balk? | Hållfasthet → PLA-hållfasthet | Förenklad balk-FEM med angivna materialvärden |

## 2. Installation och start

**macOS:** Packa upp ZIP-filen till en vanlig mapp. Python 3.12 måste finnas. Dubbelklicka på `Starta.command` för svenska eller `Start.command` för engelska. Om macOS frågar om att öppna ett nedladdat skript, granska filen och starta via Terminal i programmappen med `bash Starta.command`. Första starten skapar en lokal virtuell miljö och laddar ned beroendena; därefter krävs normalt ingen nätanslutning. Ingen FreeCAD, molntjänst eller användarkonto krävs. Detta är inte ett signerat .app-paket.

**Linux:** kör `bash Starta.command` med Python 3.12 och en fungerande grafisk miljö. Alternativ installation:
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```
**Windows:** manuell Python-installation kan provas, men Windows har inte verifierats för RC:
```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```
Inga separata binärfiler eller Python-paket följer med. Internet behövs vid första installationen.

## 3. Gränssnittet

- Svenska 🇸🇪 och brittiska 🇬🇧 flaggan växlar appens språk när inget rörelsetest körs. Tidigare testhistorik behåller testspråket.
- Dellistan visar varje STL med egen färg. Klicka på en del innan ett verktyg används.
- Kategorierna **Projekt, Montering, Simulering, Hållfasthet, Exempel** fälls ut genom att klicka på dem.
- 3D-vyn: vänster musknapp och dra för att rotera vyn; scroll för att zooma; mittknapp för panorering (VTK:s standardkontroller). Detta flyttar kameran, inte delarna.
- **Testhistorik** visar prov från denna session, inte ett intyg för den aktuella monteringen. Spara resultaten innan stängning om du vill behålla dem.

| Status | Betydelse |
|---|---|
| Grå – ej testat | Ingen aktuell verifiering, eller test kunde inte köras |
| Röd – underkänd montering | Volymöverlapp eller underkänd geometrikontroll |
| Gul – varning | Numeriskt resultat eller ofullständigt test, kräver granskning |
| Grön – godkänd geometrikontroll | Ingen upptäckt kollision inom just den utförda kontrollens omfattning |
| Cyan | Test pågår, paus eller monteringsförslag |

Röda solida områden är beräknade överlapp av STL-solider; röda ramar visar vilka delar som berörs. Orange pilar visar beräknade kontaktkrafter (N) vid vald fysikpunkt, inte uppmätta krafter. Pillängden är relativ med en minsta synlig längd.

## 4. Egna STL-modeller

1. Exportera varje del som egen sluten STL från ditt CAD-program. Använd millimeter (STL lagrar ingen enhet). Kontrollera att skalan stämmer.
2. Projekt → Importera STL. Välj filerna. Delarna importeras med sina koordinater; vid gemensamt origo kan de behöva flyttas.
3. Montering → Fler monteringsverktyg → Flytta XYZ (mm) / Rotera XYZ (grader). Flytta vald del, kontrollera vyn. Använd Automontera för runda axel/hål-par.
4. Analysera alla delar. Läs kollisionsparen och volymerna. Om en modell inte är en giltig sluten solid behöver STL:n repareras eller exporteras på nytt.
5. Projekt → Spara projekt sparar JSON med STL-sökvägar och transformationsmatriser, inte STL-innehållet. Behåll de ursprungliga STL-filerna på samma sökvägar. Öppna projekt återläser dem.

## 5. Montering och positionskorrigering

### Automontera en del
Välj **Axel- och hålexempel**. Markera axeln, Automontera vald del, välj hållare. Sök monteringsförslag; standardkravet för diametralt spel är 0,20 mm. Välj ett förslag och förhandsvisa. Kontrollera monteringsvägen och bekräfta. Ø6 mm axel i Ø6,4 mm hål ger ungefär 0,392 mm konservativt diametralt geometriskt spel (STL-facetter reducerar den effektiva hålradien). D-former och andra icke-cylindriska ytor kan missas.

### Montera flera delar
Öppna **Flerdelsexempel (4 delar)**. Markera den fasta axeln. Klicka på Montera flera delar → Hitta monteringsordning. Förhandsvisa/spela ordningen; använd planen först när rätt ordning och läge valts. Verktyget provar raka vägar i diskreta steg, inte flexibla spärrar eller valfria kurvor. Även ett komplett förslag är inte en fysisk passformsgaranti.

### Föreslå positionsjustering
Välj 2–8 delar. I verktyget väljer du en rörlig del. Sök ±2 mm / ±15° kring en axel i taget. Välj bland högst fem förbättringar. Förhandsvisa innan du godkänner. Övriga delar hålls fasta. Förslag får inte skapa ett nytt eller öka ett befintligt kollisionspar över numerisk tolerans.

### Förbättra flera delar (nytt i v1.4)
1. Markera en del som ska vara fast och öppna verktyget i Montering.
2. Kryssa i alla delar som **måste** vara fasta, t.ex. basen och en monterad axel.
3. Klicka på Sök förbättring för flera delar. Programmet provar en del i taget och väljer förbättringar. Varje rörlig del får flyttas eller roteras högst en gång inom samma gränser. Upp till åtta delar.
4. Läs sammanfattningen Före/Efter (antal kollisionspar och volym). En lista visar vilka delar som ändras.
5. Klicka på Visa före och Visa efter för att jämföra i 3D. Välj Använd förslag bara när du granskat efterläget. En extra kontroll görs innan tillämpning. Ångra via Fler monteringsverktyg → Ångra automatisk montering.
6. Om kollisioner kvarstår visas deras XYZ-utbredning och råd om vilka mått som bör undersökas i CAD. När lämpliga runda ytor hittas visas ett möjligt axel/hål-par med uppskattat spel; det är inte säkert att just dessa ytor orsakar kollisionen.

**Viktigt:** XYZ-utbredning är inte djupet som ska fräsas eller skäras bort. Sökningen bevarar inte automatiskt axelkopplingar eller mekanisk funktion, och kan missa bättre kombinationer. Den ändrar endast placeringar. Inga STL-former skrivs om. Testa insättningsväg och rörelse på nytt.

## 6. Geometrisk rotation

Öppna **Kugghjulståg (3 delar)**. Simulera rotation. Välj drivande del, axel, pivot och riktning. De föreslagna relativa utväxlingarna för exemplet är +1, −0,666667, +1. Verifiera innan körning; ett standardvarv med 2° steg ger 181 mätpunkter. Pausa vid behov och återställ rörelse när testet är klart. Geometrisk rotation föreskriver rörelsen; den räknar inte ut kuggkrafter eller om motorn orkar.

**Rörelsetest (exempel)** har en arm och ett hinder. Här ska programmet stoppa vid en kollision, färga överlappet rött och rapportera vinkeln. Kortare steg minskar risken att missa en kollision mellan mätpunkter, men ger ingen kontinuerlig kontroll.

## 7. Fysik: kontakt, friktion och vridmoment

Öppna **Fysiktest (arm och hinder)**. Välj Fysiksimulering; behåll standardvärden.
- Drivande del: motorarm, Z-axel, XYZ-pivot 0,0,0 mm.
- Övriga delar fasta. Passiv del kan väljas med egen axel och pivot.
- Drivmoment: +0,005 Nmm (negativt värde vänder riktningen).
- Lagerfriktion: 0 Nmm; kontaktfriktion μ=0,4 (dimensionslös).
- Densitet: 1240 kg/m³; tid: 0,12 s; tidssteg: 0,00005 s.
- Avancerad konkav geometri behövs inte för arm/hinder; för kronhjul och dubbelspärr krävs experimentellt läge för avancerad geometri.

Klicka Kör fysiktest. Resultatet visar en gul sammanfattning med antal kontaktsteg, största numeriska inträngning och slutvinklar. Läs sedan krafter (N), reaktionsmoment (Nmm) och modellens antaganden. Prova friktion 0 och kör igen – tangentiell kontaktkraft bör bli noll. Spela, pausa och dra reglaget. Bocka i Visa STL-överlapp och Visa kontaktkrafter. Spara resultat som text. Kontroll av original-STL sker vid visad mätpunkt, inte alla interna tidssteg.

**Kronhjul + pinjong (beta)**: standardinställningarna väljer ett syntetiskt 10T m0,5-pinjonghjul (6 mm nominell ytterdiameter, 2 mm antaget hål och 3,5 mm bredd), X-axel i (7.5, 0, 5.3) mm, passivt 30T kronhjul runt Z vid (0, 0, 1.425) mm, +0,001 Nmm, 0,06 s. Avancerad konkav geometri är förvald. Kör och prova därefter −0,001 Nmm. Referens: ungefär +28,34°/+9,66° respektive −28,09°/−9,63°. Utväxlingen är inte föreskriven. Pinjongen är approximativ, inte en uppmätt motordel eller utskriftsmodell.

Fysiken använder MuJoCo med idealiska gångjärn, konstant vridmoment, ingen gravitation, mjuk kontakt och uppskattade materialparametrar. Max åtta delar och två rörliga gångjärn. Avancerade konkava geometrier approximeras med konvexa delkroppar; lokala tandluckor och krafter kan avvika. Startöverlapp avvisas. Den gula varningen ska inte ersättas med grönt enbart för att beräkningen gick klart.

## 8. Förenklad PLA-hållfasthet

Öppna Hållfasthet → PLA-hållfasthet. Välj rektangulär eller rund massiv sektion. Ange verklig fri längd, bredd/diameter och höjd i böjriktningen, E-modul, antagen tillåten spänning och ändlast. Runda sektioner kan även belastas med vridmoment. Om en STL valts föreslås dess begränsningslådas mått; korrigera dem så de representerar en verklig balk.

Referenstest: L=30 mm, B=H=4 mm, E=2500 MPa, antagen spänningsgräns=25 MPa, tvärlast=1 N, axiallast=0. Beräknad ändnedböjning 0,16875 mm, böjspänning 2,8125 MPa. Kvoten antagen gräns/spänning är en modellkvot, inte en säkerhetsfaktor. PLA-densitet och hållfasthetsvärden är antaganden, inte garanterade Bambu A1 Mini-värden.

Balkmodellen är linjär-elastisk, isotrop och förenklad. Inte full 3D-FEM av STL. Lagerbindning, infill, anisotropi, knäckning, utmattning, lokala skåror och sprickor ingår inte. Använd verkliga materialtester.

## 9. Alla inbyggda exempel

| Exempel | Vad du testar |
|---|---|
| Flerdelsexempel (4 delar) | Monteringsordning för axel och ringar |
| Kugghjulståg (3 delar) | Föreskriven rotation i båda riktningar |
| Axel- och hålexempel | Cylinderdetektering, spel, rak insättning |
| Montera dubbelspärr (exempel) | Röd kollision, positionsförslag, kvarvarande CAD-problem |
| Rörelsetest (exempel) | Geometriskt stopp vid hinder |
| Fysiktest (arm och hinder) | Kontakt, friktion och moment |
| Kronhjul (V8.1) | Granska originalgeometri |
| Kronhjul mot provhinder | Avancerad approximativ kontakt |
| Kronhjul + pinjong (beta) | Kontaktstyrd överföring, båda riktningar |
| Tandkontakt (2 delar, beta) | Förenklade 12/18T-hjul, kontaktstyrd rörelse |

**Dubbelspärren:** förinställt startläge ger två överlapp (4,756200 mm³ och 0,089068 mm³). Prova Förbättra flera delar med bas och drivaxel låsta. Den mindre kollisionen kan försvinna men det större överlappet kvarstår. Detta är ett avsiktligt feltest, inte en utskriftsklar bandvagn.

## 10. Checklistan före utskrift

- [ ] Rätt enhet, skala och giltiga STL-solider.
- [ ] Rätt monteringslägen och spel i verkliga snitt.
- [ ] Ingen upptäckt volymöverlapp i tänkt slutläge.
- [ ] Insättningsvägen kontrollerad; kontrollera stopp och spärrar.
- [ ] Rätt rörelseriktning och rotation åt båda håll.
- [ ] Om relevant: kontaktfysik och känslighet för tidssteg, friktion, last.
- [ ] Verkligt material, lagerorientering, toleranser och motorlast undersökta.
- [ ] Billigt, litet provtryck vid behov innan komplett modell.

## 11. Felsökning

- **Appen startar inte:** kör startskriptet via Terminal och läs feltexten. Kontrollera Python 3.12 och att beroendena installerats.
- **Fysiktest blockerat:** läs orsaken. Rött innebär att startöverlappar måste åtgärdas. Om geometrin inte stöds, prova avancerat läge eller geometriska kontroller. Ett konkavt hål får inte ersättas med ett helt konvext hölje bara för att tvinga igenom testet.
- **Inga förbättringar:** sökningen är begränsad. Lås rätt referenser, prova annan del, eller korrigera i CAD.
- **Långsamt:** stora STL-filer och konkav uppdelning kräver CPU. Använd mindre modeller, kortare tid eller färre delar. Beräkningen kan tillfälligt blockera gränssnittet.
- **Inga pilar:** välj en mätpunkt med kontakt; en kraft kan vara skymd bakom modellen. Rotera kameran.
- **Filer saknas när du öppnar projekt:** flytta tillbaka STL-filerna eller importera dem på nytt. Projektfilen är inte en inbäddad STL-arkivfil.

## 12. För utvecklare

Källkoden är Python, PySide6, PyVista/VTK, trimesh, Manifold3D, NumPy/SciPy och MuJoCo. Läs [testresultaten](../TEST_RESULTS.md). Kör `python -m unittest discover -v` i programmappen efter att beroenden installerats. På Linux kan Qt-logiktest köras med `QT_QPA_PLATFORM=offscreen PYVISTA_OFF_SCREEN=true python gui_smoke.py`. Detta verifierar inte macOS-grafik. Inga externa kopplingar till FreeCAD eller servrar vid körning.
