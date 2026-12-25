# PrintSim 3D v1.3 Beta – geometrisk analys, fysik och förenklad hållfasthet

## Nyheter i v1.3 Beta

- Status direkt i fysikpanelen: grå = ej testat, röd = underkänd startmontering, gul = numeriskt resultat som måste granskas, grön = godkänd geometrikontroll i huvudfönstret (inte en utskriftsgaranti). Rött visar original-STL:ernas volymöverlapp och ramar runt berörda delar. Resultat kan sparas även vid blockerat fysiktest.
- Orange pilar visar upp till sex starkaste beräknade kontaktkrafter på den visade punkten, i N. Längden är relativ med en minsta synlig längd. De avser kontaktmodellen, inte en uppmätt kraft i plasten. Kryssrutorna styr visning av pilar och STL-överlapp under uppspelning. Kontrollen av original-STL görs för visade mätpunkter, inte alla tidsteg.
- **Montering → Föreslå positionsjustering**: välj en del; sök ±2 mm och ±15° kring delens XYZ-axlar, en ändring i taget. Högst fem slutlägesförslag. Ingen ny eller ökad parvis överlapp accepteras över den numeriska volymtröskeln. Förhandsvisa och bekräfta; ändringen sparas enbart som placering och kan ångras med Ångra automatisk montering. Inte en monteringsväg, formändring eller funktionsgaranti.
- **Exempel → Kronhjul + pinjong (beta)** → Simulering → Fysiksimulering → Kör fysiktest. Originalkronhjul V8.1 (30T, m0,5) och syntetisk 10T-pinjong m0,5, nominell ytterdiameter 6 mm, antaget 2 mm hål, 3,5 mm bredd och 20° tryckvinkel. Förenklad tandrot; inte exakt din motor eller en utskriftsmodell. Drivande X-axel, passiv Z-axel, 0,001 Nmm, 0,06 s, dt 0,00005 s. Kontaktöverföringen ger cirka 28,3–28,5° respektive 9,6–9,7° utan föreskriven utväxling. Ändra momentets tecken för bakåt.
- **Dubbelspärr**: röda initiala överlapp på 4,756200 och 0,089068 mm³. Välj hjulet i positionsverktyget; rotation −15° runt Z minskar till ett kvarvarande par (4,756200 mm³). Det är bara ett geometriskt delförslag, inte en lösning på spärrfunktionen. Skriv inte ut ny bandvagn ännu.
- Inga nya beroenden; tidigare funktioner kvar. Se TEST_RESULTS.md för verifiering.

## Nyheter i v1.2 Beta

- Fysikpanelen är smalare och placeras till vänster. Flikarna Inställningar och Resultat ger ett större läsbart resultatfält. Inställningar kan behöva rullas på mindre skärmar.
- Efter beräkning startar uppspelningen automatiskt. Pausa, spela, välj hastighet 0,05×–2×, hoppa tillbaka till början eller dra reglaget. För ändring av moment, välj fliken Inställningar.
- Avancerad konkav geometri (experimentell): dela en sluten STL i celler med plan och skapa konvexa yttre höljen. Högst 384 approximerade kroppar per del och 768 kroppar totalt; max 2 % sammanlagd överskottsvolym per approximerad del och 0,2 mm³ per cell. Det är INTE en lokal måttolerans. Kontakt kan bli fel vid små detaljer; kontrollera geometri med den vanliga STL-analysen. Ingen förändring av STL-filen. Vid ursprungligt eller approximerat överlapp vid start avbryts fysikkörningen.
- **Exempel → Kronhjul mot provhinder → Simulering → Fysiksimulering → Kör fysiktest.** Det verkliga V8.1-kronhjulet (30T, m0,5) testas mot ett litet fast syntetiskt hinder, inte motorpinjongen. Avancerat läge, pivot, tid 0,06 s och övriga standardvärden väljs automatiskt. Resultat ca +2,007° respektive −1,973° för moment +0,005 respektive −0,005 Nmm. Kontakten stoppar/avleder tandens rörelse i detta numeriska prov.
- **Exempel → Montera dubbelspärr (exempel) → Fysiksimulering → Avancerad konkav geometri.** Alla fyra STL-filer kan approximeras, men två befintliga volymöverlapp blockerar testet. Granska namngivna delpar. Den fullständiga spärr- och kronhjul/pinjongmekanismen är ännu inte verifierad. Skriv inte ut en ny mekanism utifrån detta resultat.
- 74 automatiska tester passerade på Linux. Mac-grafik i v1.2 återstår att verifiera. Komplexa beräkningar kan tillfälligt göra panelen otillgänglig.

## Funktioner från v1.1 Beta

- Tydliga fällbara kategorier: Projekt, Montering, Simulering, Hållfasthet och Exempel. En kategori åt gången; hela exempellistan visas utan dold skroll. Testhistorik ligger kvar vid status.
- Nytt fysikexempel **Tandkontakt (2 delar, beta)** med 12 och 18 förenklade tänder. Kör fysiksimulering med de förvalda gångjärnen, standardmoment 0,005 Nmm, tid 0,12 s och steg 0,00005 s. Kontakt ger rörelse av det passiva hjulet. Prova omvänt tecken på momentet.
- Raka, slutna Z-extrusioner med identiska ändkonturer kan delas upp i konvexa prismor; hål och tandluckor bevaras. En gräns på 160 prismor/del och 320 totalt förhindrar alltför stora experiment. För komplexa, koniska och flernivådelar krävs i v1.2 det experimentella avancerade läget. Ingen automatisk förenkling av original-STL.
- Fysik med delade kontaktkroppar använder MuJoCo PGS och äldre konvexa kollisionsalgoritmen (native CCD av), kontakttidskonstant 0,003 s. Det är en numerisk modell med särskild risk för kontaktartefakter vid prismornas gränser. Rotationstest använder fortsatt den verkliga STL-geometrin i diskreta lägen.
- Fullständig tandkontakt för de riktiga kronhjulen och dubbelspärren samt det finmaskiga kugghjulståget är ännu inte verifierad. Se begränsningar och testresultat. Gör ingen ny bandvagnsutskrift utifrån denna beta.

## Funktioner från v1.0 Beta

**Tre separata verktyg – olika frågor:**

- Geometrisk simulering (som v0.9): STL-volymöverlapp, rak insättning, monteringsordning och föreskrivna rotationer.
- Fysiksimulering: MuJoCo 3.3.7 räknar stel-kroppsrörelse med moment, normal- och friktionskrafter. Närmaste konvexa delar, enkla raka konkava Z-profiler och experimentell avancerad konkav geometri, idealiska gångjärn, noll gravitation. Kräver giltiga slutna STL-delar. Tandkontakt kan provas i det nya begränsade exemplet, inte en validerad spärrmodell.
- PLA-hållfasthet: liten linjär balk-FEM (12 tvånodselement) för inspänd massiv balk, punktlast, axiallast och vid rund sektion torsion. Inte 3D-FEM av STL. Använd uppmätta tvärsnitt och materialvärden.

Klicka på den svenska eller brittiska flaggan ovanför dellistan för att byta språk direkt när inget rörelsetest pågår. Delar och placeringar behålls; språkval sparas lokalt. Appens knappar, dialoger, egna resultat och nya exporter finns på svenska och engelska. Tidigare testhistorik behåller testspråket, filnamn och tekniska fel från externa bibliotek översätts inte alltid. Operativsystemets egna dialogelement kan följa systemets språk.

### Test 1 – fysisk kontakt, moment och friktion

1. Klicka **Fysiktest (arm och hinder)**, markera första delen och klicka **Fysiksimulering**. Exemplet är en uppskalad konvex provmodell (30 mm arm), inte en verklig motor eller en utskriftsrekommendation.
2. Behåll axel Z och centrum 0,0,0, övriga delar fasta. Drivmoment 0,005 Nmm, lagerfriktion 0, kontaktfriktion μ 0,4, densitet 1240 kg/m³, tid 0,12 s, tidssteg 0,00005 s.
3. Klicka **Kör fysiktest**. I vår Linuxmiljö blev slutvinkeln ca 66,62°, största sammanlagda normalkraft ca 0,227 N, största sammanlagda tangentiella kraft ca 0,091 N och maximal numerisk inträngning ca 0,035 mm. 2401 mät-/beräkningspunkter. Kontaktvärden är numeriska uppskattningar och varierar med tidssteg/solver.
4. Dra reglaget för att inspektera beräknade positioner i 3D (flytta vid behov dialogen åt sidan). **Spara resultat** ger en rapport med inställningar och resultat.
5. Ändra μ till 0, kör igen: tangentiell kontaktkraft ska vara noll. Byt gärna tecken på drivmomentet. En passiv rörlig del kan väljas med egen axel och pivot; den drivs av kontakt och inte av föreskriven utväxling. Exempel: andra delen, Z, pivot 0,14,0.
6. Stäng dialogen för att återgå till originalmonteringen. Sista giltiga beräkningen finns i testhistoriken.

MuJoCo valdes efter praktiska tester med 3.3.7. Senare version 4.2.0 provades också men den äldre versionen används för ett mindre och reproducerbart beroende. Konvexa höljen skulle fylla kronhjulets tandluckor och spärrens hål, därför krävs godkänd profiluppdelning eller avancerad approximation för delar vars solidvolym understiger 99,99 % av konvexa höljets volym. Detta är ett numeriskt konservativt urval, inte en garanti om exakt convexitet. Yttre approximation kan ge avvikande kontaktkrafter, även när volymgränsen uppfylls. Max 8 delar och 2 rörliga gångjärn; konstant drivmoment, idealiska lager, torr lagerfriktion samt fast liten viskös dämpning 1e-8 Nm·s/rad. Kontakt är mjuk/numerisk och kan penetrera. Inget motorvarvtalsreglage, ingen validerad motor-, fjäder-, material-, rem- eller tandmodell. Numeriska varningar avbryter testet.

### Test 2 – förenklad hållfasthet

1. Klicka **PLA-hållfasthet**. Om en del är markerad föreslås dess begränsningslådas mått; de är inte säkert verkligt tvärsnitt. För referenstestet: L=30 mm, B=H=4 mm, rektangulär massiv, E=2500 MPa, antagen gräns 25 MPa, ändlast 1 N, axiallast 0.
2. Klicka **Beräkna hållfasthet**. Förväntad nedböjning 0,16875 mm, böjspänning 2,8125 MPa, inspänningsreaktion −1 N och −30 Nmm. Den kombinerade jämförelsespänningen inkluderar konservativ skjuvskattning och blir ca 2,8172 MPa. Kvoten antagen gräns/spänning ca 8,87 är inte en certifierad säkerhetsfaktor.
3. Prova runt massivt tvärsnitt med ändmoment för torsion. Kort/tjock balk (L / största sektionsdimension < 5) avvisas, stora beräknade nedböjningar ger varning.

Detta är en lättviktig FE-modell för en slank ideal balk, vald för att undvika ett tungt nätgenererings- och 3D-FEM-beroende. Linjär elastisk isotrop beräkning; axial och cirkulär torsion beräknas analytiskt. Inget skydd mot knäckning, plastisk deformation, sprickor, lagerbindning, infill, hål, skåror, utmattning eller lokala spänningskoncentrationer. Använd aldrig kvoten som bevis för att en PLA-del håller. Värden för PLA är endast ändringsbara räkneexempel.

### Test 3 – språk, status och kugghjul

- Byt till brittisk flagga. Öppna rotations-, monterings-, fysik- och hållfasthetsdialogerna. Byt tillbaka när en dialog har stängts.
- Ladda **Kugghjulståg (3 delar)** och välj **Simulera rotation**. Kandidatkopplingen fyller nu själv i +1, −0,666667, +1. Kontrollera alltid förslaget innan start. Knappen för manuellt bekräftat förslag finns kvar. Automatisk detektering gäller endast parallella raka ytterprofiler.
- Testa 360° framåt och bakåt. Vid start, paus och återställning visar statusmärket aktuell teststatus i stället för en gammal röd varning.
- Historia och tidigare funktioner finns kvar.

### Bandvagnens riktiga delar

V8.1 kronhjul (30T, m0,5) finns som eget exempel. V8.4 dubbelspärrens fyra faktiska STL-filer finns kvar i examples/assembly. Den tidigare, förinställda monteringen ger två verkliga volymöverlapp: drivaxel/hjul ca 4,756200 mm³, hjul/spärr ca 0,089068 mm³. Alla fyra delarna och kronhjulet är konkava och går att approximera i v1.2. Fysikläget kan ännu inte köra deras sammansatta mekanism och avvisar överlappande startlägen. Tidigare insättningstest av lång axeldel mot basen blockerades i båda riktningar. **Bandvagnens mekanism är inte verifierad eller redo för ny utskrift.** Full fysisk kontaktsimulering av bandvagnens komplexa kuggar och spärrar samt verklig 3D-FEM återstår.

## Starta på Mac

Packa upp ZIP-filen och dubbelklicka `Starta.command`. Python 3.12 som tidigare. Nytt beroende MuJoCo 3.3.7 samt SciPy (för konvexa höljen). Ingen FreeCAD krävs. Vid första start i en ny mapp installeras beroenden (internet behövs); därefter kontrolleras att de finns och appen startas lokalt. Om macOS blockerar dubbelklick, öppna Terminal i programmappen och kör `bash Starta.command`.

## Kvar från v0.9: montera flera delar

1. Klicka **Flerdelsexempel (4 delar)**. Markera den första delen, den fasta axeln.
2. Klicka **Montera flera delar**, välj fast bas och klicka **Hitta monteringsordning**.
3. Med standardinställningarna ska alla fyra delar kunna monteras. Det geometriska diametrala spelet för ringarna är ca 0,392 mm. Slutläget kontrolleras för alla delpar.
4. Klicka **Spela monteringsordning**. Varje ring visas när den förs in längs en beräknad rak insättningsväg. Delarna har egna färger. Du kan pausa, fortsätta eller återställa.
5. Klicka **Använd monteringsplan** efter en fullständig förhandsvisning, eller välj **Montera direkt** i dialogen. **Ångra automatisk montering** återställer hela den senaste automatiska placeringen.
6. Klicka **Analysera alla delar** för kontroll av slutläget.

Med egna STL-filer: importera 2–8 delar, markera fast bas och använd samma arbetsflöde. Programmet prövar alternativa monteringsordningar med runda axel- och hålytor (högst 36 referenskontroller, begränsat antal förslag). Delar som ännu inte monterats förutsätts ligga utanför arbetsområdet; varje ny del kontrolleras mot dem som redan monterats. Insättningen verifieras i diskreta mätpunkter, och animationen visar ett urval av dessa. Om en fullständig plan inte hittas visas en eventuell delplan, som inte kan appliceras automatiskt. Omorientering, hantering utanför arbetsområdet, snäppfästen och verklig monterbarhet verifieras inte.

## Kvar från v0.9: kugghjulståg

1. Klicka **Kugghjulståg (3 delar)**. Markera den första delen (24 tänder).
2. Välj **Simulera rotation** och **Koppla kugghjulståg automatiskt (experimentell)**.
3. Läs och bekräfta förslaget. I exemplet är tandantalen 24, 36, 24 och de relativa rotationshastigheterna +1, −0,666667, +1. Det mellersta hjulet snurrar alltså åt motsatt håll.
4. Välj ett motorvarv och max vinkelsteg 2°. Starta testet. Rotationspilar visar riktningarna. Vid framåt och bakåt ska exemplet klara samtliga 181 mätpunkter med tre kontrollerade delpar per punkt. Återställ mellan testerna.
5. Med **Testhistorik** kan du se och exportera resultat från den aktuella sessionen. Det är ingen verifiering av efteråt ändrad geometri.

Kugghjulsförslaget bygger på detekterade upprepningar, ungefärlig modul, axelriktning, centrumavstånd och axiellt överlapp. Användaren måste godkänna förslaget. Programmet beräknar föreskrivna utväxlingar och kontrollerar kollisioner under rotation; det simulerar inte kontaktkrafter, faktisk momentöverföring eller glapp. Endast kandidater till utvändiga parallella kugghjulskopplingar stöds. De tre provkugghjulen är avsedda för att testa simulatorn, inte som utskriftsfiler för bandvagnen.

## Testa automatisk montering (v0.8)

1. Klicka **Axel- och hålexempel** i kategorin Exempel. En blå, snedställd axel och en gul ring laddas. Axelns diameter är 6,000 mm; hålets nominella diameter är 6,400 mm.
2. Markera `01_axel.stl`. Klicka **Automontera vald del**.
3. Välj `02_hallare.stl` som fast del och klicka **Hitta monteringsförslag**. Standardkrav: minst 0,20 mm diametralt geometriskt spel, maximalt 1,00 mm diameterdifferens, mätsteg 0,25 mm.
4. Förväntat resultat: **Fri, spel OK**, konservativt minsta diametralt spel ca 0,392 mm, slutöverlapp 0,000000 mm³. Programmet hittar en insättningsväg från båda håll. Förhandsvisa (flytta vid behov dialogen åt sidan för att se 3D-vyn) och klicka **Använd valt förslag**. Axeln riktas och förs in i hålet i den virtuella monteringen.
5. **Analysera alla delar** kontrollerar alla par i slutläget. Du kan ångra den senaste automatiska placeringen med **Ångra automatisk montering**. Spara sedan projektet eller simulera rotation.

### Vad v0.8 gör

- Känner igen fullständiga, triangulerade runda cylinderväggar och skiljer invändiga hål från utvändiga axelytor med hjälp av ytnormalerna. Fungerar även för snedställda axlar. **Identifiera axlar och hål** visar centrum, riktning, diameter och längd samt markeringar i 3D.
- Flyttar en vald del mot en referensdel åt gången. Provar högst 12 passande ytpar, två axelriktningar, ett begränsat antal axiella positioner och vridningar. Andra delar står still. Avbryt om sökningen tar för lång tid.
- Kontrollerar kollision mot **alla andra delar**, dels i slutläget, dels längs provade raka insättningsvägar från båda håll. Godkänner inte ett blockerat insättningsförslag bara för att slutläget är kollisionsfritt. Resultatet visar nominell diameterdifferens och konservativt minsta diametralt spel för perfekt centrerade STL-ytor (radialspel är hälften). Minimikravet är användarens val, inte kalibrerad PLA-tolerans.
- **Använd valt förslag** aktiveras bara när minst en provad insättningsväg är fri i mätpunkterna, slutläget är kollisionsfritt och valt minsta spel uppfylls. Ingen del flyttas permanent vid förhandsvisning eller avbruten dialog.
- I rotationsdialogen används geometriskt rotationscentrum och axelriktning när de hittade cylindriska ytorna har en gemensam axel. Användaren kan justera förslaget. Tidigare X/Y/Z och relativa rotationsförhållanden finns kvar.
- **Tandräkning (experimentell)** känner igen upprepade raka ytterprofiler på flera tvärsnitt. Förhållandet för en direkt utvändig parallell kugghjulskoppling beräknas som −drivande tandantal/följande tandantal. I rotationsdialogen kan man begära förslag och godkänna det efter kontroll. Räknar inte faktiska ingrepp, involut, profilförskjutning eller moment; kan misstolka andra periodiska profiler. Kronhjul stöds inte.
- Förbättrad belysning i 3D-vyn, bibehållna individuella färger och röd kollisionsmarkering.

### Verifierat på tidigare bandvagnsdelar

På `01_drivaxel.stl` identifieras två Ø4 mm axelavsnitt, ungefär 7,4 mm och 2,8 mm långa, samt en Ø12 mm stoppskiva. Basens `03_testbas.stl` har en Ø4,4 mm rund invändig vägg. Vid standardtestet har placeringen för det långa axelavsnittet inget överlapp i slutläget men **blockerad rak insättning från båda provade håll**. Det korta axelavsnittet ger ett geometriskt möjligt förslag men är inte bevis på att det är rätt för bandvagnens mekanism. Skriv inte ut en ny version enbart på detta resultat.

I `examples/gears` finns ditt tidigare V4-kugghjul (32 tänder) och en syntetisk 16-lobad testprofil (endast simulator, EJ UTSKRIFT). Importera båda, markera V4 och välj **Tandräkning**. Resultat: 32 respektive 16 upprepningar, teoretiskt direkt utvändigt förhållande −2. Detta test verifierar tandräkning, inte fungerande kuggingrepp. De tidigare kronhjulsexemplen avvisas av tandräknaren i stället för att gissa.

### Begränsningar i automatisk montering

STL har inget riktigt CAD-featureträd. D-formade hål, ofullständiga cylindrar, gängor, delade axlar och mer komplicerade funktioner kan missas. Runda utvändiga ytor är geometriska kandidater, inte nödvändigtvis avsedda axlar. Sökningen testar ett begränsat antal förslag och kan missa en möjlig monteringsväg. Rak insättning samplas, inte kontinuerligt. Högst 1000 förflyttningssteg per insättningsriktning. Högst 250 000 trianglar per del vid automatisk cylinderdetektering. Övriga par av fasta delar behöver fortfarande kontrolleras med **Analysera alla delar**. Från v0.9 kan en begränsad monteringsordning föreslås med runda ytor. Snäpplås, elastisk deformation, kraft, friktion och fysisk tryckpassning härleds inte.

## Kvar från v0.7

- Varje STL får egen färg och samma färgikon i dellistan. Rött är reserverat för kollision. Vid verifierad volymöverlappning blir delarna genomskinliga, röd volym visas och berörda delar får röda begränsningsramar. Klicka **Visa normala färger** efter en statisk kontroll.
- **Analysera alla delar** kontrollerar alla par av slutna volymer, inklusive helt inneslutna delar. Ohälsosamma/icke-slutna modeller avbryter testet i stället för att rapporteras som säkra.
- **Simulera rotation**: välj drivande del. Ställ in axel X/Y/Z och rotationscentrum. Alla andra delar står still om utväxlingen är 0. Ange en positiv eller negativ utväxling för varje följare. En manuell utväxling på −0,5 betyder halv hastighet i motsatt riktning. Axelförslag bygger på ytterkonturer; kontrollera dem mot den riktiga axeln.
- Ange målhastighet (RPM), riktning, antal motorvarv och max vinkelsteg per del. Kollision kontrolleras redan i startpositionen och sedan vid varje mätpunkt. Testet stannar och behåller den felande positionen. Paus/fortsätt och återställ är separata knappar. Återställ återgår till ursprunglig montering; testet ändrar inte delarnas sparade positioner.
- **Rörelsetest (exempel)**: tryck på knappen, markera första delen (motorarm), välj **Simulera rotation**, ställ axeln till **Z** och centrum 0,0,0, övriga utväxlingar 0. Med 2° steg och framåt ska testet stanna vid 68° på grund av kollision med hindret. Återställ för att prova igen.
- Dubbelspärrsexemplet finns kvar. Vid start visar det två verkliga volymöverlapp (ca 4,756200 mm³ och 0,089068 mm³). Det är alltså inte en godkänd montering; inkorrekt positionering/geometri behöver utredas innan utskrift.
- Första start som tidigare. Befintliga v0.6-projekt kan öppnas om STL-filerna fortfarande finns på sparade sökvägar. Spara alltid innan ett exempel ersätter projektet.

## Begränsningar

Den tidigare rotationsfunktionen är en geometrisk, stegad kinematisk simulering – inte en fysikmotor. Fysikläget är ett separat, begränsat experiment. Vinkelupplösningen kan missa kollision mellan mätpunkterna. RPM är målhastighet, inte garanti för realtidsprestanda. Varje del har föreskriven rotationsriktning och hastighet. I v0.9 kan utväxlingar och monteringsordningar föreslås geometriskt, men verkligt kuggingrepp, spärrrörelse, belastning, materialdeformation, glapp och friktion simuleras inte. Ingen volymöverlapp i ett test är inte samma sak som tillräcklig utskriftstolerans eller ett fungerande mekaniskt system. Gränsvärdet 0,000001 mm³ är numerisk rapporteringsgräns, inte ett PLA-spelvärde. Manifold3D kräver slutna orienterade STL-volymer.

Tidigare raka monteringstester och ytkontakt finns kvar som separata experimentella verktyg. Förinställda exempelpositioner är inte automatiserad montering. Färgerna för stora mängder delar kan bli lika, men de första tio har särskilda palettfärger.

## Testning

`python -m unittest -v test_v12 test_v11 test_v10 test_planner test_train test_assembly test_gears test_mechanics test_simulation`

Automatiska tester omfattar tidigare geometri, verkliga STL-testfall, kontakt med och utan friktion, passiv kontaktstyrd följare, moment framåt/bakåt, lagerfriktion, mindre tidssteg, avvisning av monteringsfel och konkav geometri, FEM mot analytisk lösning och översättningsformat. Se TEST_RESULTS.md. Qt-kontroller provades utan fysisk skärm i Linux. Mac-installation och interaktiv 3D-visning behöver fortfarande provas. ZIP-filen innehåller källkod, exempel och tester; beroenden installeras första gången, därefter körs appen lokalt och offline. Inget har publicerats.
