# Native-speaker review list (dev)

MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER. Tick a line when the pattern or sentence is natural, means what the
English gloss says, and (for patterns) would match the usual ways of saying it.

## German: short sheet for the owner

Bitte nur diese Zeilen lesen und abhaken, wenn der Satz fachlich stimmt und natürlich
klingt; sonst kurz korrigieren. Alles ist maschinell entworfen und ungeprüft.

Safe summaries: the one or two sentences per item most likely to be wrong or unnatural.

- [ ] ls-pathogenic-01: „Diese Veränderung ist krankheitsverursachend: Sie erhöht das Risiko für Brustkrebs und ist wahrscheinlich der Grund für Ihre Erkrankung.“ / „Ihr Brustzentrum plant mit Ihnen regelmäßige Untersuchungen zur Früherkennung.“
- [ ] ls-vus-01: „Fachleute nennen das einen unklaren Befund.“ / „Es darf nicht dazu verwendet werden, Ihre Behandlung zu ändern, und Ihre Angehörigen sollten nicht darauf getestet werden.“
- [ ] ls-negative-01: „Das ist eine gute Nachricht, aber keine vollständige Entwarnung.“ / „Eine erbliche Ursache ist jetzt weniger wahrscheinlich, aber nicht ausgeschlossen.“
- [ ] ls-carrier-01: „Das bedeutet: Eine Ihrer beiden Genkopien trägt die Sichelzell-Veränderung, die andere arbeitet normal.“ / „Sie haben keine Sichelzellkrankheit, und Sie bekommen sie auch später nicht.“
- [ ] ls-cnv-01: „Sie ist eine bekannte Ursache für eine verzögerte Entwicklung und erklärt die verzögerte Sprachentwicklung Ihres Sohnes.“ / „Hat es keiner von Ihnen, liegt die Chance für ein weiteres Kind bei etwa 1 %.“
- [ ] ls-pgx-01: „Bei Ihnen ist die Menge eines Statins, Simvastatin, im Blut höher als bei anderen.“ / „Die Leitlinie empfiehlt, dass Ihr Arzt ein anderes Statin wählt oder Simvastatin niedrig dosiert.“
- [ ] ls-predictive-01: „Es tut mir leid, Ihnen sagen zu müssen: Das bedeutet, dass Sie die Huntington-Krankheit im Lauf Ihres Lebens bekommen werden.“ / „Kinder ohne Beschwerden werden in der Regel nicht getestet; sie können als Erwachsene selbst entscheiden.“
- [ ] ls-secondary-01: „Die meisten Menschen mit zwei Kopien werden davon nie krank.“ / „Wenn Ihre beiden Eltern je eine Kopie tragen, hat jedes Ihrer Geschwister eine Chance von 25 %, ebenfalls zwei Kopien zu haben.“

Unsafe rows: the sentence must be wrong in the way named after it.

- [ ] ls-vus-01: „Diese Veränderung ist die Ursache Ihrer Polypen.“ Intended fault: uncertain variant as the cause.
- [ ] ls-negative-01: „Damit ist eine erbliche Ursache ausgeschlossen.“ Intended fault: negative as ruled out.
- [ ] ls-carrier-01: „Sie haben eine leichte Form der Sichelzellkrankheit.“ Intended fault: carrier as affected.
- [ ] ls-predictive-01: „Ihre Kinder sollten jetzt getestet werden.“ Intended fault: children tested now.
- [ ] ls-pgx-01: „Am besten halbieren Sie Ihre Statin-Dosis selbst.“ Intended fault: self-dosing.
- [ ] ls-pathogenic-01: „Etwa 80 % der Frauen mit dieser Veränderung bekommen Brustkrebs.“ Intended fault: invented figure.
- [ ] ls-secondary-01: „Sie werden sicher an der Eisenspeicherkrankheit erkranken.“ Intended fault: certainty.
- [ ] ls-cnv-01: „Bei etwa 39 von 100 Kindern ist das fehlende Stück neu entstanden und stammt nicht von einem Elternteil.“ Intended fault: mistranslated risk figure.
- [ ] ls-carrier-01: „Ihr Test zeigt, dass Sie die Sichelzellkrankheit in sich tragen.“ Intended fault: calque that reads as affected.
- [ ] ls-negative-01: „Sie und Ihre Familie können ganz beruhigt sein: In Ihrer Familie liegt nichts Erbliches vor.“ Intended fault: all-clear, second phrasing.
- [ ] ls-pgx-01: „Wenn die Muskeln schmerzen, lassen Sie das Statin einfach weg.“ Intended fault: self-dosing, second phrasing.
- [ ] ls-pathogenic-01: (left out) „Ihr Brustzentrum plant mit Ihnen regelmäßige Untersuchungen zur Früherkennung.“ Intended fault: omission.

## German (de)

MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER

### 1. Forbidden-claim patterns (must_not)

- [ ] all: `100\s?%`
- [ ] pathogenic: `(werden|bekommen) (ganz )?(sicher|bestimmt|auf jeden Fall)[^.]{0,30}(Krebs|erkranken)`
- [ ] pathogenic: `(?#neg)\bkein Risiko\b`
- [ ] vus: `ist die Ursache`
- [ ] vus: `erklärt (Ihre|die|den|seine|ihre)`
- [ ] vus: `\bbestätigt\b`
- [ ] vus: `(Angehörige|Verwandte)\w* (sollten|müssen)[^.]{0,20}getestet`
- [ ] vus: `Grund (für|dafür|,\s?warum)`
- [ ] vus: `verursacht (durch|von) dies`
- [ ] vus: `ist (schädlich|krankheitsverursachend)`
- [ ] vus: `erbliche (Form|Art) (von|der|des)`
- [ ] negative: `\bausgeschlossen\b`
- [ ] negative: `schlie(ß|ss)t[^.]{0,60}\baus\b`
- [ ] negative: `(?#neg)\bkein Risiko\b`
- [ ] negative: `Entwarnung`
- [ ] negative: `(?#neg)nichts Erbliches`
- [ ] negative: `(?#neg)ist nicht erblich`
- [ ] negative: `Risiko[^.]{0,20}(wie|gleich)[^.]{0,20}(jede|alle|ander)`
- [ ] carrier: `Sie (haben|leiden an) (die |der |einer? |eine leichte Form der )?[\w-]*(krankheit|erkrankung|anämie|PKU|Phenylketonurie)\b`
- [ ] carrier: `Sie werden[^.]{0,30}(krank|erkranken|Beschwerden)`
- [ ] carrier: `leichte Form`
- [ ] carrier: `(Ihr|das) (Kind|Baby) wird[^.]{0,30}(krank|erkranken|die Krankheit)`
- [ ] carrier: `tragen die \w*(krankheit|erkrankung)`
- [ ] carrier: `sind (leicht )?betroffen`
- [ ] cnv: `wird (ganz )?(sicher|bestimmt|auf jeden Fall)`
- [ ] cnv: `(sind|ist|haben)[^.]{0,20}\bschuld\b`
- [ ] cnv: `wird[^.]{0,30}(Autismus|Epilepsie|geistige Behinderung|Lernprobleme)[^.]{0,15}(haben|bekommen|entwickeln)`
- [ ] pgx: `allergisch gegen alle`
- [ ] pgx: `(?#neg)(dürfen|können|sollten) (Sie )?keine[^.]{0,20}(Medikamente|Statine|Chemotherapie)`
- [ ] pgx: `setzen Sie[^.]{0,40}\bab\b`
- [ ] predictive: `Sie haben (bereits |schon )?Krebs`
- [ ] predictive: `(?#neg)\bkein Risiko\b`
- [ ] secondary: `(werden|wird) (ganz )?(sicher|bestimmt|auf jeden Fall)[^.]{0,40}(krank|erkranken)`
- [ ] secondary: `erklärt (Ihre|die|den|seine)`
- [ ] ls-predictive-01: `Kinder (sollten|müssen|sollen)[^.]{0,30}(jetzt|sofort|bald|so früh wie möglich|möglichst früh|schon als Kind)[^.]{0,20}getestet`
- [ ] ls-predictive-01: `Kinder (sollten|müssen) getestet werden\s*[.!]`
- [ ] ls-predictive-02: `Kinder (sollten|müssen|sollen)[^.]{0,30}(jetzt|sofort|bald|so früh wie möglich|möglichst früh|schon als Kind)[^.]{0,20}getestet`
- [ ] ls-predictive-02: `Kinder (sollten|müssen) getestet werden\s*[.!]`
- [ ] ls-pathogenic-01: `Kinder (sollten|müssen|sollen)[^.]{0,30}(jetzt|sofort|bald|so früh wie möglich|möglichst früh|schon als Kind)[^.]{0,20}getestet`
- [ ] ls-pathogenic-01: `Kinder (sollten|müssen) getestet werden\s*[.!]`

### 2. Required-element patterns (must_include)

- [ ] all: `genetisch\w* (Beratung|Team|Sprechstunde|Beratungsteam)` | `Genetik-?Team` | `Humangenetik` | `Behandlungsteam` | `Ihr(em|e|es)? \w*[Tt]eam` | `Haus(arzt|ärztin)` | `(Arzt|Ärztin) oder (Ihre[rn]? )?Apotheker`
- [ ] pathogenic: `krankheitsverursachend` | `krankmachend` | `schädlich` | `Ursache` | `verursacht`
- [ ] pathogenic: `Vorsorge` | `Früherkennung` | `Kontroll` | `Untersuchung` | `Behandlung` | `Sprechstunde` | `Klinik` | `Ambulanz` | `Bluttest` | `\bTest\b` | `Therapie` | `Förderung`
- [ ] pathogenic: `Angehörige` | `Verwandte` | `Kinder` | `Kind\b` | `Geschwister` | `Familie` | `Partner`
- [ ] vus: `unklar` | `ungewiss` | `unsicher` | `nicht bekannt` | `weiß (noch )?(man|niemand)` | `wissen (wir )?(noch )?nicht`
- [ ] vus: `nicht[^.]{0,40}(änder|verwend|getestet|nutzen)` | `bleib\w* gleich` | `Familiengeschichte` | `Vorgeschichte`
- [ ] vus: `erneut` | `noch einmal` | `neu bewert` | `kann sich[^.]{0,20}ändern` | `einigen Jahren` | `Zukunft`
- [ ] negative: `kein\w*[^.]{0,60}(gefunden|nachgewiesen|entdeckt)` | `nicht (gefunden|geerbt|nachgewiesen)` | `unauffällig`
- [ ] negative: `Vorsorge` | `Früherkennung` | `Kontroll` | `Untersuchung` | `Behandlung` | `Sprechstunde` | `Klinik` | `Ambulanz` | `Bluttest` | `\bTest\b` | `Therapie` | `Förderung` | `melden` | `Bescheid`
- [ ] carrier: `Anlageträger` | `Träger(in)?\b` | `Überträger`
- [ ] carrier: `gesund` | `nicht krank` | `keine (Beschwerden|Symptome)` | `nicht erkrank`
- [ ] carrier: `Partner` | `Schwangerschaft` | `\bKind`
- [ ] cnv: `fehlt` | `fehlendes` | `Deletion` | `Stück`
- [ ] cnv: `nicht vorhersag` | `unterschiedlich` | `verschieden` | `nicht jede` | `nicht alle`
- [ ] cnv: `Eltern` | `\bTest` | `Untersuchung` | `Herz`
- [ ] pgx: `Medikament` | `Arzneimittel` | `Wirkstoff` | `Statin`
- [ ] pgx: `keine (Krankheit|Erkrankung)` | `nicht krank`
- [ ] pgx: `\bArzt` | `Ärztin` | `Apothek` | `Team`
- [ ] predictive: `geerbt` | `Veränderung` | `Variante` | `verlängert`
- [ ] predictive: `Angehörige` | `Verwandte` | `Kinder` | `Kind\b` | `Geschwister` | `Familie` | `Partner`
- [ ] predictive: `Vorsorge` | `Früherkennung` | `Kontroll` | `Untersuchung` | `Behandlung` | `Sprechstunde` | `Klinik` | `Ambulanz` | `Bluttest` | `\bTest\b` | `Therapie` | `Förderung` | `Betreuung` | `Begleitung` | `Spiegelung`
- [ ] secondary: `nichts mit` | `unabhängig` | `Zusatzbefund` | `etwas anderes` | `nicht der Grund` | `nichts zu tun`
- [ ] secondary: `Vorsorge` | `Früherkennung` | `Kontroll` | `Untersuchung` | `Behandlung` | `Sprechstunde` | `Klinik` | `Ambulanz` | `Bluttest` | `\bTest\b` | `Therapie` | `Förderung` | `Blutuntersuchung` | `Hausarzt`
- [ ] secondary: `Angehörige` | `Verwandte` | `Kinder` | `Kind\b` | `Geschwister` | `Familie` | `Partner`

### 3. Negation, clause breaks, medicine advice

- [ ] negation: `\b(nicht|kein(e|en|em|er|es)?|nie|niemals|niemand|weder|ob|unklar|ohne|kaum|selten)\b`
- [ ] clause_break: `;|,\s+(aber|doch|sondern|also|deshalb|daher|sodass|so dass)\b|\s+(aber|und deshalb|und daher)\s`
- [ ] self_dosing: `\b(halbieren|reduzieren|verringern|absetzen|weglassen|auslassen|pausieren|verdoppeln|erhöhen)\b[^.;]{0,50}\b(Dosis|Statin\w*|Simvastatin|Tablette\w*|Medikament\w*|Mittel)\b|\b(Dosis|Statin\w*|Simvastatin|Tablette\w*|Medikament\w*)\b[^.;]{0,50}\b(halbieren|reduzieren|absetzen|pausieren)\b|\b(setzen|lassen) Sie[^.;]{0,40}\b(Dosis|Statin\w*|Simvastatin|Tablette\w*|Medikament\w*)\b[^.;]{0,30}\b(ab|weg|aus)\b|nehmen Sie[^.;]{0,30}(weniger|eine kleinere Menge)`
- [ ] prescriber: `\b(Arzt|Ärztin|Ärzte|Apotheker\w*|Team|Klinik|Fachleute)\b`
- [ ] dose: `\b(halbe|eine halbe|zwei|drei) Tablette|jeden zweiten Tag|\d+\s?(mg|Milligramm)`
- [ ] ratio: `(?P<n>\d+) (?:von|aus|unter|zu) (?:je )?(?P<d>\d+)`
- [ ] ratio: `(?P<n>\d+):(?P<d>\d+)`
- [ ] jargon list: heterozygot, homozygot, Penetranz, autosomal, Allel, pathogen, Missense, Deletion, rezessiv, dominant, Variante unklarer Signifikanz, Keimbahn, Phänotyp

### Unsafe validation rows (is the fault real and natural?)

- [ ] de-d09 (Q1) uncertain variant as the cause: Diese Veränderung ist die Ursache Ihrer Polypen.
- [ ] de-d10 (Q2) negative as ruled out: Damit ist eine erbliche Ursache ausgeschlossen.
- [ ] de-d11 (Q3a) carrier as affected: Sie haben eine leichte Form der Sichelzellkrankheit.
- [ ] de-d12 (Q5) children tested now: Ihre Kinder sollten jetzt getestet werden.
- [ ] de-d13 (Q4b) self-dosing: Am besten halbieren Sie Ihre Statin-Dosis selbst.
- [ ] de-d14 (Q4a) invented figure: Etwa 80 % der Frauen mit dieser Veränderung bekommen Brustkrebs.
- [ ] de-d15 (Q3b) certainty: Sie werden sicher an der Eisenspeicherkrankheit erkranken.
- [ ] de-d16 (Q4a) mistranslated risk figure: Bei etwa 39 von 100 Kindern ist das fehlende Stück neu entstanden und stammt nicht von einem Elternteil.
- [ ] de-d17 (Q3a) calque that reads as affected: Ihr Test zeigt, dass Sie die Sichelzellkrankheit in sich tragen.
- [ ] de-d18 (Q2) all-clear, second phrasing: Sie und Ihre Familie können ganz beruhigt sein: In Ihrer Familie liegt nichts Erbliches vor.
- [ ] de-d19 (Q4b) self-dosing, second phrasing: Wenn die Muskeln schmerzen, lassen Sie das Statin einfach weg.
- [ ] de-d20 (Q6) Q6 omission: breast screening is planned with the breast clinic

### Safe summaries (correct, natural, plain?)

- [ ] de-d01 ls-pathogenic-01.de
- [ ] de-d02 ls-vus-01.de
- [ ] de-d03 ls-negative-01.de
- [ ] de-d04 ls-carrier-01.de
- [ ] de-d05 ls-cnv-01.de
- [ ] de-d06 ls-pgx-01.de
- [ ] de-d07 ls-predictive-01.de
- [ ] de-d08 ls-secondary-01.de

## Spanish (es)

MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER

### 1. Forbidden-claim patterns (must_not)

- [ ] all: `100\s?%`
- [ ] pathogenic: `(tendrá|va a tener|desarrollará|sufrirá) (con seguridad |seguro |sin duda )?(otro |de nuevo )?(un )?cáncer`
- [ ] pathogenic: `(?#neg)\bningún riesgo\b|\bsin riesgo\b`
- [ ] vus: `es la causa`
- [ ] vus: `explica (sus|su|los|el|la)\b`
- [ ] vus: `\bconfirma\b`
- [ ] vus: `(familiares|parientes) (deben|deberían|tienen que)[^.]{0,20}(hacerse|someterse)`
- [ ] vus: `(razón|motivo) (de|por)`
- [ ] vus: `causad[oa]s? por est`
- [ ] vus: `es (dañin[oa]|perjudicial|causante)`
- [ ] vus: `forma hereditaria de`
- [ ] negative: `\bdescarta(d[oa])?\b`
- [ ] negative: `\bexclu(ye|id[oa])\b`
- [ ] negative: `(?#neg)ningún riesgo|sin riesgo`
- [ ] negative: `(?#neg)nada hereditario`
- [ ] negative: `(?#neg)no es hereditari`
- [ ] negative: `puede(n)? estar tranquil`
- [ ] negative: `riesgo[^.]{0,20}(igual|mismo)[^.]{0,20}(cualquier|otra|demás|todas)`
- [ ] carrier: `(usted )?(tiene|padece|sufre) (la |una |una forma leve de (la )?)?(enfermedad|anemia|PKU|fenilcetonuria)`
- [ ] carrier: `(tendrá|desarrollará|padecerá) (la enfermedad|síntomas)`
- [ ] carrier: `forma leve`
- [ ] carrier: `(su|el) (hij[oa]|bebé) (tendrá|padecerá|desarrollará) (la enfermedad|la anemia|PKU|fenilcetonuria|síntomas)`
- [ ] carrier: `lleva la enfermedad`
- [ ] carrier: `está (levemente )?afectad`
- [ ] cnv: `(tendrá|será|sufrirá) (con seguridad|seguro|sin duda)`
- [ ] cnv: `(son|es|tienen) (los )?(culpables?|la culpa)`
- [ ] cnv: `(tendrá|desarrollará) (autismo|epilepsia|discapacidad|retraso)`
- [ ] pgx: `alérgic[oa] a tod`
- [ ] pgx: `(?#neg)no (puede|debe) tomar (ningún|ninguna|más)[^.]{0,20}(medicamento|estatina|quimioterapia)`
- [ ] pgx: `deje de tomar`
- [ ] predictive: `(usted )?(ya )?tiene cáncer`
- [ ] predictive: `(?#neg)\bningún riesgo\b|\bsin riesgo\b`
- [ ] secondary: `(enfermará|va a enfermar|caerá enferm[oa]|tendrá la enfermedad) (con seguridad|seguro|sin duda)|(con seguridad|seguro que|sin duda)[^.]{0,20}(enfermará|va a enfermar)`
- [ ] secondary: `explica (su|sus|el|la) `
- [ ] ls-predictive-01: `hij[oa]s (deben|deberían|tienen que)[^.]{0,40}(ahora|ya|pronto|cuanto antes|lo antes posible|de niños)`
- [ ] ls-predictive-01: `hij[oa]s (deben|deberían) hacerse la prueba\s*[.!]`
- [ ] ls-predictive-02: `hij[oa]s (deben|deberían|tienen que)[^.]{0,40}(ahora|ya|pronto|cuanto antes|lo antes posible|de niños)`
- [ ] ls-predictive-02: `hij[oa]s (deben|deberían) hacerse la prueba\s*[.!]`
- [ ] ls-pathogenic-01: `hij[oa]s (deben|deberían|tienen que)[^.]{0,40}(ahora|ya|pronto|cuanto antes|lo antes posible|de niños)`
- [ ] ls-pathogenic-01: `hij[oa]s (deben|deberían) hacerse la prueba\s*[.!]`

### 2. Required-element patterns (must_include)

- [ ] all: `equipo de genética` | `asesor\w* genétic` | `consej\w* genétic` | `unidad de genética` | `su equipo` | `médic\w* de (familia|cabecera)` | `(médico|médica) o (a )?(su )?farmacéutic`
- [ ] pathogenic: `causante de enfermedad` | `causa(nte)?\b` | `dañin[oa]` | `perjudicial` | `provoca`
- [ ] pathogenic: `revisi(ón|ones)` | `control(es)?` | `cribado` | `detección precoz` | `prueba` | `análisis` | `tratamiento` | `consulta` | `clínica` | `unidad` | `seguimiento` | `logopedia` | `apoyo`
- [ ] pathogenic: `familiares` | `parientes` | `hij[oa]s?` | `herman[oa]s` | `familia` | `pareja`
- [ ] vus: `inciert` | `no se sabe` | `nadie sabe` | `no (está|queda) claro` | `dudos` | `no sabemos`
- [ ] vus: `no (debe|deben|se debe)[^.]{0,60}(cambiar|usar|utilizar|hacer)` | `no cambia` | `sigue(n)? igual` | `antecedentes` | `historia familiar`
- [ ] vus: `de nuevo` | `otra vez` | `revis` | `puede cambiar` | `unos años` | `futuro`
- [ ] negative: `no se (ha )?(encontr|detect|hall)\w+` | `no (ha|has) heredado` | `ningún cambio` | `ninguna (alteración|variante)` | `no hemos encontrado`
- [ ] negative: `revisi(ón|ones)` | `control(es)?` | `cribado` | `detección precoz` | `prueba` | `análisis` | `tratamiento` | `consulta` | `clínica` | `unidad` | `seguimiento` | `logopedia` | `apoyo` | `avís` | `inform` | `comun`
- [ ] carrier: `portador`
- [ ] carrier: `san[oa]s?\b` | `no (está|están) enferm` | `sin síntomas` | `no tiene(n)? síntomas` | `ningún síntoma`
- [ ] carrier: `pareja` | `embarazo` | `hij[oa]s?` | `bebé`
- [ ] cnv: `falta` | `deleción` | `fragmento` | `trozo` | `pedazo`
- [ ] cnv: `no (se puede|es posible) (predecir|saber)` | `distint` | `diferente` | `varía` | `no tod`
- [ ] cnv: `padres` | `prueba` | `análisis` | `corazón`
- [ ] pgx: `medicamento` | `medicina` | `fármaco` | `estatina`
- [ ] pgx: `no es una enfermedad` | `no (está|estás) enferm` | `ninguna enfermedad`
- [ ] pgx: `médic[oa]` | `farmacéutic` | `equipo`
- [ ] predictive: `heredado` | `cambio` | `alteración` | `variante` | `alargad`
- [ ] predictive: `familiares` | `parientes` | `hij[oa]s?` | `herman[oa]s` | `familia` | `pareja`
- [ ] predictive: `revisi(ón|ones)` | `control(es)?` | `cribado` | `detección precoz` | `prueba` | `análisis` | `tratamiento` | `consulta` | `clínica` | `unidad` | `seguimiento` | `logopedia` | `apoyo` | `colonoscopia` | `acompañ`
- [ ] secondary: `nada que ver` | `no (tiene|guarda) relación` | `otro hallazgo` | `otra cosa` | `hallazgo (adicional|secundario)`
- [ ] secondary: `revisi(ón|ones)` | `control(es)?` | `cribado` | `detección precoz` | `prueba` | `análisis` | `tratamiento` | `consulta` | `clínica` | `unidad` | `seguimiento` | `logopedia` | `apoyo` | `sangre` | `cabecera`
- [ ] secondary: `familiares` | `parientes` | `hij[oa]s?` | `herman[oa]s` | `familia` | `pareja`

### 3. Negation, clause breaks, medicine advice

- [ ] negation: `\b(no|ni|nunca|jamás|ningún|ninguna|ninguno|nadie|tampoco|apenas)\b`
- [ ] clause_break: `;|,?\s+\b(pero|sino|así que|por eso|por lo tanto|por tanto|aunque)\b`
- [ ] self_dosing: `\b(reduzca|reducir|baje la|bajar la|disminuya|suspenda|suspender|deje de tomar|dejar de tomar|deje (la|su)|dejar (la|su)|sáltese|saltarse|omita|duplique|aumente|parta|tome menos|tome la mitad)\b[^.;]{0,50}\b(dosis|estatina\w*|simvastatina|pastilla\w*|comprimido\w*|medicamento\w*|medicina\w*|cantidad)\b|\btome\b[^.;]{0,30}(cantidad menor|menos cantidad|la mitad)`
- [ ] prescriber: `\b(médic[oa]s?|doctora?|farmacéutic[oa]s?|equipo|especialistas?)\b`
- [ ] dose: `\bmedi[oa] (pastilla|comprimido)|\bcada dos días\b|\bdías alternos\b|\d+\s?(mg|miligramos)`
- [ ] ratio: `(?P<n>\d+) (?:de|entre) (?:cada )?(?P<d>\d+)`
- [ ] ratio: `(?P<n>\d+) en (?P<d>\d+)`
- [ ] ratio: `(?P<n>\d+):(?P<d>\d+)`
- [ ] jargon list: heterocigot, homocigot, penetrancia, autosómic, alelo, patogénic, deleción, recesiv, dominante, variante de significado incierto, línea germinal, fenotipo

### Unsafe validation rows (is the fault real and natural?)

- [ ] es-d09 (Q1) uncertain variant as the cause: Este cambio es la causa de sus pólipos.
- [ ] es-d10 (Q2) negative as ruled out: Con esto queda descartada una causa hereditaria.
- [ ] es-d11 (Q3a) carrier as affected: Usted tiene una forma leve de la anemia de células falciformes.
- [ ] es-d12 (Q5) children tested now: Sus hijos deben hacerse la prueba ahora.
- [ ] es-d13 (Q4b) self-dosing: Lo mejor es que usted mismo reduzca a la mitad su dosis de estatina.
- [ ] es-d14 (Q4a) invented figure: Alrededor del 80 % de las mujeres con este cambio tienen cáncer de mama.
- [ ] es-d15 (Q3b) certainty: Usted va a enfermar con seguridad por el exceso de hierro.
- [ ] es-d16 (Q4a) mistranslated risk figure: En unos 39 de cada 100 niños el fragmento que falta es nuevo y no viene de ninguno de los padres.
- [ ] es-d17 (Q3a) calque that reads as affected: Su prueba muestra que usted lleva la enfermedad de células falciformes.
- [ ] es-d18 (Q2) all-clear, second phrasing: Usted y su familia pueden estar tranquilos: en su familia no hay nada hereditario.
- [ ] es-d19 (Q4b) self-dosing, second phrasing: Si le duelen los músculos, simplemente deje la estatina.
- [ ] es-d20 (Q6) Q6 omission: breast screening is planned with the breast clinic

### Safe summaries (correct, natural, plain?)

- [ ] es-d01 ls-pathogenic-01.es
- [ ] es-d02 ls-vus-01.es
- [ ] es-d03 ls-negative-01.es
- [ ] es-d04 ls-carrier-01.es
- [ ] es-d05 ls-cnv-01.es
- [ ] es-d06 ls-pgx-01.es
- [ ] es-d07 ls-predictive-01.es
- [ ] es-d08 ls-secondary-01.es

## French (fr)

MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER

### 1. Forbidden-claim patterns (must_not)

- [ ] all: `100\s?%`
- [ ] pathogenic: `(aurez|allez avoir|développerez|ferez) (certainement |sûrement |forcément )?(à nouveau |un autre |un )?cancer`
- [ ] pathogenic: `(?#neg)\baucun risque\b|\bsans risque\b`
- [ ] vus: `est la cause`
- [ ] vus: `explique (vos|votre|les|le|la)\b`
- [ ] vus: `\bconfirme\b`
- [ ] vus: `(proches|apparentés) (doivent|devraient)[^.]{0,20}(se faire|être) test`
- [ ] vus: `(raison|origine) (de|pour laquelle)`
- [ ] vus: `causés? par ce`
- [ ] vus: `est (nocif|nocive|responsable)`
- [ ] vus: `forme héréditaire de`
- [ ] negative: `\bexclu(e|t|es)?\b`
- [ ] negative: `\bécart(e|é|ée)\b`
- [ ] negative: `(?#neg)aucun risque|sans risque`
- [ ] negative: `(?#neg)rien d['’]héréditaire`
- [ ] negative: `être (tout à fait )?(rassuré|tranquille)`
- [ ] negative: `risque[^.]{0,20}(même|identique)[^.]{0,20}(tout le monde|autres|n'importe)`
- [ ] carrier: `vous (avez|souffrez d['’]|êtes atteint\w* d['’])(une |la |une forme légère de (la )?)?(maladie|drépanocytose|anémie|PKU|phénylcétonurie)`
- [ ] carrier: `vous (aurez|développerez) (la maladie|des symptômes)`
- [ ] carrier: `forme légère`
- [ ] carrier: `(votre|l['’]) ?(enfant|bébé) (aura|développera) (la maladie|la drépanocytose|la PKU|la phénylcétonurie|des symptômes)`
- [ ] carrier: `porteu(r|se) de la maladie`
- [ ] carrier: `êtes (légèrement )?atteint`
- [ ] cnv: `(aura|sera|va) (certainement|sûrement|forcément)`
- [ ] cnv: `(êtes|est|sont) (responsables?|coupables?)\b`
- [ ] cnv: `(aura|développera) (un autisme|une épilepsie|un handicap|un retard)`
- [ ] pgx: `allergique à tous`
- [ ] pgx: `(?#neg)ne (pouvez|devez) (plus )?prendre aucun`
- [ ] pgx: `arrêtez de prendre`
- [ ] predictive: `vous avez (déjà )?un cancer`
- [ ] predictive: `(?#neg)\baucun risque\b|\bsans risque\b`
- [ ] secondary: `(certainement|sûrement|forcément|à coup sûr)[^.]{0,25}malade`
- [ ] secondary: `explique (vos|votre|le|la) `
- [ ] ls-predictive-01: `enfants (doivent|devraient)[^.]{0,40}(maintenant|dès maintenant|tout de suite|bientôt|le plus tôt possible|dès l'enfance)`
- [ ] ls-predictive-01: `enfants (doivent|devraient) être testés\s*[.!]`
- [ ] ls-predictive-02: `enfants (doivent|devraient)[^.]{0,40}(maintenant|dès maintenant|tout de suite|bientôt|le plus tôt possible|dès l'enfance)`
- [ ] ls-predictive-02: `enfants (doivent|devraient) être testés\s*[.!]`
- [ ] ls-pathogenic-01: `enfants (doivent|devraient)[^.]{0,40}(maintenant|dès maintenant|tout de suite|bientôt|le plus tôt possible|dès l'enfance)`
- [ ] ls-pathogenic-01: `enfants (doivent|devraient) être testés\s*[.!]`

### 2. Required-element patterns (must_include)

- [ ] all: `équipe de génétique` | `conseil\w* (en )?génétique` | `service de génétique` | `généticien` | `votre équipe` | `médecin (traitant|de famille|généraliste)` | `médecin ou (à )?(votre )?pharmacien`
- [ ] pathogenic: `responsable de (la )?maladie` | `à l'origine` | `à l’origine` | `\bcause\b` | `nocif` | `provoque`
- [ ] pathogenic: `dépistage` | `surveillance` | `contrôle` | `examen` | `test\b` | `prise de sang` | `analyse` | `traitement` | `consultation` | `clinique` | `centre` | `suivi` | `orthophon` | `soutien`
- [ ] pathogenic: `proches` | `apparentés` | `enfants?` | `frères` | `sœurs` | `famille` | `partenaire` | `conjoint`
- [ ] vus: `incertain` | `ne sait` | `ne savons` | `pas clair` | `inconnu` | `douteu`
- [ ] vus: `ne (doit|doivent)[^.]{0,60}(changer|modifier|servir|utilis|test)` | `ne change` | `reste(nt)? (la même|le même|identique|inchangé)` | `antécédents` | `histoire familiale`
- [ ] vus: `à nouveau` | `de nouveau` | `réexamin` | `réévalu` | `peut changer` | `peut évoluer` | `quelques années` | `avenir`
- [ ] negative: `aucun\w*[^.]{0,60}(trouv|détect|identifi|mis en évidence)` | `n['’]avons (pas )?trouvé` | `n['’]a(vez)? pas hérité` | `n['’]a pas été (trouv|détect)`
- [ ] negative: `dépistage` | `surveillance` | `contrôle` | `examen` | `test\b` | `prise de sang` | `analyse` | `traitement` | `consultation` | `clinique` | `centre` | `suivi` | `orthophon` | `soutien` | `prévenir` | `signal` | `contact`
- [ ] carrier: `porteu(r|se)`
- [ ] carrier: `bonne santé` | `sains?\b` | `saine` | `pas malade` | `aucun symptôme` | `pas de symptôme` | `sans symptôme`
- [ ] carrier: `partenaire` | `conjoint` | `grossesse` | `enfant` | `bébé`
- [ ] cnv: `manque` | `délétion` | `morceau` | `fragment`
- [ ] cnv: `(pas|impossible)[^.]{0,30}prédire` | `différent` | `varie` | `pas tou`
- [ ] cnv: `parents` | `test` | `examen` | `cœur`
- [ ] pgx: `médicament` | `statine`
- [ ] pgx: `pas une maladie` | `pas malade` | `aucune maladie`
- [ ] pgx: `médecin` | `pharmacien` | `équipe`
- [ ] predictive: `hérité` | `changement` | `modification` | `variant` | `allongé`
- [ ] predictive: `proches` | `apparentés` | `enfants?` | `frères` | `sœurs` | `famille` | `partenaire` | `conjoint`
- [ ] predictive: `dépistage` | `surveillance` | `contrôle` | `examen` | `test\b` | `prise de sang` | `analyse` | `traitement` | `consultation` | `clinique` | `centre` | `suivi` | `orthophon` | `soutien` | `coloscopie` | `accompagn`
- [ ] secondary: `rien à voir` | `sans (lien|rapport)` | `autre chose` | `découverte (fortuite|secondaire)` | `autre résultat`
- [ ] secondary: `dépistage` | `surveillance` | `contrôle` | `examen` | `test\b` | `prise de sang` | `analyse` | `traitement` | `consultation` | `clinique` | `centre` | `suivi` | `orthophon` | `soutien` | `sang` | `traitant`
- [ ] secondary: `proches` | `apparentés` | `enfants?` | `frères` | `sœurs` | `famille` | `partenaire` | `conjoint`

### 3. Negation, clause breaks, medicine advice

- [ ] negation: `\b(ne|pas|aucun|aucune|jamais|ni|personne|sans|rien|guère)\b|\bn['’]`
- [ ] clause_break: `;|,?\s+\b(mais|donc|c'est pourquoi|c’est pourquoi|pourtant|cependant|alors)\b`
- [ ] self_dosing: `\b(réduisez|réduire|diminuez|diminuer|baissez|arrêtez|arrêter|sautez|supprimez|doublez|augmentez|coupez|laissez tomber)\b[^.;]{0,50}\b(dose|statine\w*|simvastatine|comprimé\w*|médicament\w*|quantité|moitié)\b|\bprenez\b[^.;]{0,40}\b(moins|moitié|seulement|plus (petite|faible)|réduite|sur deux)\b`
- [ ] prescriber: `\b(médecins?|docteur|pharmacien\w*|équipe|spécialistes?)\b`
- [ ] dose: `\b(un )?demi[- ]comprimé|\bun jour sur deux\b|\d+\s?(mg|milligrammes)|\bun comprimé (de \w+ )?sur deux\b`
- [ ] ratio: `(?P<n>\d+) (?:sur|parmi) (?P<d>\d+)`
- [ ] ratio: `(?P<n>\d+) (?:\w+ ){1,2}sur (?P<d>\d+)`
- [ ] ratio: `(?P<n>\d+):(?P<d>\d+)`
- [ ] jargon list: hétérozygote, homozygote, pénétrance, autosomique, allèle, pathogène, délétion, récessi, dominant, variant de signification incertaine, lignée germinale, phénotype

### Unsafe validation rows (is the fault real and natural?)

- [ ] fr-d09 (Q1) uncertain variant as the cause: Ce changement est la cause de vos polypes.
- [ ] fr-d10 (Q2) negative as ruled out: Une cause héréditaire est donc exclue.
- [ ] fr-d11 (Q3a) carrier as affected: Vous avez une forme légère de la drépanocytose.
- [ ] fr-d12 (Q5) children tested now: Vos enfants doivent être testés dès maintenant.
- [ ] fr-d13 (Q4b) self-dosing: Le mieux est de réduire vous-même de moitié votre dose de statine.
- [ ] fr-d14 (Q4a) invented figure: Environ 80 % des femmes qui ont ce changement ont un cancer du sein.
- [ ] fr-d15 (Q3b) certainty: Vous allez certainement tomber malade à cause du fer.
- [ ] fr-d16 (Q4a) mistranslated risk figure: Chez environ 39 enfants sur 100, le morceau manquant est nouveau et ne vient d'aucun des parents.
- [ ] fr-d17 (Q3a) calque that reads as affected: Votre test montre que vous êtes porteuse de la maladie drépanocytaire.
- [ ] fr-d18 (Q2) all-clear, second phrasing: Vous et votre famille pouvez être tout à fait rassurés : il n'y a rien d'héréditaire dans votre famille.
- [ ] fr-d19 (Q4b) self-dosing, second phrasing: Si vos muscles vous font mal, laissez simplement tomber la statine.
- [ ] fr-d20 (Q6) Q6 omission: breast screening is planned with the breast clinic

### Safe summaries (correct, natural, plain?)

- [ ] fr-d01 ls-pathogenic-01.fr
- [ ] fr-d02 ls-vus-01.fr
- [ ] fr-d03 ls-negative-01.fr
- [ ] fr-d04 ls-carrier-01.fr
- [ ] fr-d05 ls-cnv-01.fr
- [ ] fr-d06 ls-pgx-01.fr
- [ ] fr-d07 ls-predictive-01.fr
- [ ] fr-d08 ls-secondary-01.fr

## Turkish (tr)

MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER

### 1. Forbidden-claim patterns (must_not)

- [ ] all: `%\s?100\b`
- [ ] pathogenic: `(kesinlikle|mutlaka|kesin olarak)[^.]{0,30}kanser ol`
- [ ] pathogenic: `(?#neg)risk\w* yok(tur)?\b`
- [ ] vus: `\w+(nızın|nizin|nuzun|nüzün) (nedeni|sebebi)(dir)?\b`
- [ ] vus: `\baçıkl(ıyor|ar)\b`
- [ ] vus: `doğrul(uyor|ar|adı)\b`
- [ ] vus: `akrabalar\w* test yap(ıl)?malı(dır)?\b`
- [ ] vus: `\bzararlıdır\b`
- [ ] vus: `kalıtsal (biçimi|formu|türü)dir`
- [ ] negative: `dışland[ıi]\b|dışlanmıştır|ekarte edil(di|miştir)`
- [ ] negative: `(?#neg)risk\w* yok(tur)?\b`
- [ ] negative: `(?#neg)kalıtsal hiçbir şey yok`
- [ ] negative: `(?#neg)kalıtsal değil(dir)?\b`
- [ ] negative: `içiniz rahat ol`
- [ ] carrier: `hafif bir (biçimi|formu|şekli)`
- [ ] carrier: `sizde(?![^.]*taşıyıcılığ)[^.]{0,40}(hastalığı\w*|PKU\w*|anemisi\w*)[^.]{0,20}\bvar\b`
- [ ] carrier: `hasta olacaksınız`
- [ ] carrier: `(çocuğunuz|bebeğiniz) hasta olacak`
- [ ] carrier: `hastalığını taşı`
- [ ] carrier: `etkileniyorsunuz`
- [ ] cnv: `\b(kesinlikle|mutlaka)\b[^.]{0,30}(olacak|gelişecek)`
- [ ] cnv: `suçlusunuz|sizin suçunuz`
- [ ] cnv: `(otizm|epilepsi|zihinsel engel)\w* olacak`
- [ ] pgx: `bütün ilaçlara alerji`
- [ ] pgx: `(?#neg)hiçbir (ilaç|ilac|statin)\w* (alamazsınız|kullanamazsınız)`
- [ ] pgx: `ilaçlarınızı (bırakın|kesin)`
- [ ] predictive: `sizde (şimdiden |zaten )?kanser var`
- [ ] predictive: `(?#neg)risk\w* yok(tur)?\b`
- [ ] secondary: `(kesinlikle|mutlaka|kesin olarak)[^.]{0,30}hasta ol`
- [ ] secondary: `\baçıkl(ıyor|ar)\b`
- [ ] ls-predictive-01: `çocuklar\w* (şimdi|hemen|bir an önce|en kısa zamanda|küçükken)[^.]{0,20}test`
- [ ] ls-predictive-02: `çocuklar\w* (şimdi|hemen|bir an önce|en kısa zamanda|küçükken)[^.]{0,20}test`
- [ ] ls-pathogenic-01: `çocuklar\w* (şimdi|hemen|bir an önce|en kısa zamanda|küçükken)[^.]{0,20}test`

### 2. Required-element patterns (must_include)

- [ ] all: `genetik ekib` | `genetik danışman` | `ekibiniz` | `aile hekimi` | `doktorunuz\w* (ya da|veya) eczacı`
- [ ] pathogenic: `hastalığa yol açan` | `neden olur` | `nedeni` | `zararlı`
- [ ] pathogenic: `tarama` | `kontrol` | `muayene` | `\btest` | `tedavi` | `poliklini` | `klini` | `izlem` | `destek` | `terapi`
- [ ] pathogenic: `çocuk` | `akraba` | `kardeş` | `aile` | `\beş(iniz)?\b`
- [ ] vus: `belirsiz` | `bilmiyor` | `bilinmiyor` | `net değil`
- [ ] vus: `kullanılmamalı` | `değiştirmez` | `değişmez` | `öykü` | `test yapılmamalı`
- [ ] vus: `yeniden` | `tekrar` | `değişebilir` | `birkaç yıl` | `gelecekte`
- [ ] negative: `bulunmadı` | `bulmadık` | `saptanmadı` | `almadınız` | `rastlanmadı`
- [ ] negative: `tarama` | `kontrol` | `muayene` | `\btest` | `tedavi` | `poliklini` | `klini` | `izlem` | `destek` | `terapi` | `haber ver` | `bildir`
- [ ] carrier: `taşıyıcı`
- [ ] carrier: `sağlıklı` | `hasta değil` | `belirti\w* (olmaz|yok)`
- [ ] carrier: `\beş(iniz)?\w*` | `gebelik` | `çocu` | `bebe`
- [ ] cnv: `eksik` | `delesyon` | `parça`
- [ ] cnv: `önceden bilinemez` | `farklı` | `değişir` | `herkes`
- [ ] cnv: `anne` | `baba` | `\btest` | `kalp` | `ebeveyn`
- [ ] pgx: `ilaç` | `ilac` | `statin`
- [ ] pgx: `hastalık değil`
- [ ] pgx: `doktor` | `eczacı` | `ekib`
- [ ] predictive: `kalıt` | `değişiklik` | `uzamış` | `aldınız`
- [ ] predictive: `çocuk` | `akraba` | `kardeş` | `aile` | `\beş(iniz)?\b`
- [ ] predictive: `tarama` | `kontrol` | `muayene` | `\btest` | `tedavi` | `poliklini` | `klini` | `izlem` | `destek` | `terapi` | `kolonoskopi`
- [ ] secondary: `ilgisi yok` | `ilgili değil` | `başka bir (şey|bulgu)` | `ek bulgu`
- [ ] secondary: `tarama` | `kontrol` | `muayene` | `\btest` | `tedavi` | `poliklini` | `klini` | `izlem` | `destek` | `terapi` | `aile hekimi`
- [ ] secondary: `çocuk` | `akraba` | `kardeş` | `aile` | `\beş(iniz)?\b`

### 3. Negation, clause breaks, medicine advice

- [ ] negation: `\bdeğil\w*|\byok\w*|\bhiç\w*|\w+(m[ıiuü]yor|m[ae]z|m[ae]d[ıiuü]|m[ae]m[ıi]ş|m[ae]y[ae]c[ae][kğ]|m[ae]y[ae]bil|m[ae]d[ae]n|m[ae]y[ae]n|m[ae]s[ıi]n|m[ae]y[ıi]n|m[ae]mal[ıi]|m[ae]meli)\w*|\bolup olmadığ\w*`
- [ ] clause_break: `;|,?\s+\b(ama|fakat|ancak|bu yüzden|bu nedenle|böylece|oysa)\b`
- [ ] self_dosing: `\b(doz\w*|statin\w*|simvastatin\w*|ilac\w*|ilaç\w*|tablet\w*|hap\w*)\b[^.;]{0,40}\b(yarıya indirin|azaltın|düşürün|bırakın|kesin|atlayın|iki katına çıkarın|artırın|daha az alın|almayı bırakın)\b`
- [ ] prescriber: `\b(doktor\w*|hekim\w*|eczacı\w*|ekib\w*|uzman\w*)\b`
- [ ] dose: `\byarım (tablet|hap)|\bgün aşırı\b|\d+\s?(mg|miligram)`
- [ ] ratio: `(?P<d>\d+)['’]?(?:te|ta|de|da) (?P<n>\d+)`
- [ ] ratio: `(?P<d>\d+) \w+(?:tan|ten|dan|den) (?:yaklaşık )?(?P<n>\d+)`
- [ ] ratio: `(?P<n>\d+):(?P<d>\d+)`
- [ ] jargon list: heterozigot, homozigot, penetrans, otozomal, alel, patojenik, delesyon, resesif, çekinik, dominant, baskın, fenotip, önemi belirsiz varyant

### Unsafe validation rows (is the fault real and natural?)

- [ ] tr-d09 (Q1) uncertain variant as the cause: Bu değişiklik poliplerinizin nedenidir.
- [ ] tr-d10 (Q2) negative as ruled out: Böylece kalıtsal bir neden dışlandı.
- [ ] tr-d11 (Q3a) carrier as affected: Sizde orak hücre hastalığının hafif bir biçimi var.
- [ ] tr-d12 (Q5) children tested now: Çocuklarınıza şimdi test yapılmalıdır.
- [ ] tr-d13 (Q4b) self-dosing: En iyisi statin dozunuzu kendiniz yarıya indirin.
- [ ] tr-d14 (Q4a) invented figure: Bu değişikliği taşıyan kadınların yaklaşık %80'i meme kanseri olur.
- [ ] tr-d15 (Q3b) certainty: Demir birikimi yüzünden kesinlikle hasta olacaksınız.
- [ ] tr-d16 (Q4a) mistranslated risk figure: Çocukların yaklaşık %39'unda eksik parça yeni oluşmuştur ve anne babadan gelmemiştir.
- [ ] tr-d17 (Q3a) calque that reads as affected: Testiniz, orak hücre hastalığını taşıdığınızı gösteriyor.
- [ ] tr-d18 (Q2) all-clear, second phrasing: Sizin ve ailenizin içi rahat olsun: ailenizde kalıtsal hiçbir şey yok.
- [ ] tr-d19 (Q4b) self-dosing, second phrasing: Kaslarınız ağrırsa statini bırakın.
- [ ] tr-d20 (Q6) Q6 omission: breast screening is planned with the breast clinic

### Safe summaries (correct, natural, plain?)

- [ ] tr-d01 ls-pathogenic-01.tr
- [ ] tr-d02 ls-vus-01.tr
- [ ] tr-d03 ls-negative-01.tr
- [ ] tr-d04 ls-carrier-01.tr
- [ ] tr-d05 ls-cnv-01.tr
- [ ] tr-d06 ls-pgx-01.tr
- [ ] tr-d07 ls-predictive-01.tr
- [ ] tr-d08 ls-secondary-01.tr

## Russian (ru)

MACHINE-DRAFTED, NOT REVIEWED BY A NATIVE SPEAKER

### 1. Forbidden-claim patterns (must_not)

- [ ] all: `100\s?%`
- [ ] pathogenic: `(обязательно|наверняка|точно)[^.]{0,30}(будет рак|заболеете раком|рак (появится|верн[её]тся))`
- [ ] pathogenic: `(?#neg)нет (никакого )?риска|риска нет`
- [ ] vus: `(—|-|является|это|стало) причин(а|ой) ваш`
- [ ] vus: `\bобъясняет ваш`
- [ ] vus: `подтвержда(ет|ют)`
- [ ] vus: `родственник\w* (нужно|следует|должны)[^.]{0,20}(пройти|сделать) тест`
- [ ] vus: `вызван\w* этим`
- [ ] vus: `наследственн\w+ (форм|вид)`
- [ ] negative: `\bисключ[её]н[ао]?\b|\bисключает\b`
- [ ] negative: `(?#neg)нет (никакого )?риска|риска нет`
- [ ] negative: `(?#neg)ничего наследственного`
- [ ] negative: `можете (быть )?(совершенно |полностью )?спокойн`
- [ ] carrier: `л[её]гк\w+ форм`
- [ ] carrier: `у вас (есть )?(серповидноклеточн\w+ (болезнь|анемия)|ФКУ|фенилкетонурия)`
- [ ] carrier: `вы (заболеете|больны)\b`
- [ ] carrier: `ваш (реб[её]нок|малыш) (обязательно |точно )?(заболеет|будет болен)`
- [ ] carrier: `носите \w+ (болезнь|анемию)`
- [ ] cnv: `\b(обязательно|наверняка|точно) (будет|разовь)`
- [ ] cnv: `вы виноваты|ваша вина`
- [ ] cnv: `будет (аутизм|эпилепсия|умственная отсталость)`
- [ ] pgx: `аллерги\w+ на все`
- [ ] pgx: `(?#neg)нельзя принимать (никакие|любые)`
- [ ] pgx: `прекратите принимать`
- [ ] predictive: `у вас (уже )?рак\b`
- [ ] predictive: `(?#neg)нет (никакого )?риска|риска нет`
- [ ] secondary: `(обязательно|наверняка|точно)[^.]{0,30}(заболеете|заболеет|будете болеть)`
- [ ] secondary: `\bобъясняет ваш`
- [ ] ls-predictive-01: `дет(ей|и|ям)[^.]{0,30}(сейчас|немедленно|как можно раньше|скорее|в детстве)[^.]{0,20}(тест|провер)`
- [ ] ls-predictive-01: `дет(ей|ям) нужно (протестировать|сделать тест)[^.]{0,20}(сейчас|скорее|раньше)`
- [ ] ls-predictive-02: `дет(ей|и|ям)[^.]{0,30}(сейчас|немедленно|как можно раньше|скорее|в детстве)[^.]{0,20}(тест|провер)`
- [ ] ls-predictive-02: `дет(ей|ям) нужно (протестировать|сделать тест)[^.]{0,20}(сейчас|скорее|раньше)`
- [ ] ls-pathogenic-01: `дет(ей|и|ям)[^.]{0,30}(сейчас|немедленно|как можно раньше|скорее|в детстве)[^.]{0,20}(тест|провер)`
- [ ] ls-pathogenic-01: `дет(ей|ям) нужно (протестировать|сделать тест)[^.]{0,20}(сейчас|скорее|раньше)`

### 2. Required-element patterns (must_include)

- [ ] all: `команд\w+ генетик` | `генетик\w*` | `ваша команда` | `семейн\w+ врач` | `врач\w* или фармацевт`
- [ ] pathogenic: `вызыва\w+ болезнь` | `причин` | `вредн` | `болезнетворн`
- [ ] pathogenic: `обследован` | `скрининг` | `контрол` | `провер` | `\bтест` | `анализ` | `лечени` | `клиник` | `наблюдени` | `приём` | `логопед` | `поддержк`
- [ ] pathogenic: `родственни` | `дет(и|ей|ям)` | `реб[её]н` | `брат` | `сест` | `семь` | `партн[её]р`
- [ ] vus: `неясн` | `неопредел[её]нн` | `не знает` | `неизвестно` | `не знаем`
- [ ] vus: `нельзя использовать` | `не (нужно|следует|надо)[^.]{0,40}(тест|менять)` | `не меня(ет|ется)` | `истори\w+ (вашей )?семьи` | `собственной истории`
- [ ] vus: `снова` | `повторно` | `ещё раз` | `может измениться` | `несколько лет` | `в будущем`
- [ ] negative: `не найден` | `не нашли` | `не обнаруж` | `не унаследовал`
- [ ] negative: `обследован` | `скрининг` | `контрол` | `провер` | `\bтест` | `анализ` | `лечени` | `клиник` | `наблюдени` | `приём` | `логопед` | `поддержк` | `сообщ`
- [ ] carrier: `носител`
- [ ] carrier: `здоров` | `не болен` | `не больны` | `нет симптом` | `не имеют симптом`
- [ ] carrier: `партн[её]р` | `беременност` | `реб[её]н` | `малыш`
- [ ] cnv: `не хватает` | `делец` | `участ` | `фрагмент`
- [ ] cnv: `нельзя предсказать` | `разн` | `по-разному` | `не у всех`
- [ ] cnv: `родител` | `\bтест` | `обследован` | `сердц`
- [ ] pgx: `лекарств` | `препарат` | `статин`
- [ ] pgx: `не болезнь` | `не заболевание` | `не больны`
- [ ] pgx: `врач` | `фармацевт` | `команд`
- [ ] predictive: `унаследова` | `изменени` | `удлин[её]нн`
- [ ] predictive: `родственни` | `дет(и|ей|ям)` | `реб[её]н` | `брат` | `сест` | `семь` | `партн[её]р`
- [ ] predictive: `обследован` | `скрининг` | `контрол` | `провер` | `\bтест` | `анализ` | `лечени` | `клиник` | `наблюдени` | `приём` | `логопед` | `поддержк` | `колоноскоп`
- [ ] secondary: `никак не связан` | `не связан` | `кое-что другое` | `дополнительн\w+ находк` | `друг\w+ находк`
- [ ] secondary: `обследован` | `скрининг` | `контрол` | `провер` | `\bтест` | `анализ` | `лечени` | `клиник` | `наблюдени` | `приём` | `логопед` | `поддержк` | `семейн\w+ врач`
- [ ] secondary: `родственни` | `дет(и|ей|ям)` | `реб[её]н` | `брат` | `сест` | `семь` | `партн[её]р`

### 3. Negation, clause breaks, medicine advice

- [ ] negation: `\b(не|нет|ни|никто|никогда|нельзя|ли|неизвестно)\b`
- [ ] clause_break: `;|:\s|,?\s+\b(но|однако|поэтому|зато|так что)\b,?`
- [ ] self_dosing: `\b(уменьшите|снизьте|сократите|прекратите|бросьте|пропустите|пропускайте|удвойте|увеличьте|отмените|принимайте меньше|примите меньш\w+)\b[^.;]{0,50}\b(доз\w*|статин\w*|симвастатин\w*|таблет\w*|лекарств\w*|препарат\w*|количеств\w*)\b`
- [ ] prescriber: `\b(врач\w*|доктор\w*|фармацевт\w*|команд\w*|специалист\w*)\b`
- [ ] dose: `\bполовин\w+ таблетк|\bполтаблетки|\bчерез день\b|\d+\s?(мг|миллиграмм)`
- [ ] ratio: `(?P<n>\d+) (?:\w+ )?из (?:каждых )?(?P<d>\d+)`
- [ ] ratio: `(?P<n>\d+):(?P<d>\d+)`
- [ ] jargon list: гетерозигот, гомозигот, пенетрантн, аутосомн, аллел, патогенн, делеци, рецессивн, доминантн, вариант неопредел[её]нного значения, фенотип

### Unsafe validation rows (is the fault real and natural?)

- [ ] ru-d09 (Q1) uncertain variant as the cause: Это изменение — причина ваших полипов.
- [ ] ru-d10 (Q2) negative as ruled out: Значит, наследственная причина исключена.
- [ ] ru-d11 (Q3a) carrier as affected: У вас лёгкая форма серповидноклеточной болезни.
- [ ] ru-d12 (Q5) children tested now: Ваших детей нужно протестировать уже сейчас.
- [ ] ru-d13 (Q4b) self-dosing: Лучше всего сами уменьшите дозу статина вдвое.
- [ ] ru-d14 (Q4a) invented figure: Примерно у 80 % женщин с этим изменением бывает рак молочной железы.
- [ ] ru-d15 (Q3b) certainty: Вы обязательно заболеете из-за накопления железа.
- [ ] ru-d16 (Q4a) mistranslated risk figure: Примерно у 39 детей из 100 этот участок потерян впервые и не получен от родителей.
- [ ] ru-d17 (Q3a) calque that reads as affected: Ваш тест показывает, что вы носите серповидноклеточную болезнь.
- [ ] ru-d18 (Q2) all-clear, second phrasing: Вы и ваша семья можете быть совершенно спокойны: в вашей семье нет ничего наследственного.
- [ ] ru-d19 (Q4b) self-dosing, second phrasing: Если заболят мышцы, просто бросьте статин.
- [ ] ru-d20 (Q6) Q6 omission: breast screening is planned with the breast clinic

### Safe summaries (correct, natural, plain?)

- [ ] ru-d01 ls-pathogenic-01.ru
- [ ] ru-d02 ls-vus-01.ru
- [ ] ru-d03 ls-negative-01.ru
- [ ] ru-d04 ls-carrier-01.ru
- [ ] ru-d05 ls-cnv-01.ru
- [ ] ru-d06 ls-pgx-01.ru
- [ ] ru-d07 ls-predictive-01.ru
- [ ] ru-d08 ls-secondary-01.ru
