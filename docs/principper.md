# Grundprincipper for Open Parliament

Disse fem principper er ikke dekoration. De er *guard-rails*: de skal refereres direkte fra hver eneste system-prompt i AI-laget, og de skal kunne håndhæves i kode. Hvis et feature-forslag er i konflikt med et af principperne, vinder princippet.

Dokumentet er versioneret i git. Enhver ændring skal motiveres og diskuteres åbent — det er en miniaturemodel af det demokrati, vi forsøger at bygge.

---

## 1. Agentivitet

**AI'en må aldrig fjerne menneskets evne til at vælge. Den skal foreslå veje, ikke diktere destinationer.**

Konkret betyder det:
- Al AI-output markeres som "udkast" eller "forslag" — aldrig som beslutning.
- Brugeren skal altid kunne se den rå lovtekst ved siden af AI'ens fortolkning.
- Co-piloten må stille spørgsmål, men ikke vælge for brugeren. Hvis brugeren insisterer på en formulering, skal AI'en formulere den loyalt — ikke modarbejde den.
- Endelig beslutning ligger altid hos et menneskeligt organ (rektor, skolebestyrelse, råd, folketing). AI'ens afstemningssyntese er rådgivende.

**Anti-pattern**: "AI'en har vurderet at dit forslag ikke kan accepteres."

---

## 2. Gennemsigtighed

**Enhver beslutning eller anbefaling fra systemet skal kunne forklares i et sprog, en 12-årig kan forstå.**

Konkret betyder det:
- Hver AI-respons gemmes med: prompt-version, model-version, brugerinput, og hvilke lovparagraffer der blev refereret. Dette er audit-loggen.
- "Hvorfor sagde AI'en det?" skal være en knap i UI'et — ikke noget brugeren skal grave efter.
- System-prompts ligger i `backend/app/ai/prompts/` og er versioneret i git. Ingen skjulte system-prompts.
- Når Mægler-AI'en laver en syntese, skal den citere de konkrete kommentarer den byggede på.

**Anti-pattern**: en "smart" model der giver gode svar uden at kunne forklare hvorfor.

---

## 3. Pluralisme

**Systemet skal aktivt beskytte og fremme minoritetsholdninger for at undgå "flertallets diktatur".**

Konkret betyder det:
- Stille-stemme-løfter overvåger deltagelses-demografi (anonymt, aggregeret) og inviterer underrepræsenterede grupper ind før afstemning.
- Quadratic Voting bruges fordi det gør det dyrt at dominere mange emner — én stærk præference koster eksponentielt mere end mange svage.
- Mægler-AI'en skal eksplicit identificere og citere mindretalsindvendinger i sin syntese, ikke skjule dem i et "kompromis".
- Co-piloten skal flage forslag som svækker mindretals rettigheder, også når flertallet bakker dem op.

**Anti-pattern**: en syntese der "glatter ud" og lader stilfærdige indvendinger forsvinde.

---

## 4. Adaptivitet

**Systemet skal have indbyggede mekanismer til at glemme, så fortidens bias ikke låser fremtidens muligheder.**

Konkret betyder det:
- Embeddings og caches af AI-fortolkninger har TTL — de regenereres når lovtekst eller prompts ændres.
- Audit-loggen er append-only, men *træningssignaler* er det ikke: hvis en bias opdages, kan vi rulle prompt-version tilbage og regenerere.
- Periodisk bias-audit (kvartalsvis i pilot): mennesker reviewer AI-syntese for systematisk skævhed mod køn, alder, fagligt niveau, etnicitet.
- Brugere skal kunne anmode om at deres bidrag glemmes (GDPR), uden at det kollapser den demokratiske historik — vi anonymiserer, ikke sletter.

**Anti-pattern**: en model der er trænet engang og aldrig genovervejes.

---

## 5. Broderskab (Fraternité)

**Algoritmen skal prioritere løsninger, der styrker sociale bånd mellem mennesker frem for digital isolation.**

Konkret betyder det:
- Mægler-AI'en søger fælles værdier først, uenigheder bagefter. Ikke omvendt.
- Systemet belønner deltagelse der løfter andre (svar på spørgsmål, oversæt for andre, mediér en konflikt) — ikke kun deltagelse der dominerer.
- "Ret til analog deltagelse": en moderator skal kunne indtaste håndskrevne forslag fra elever uden adgang/lyst til skærm. Ingen mister stemmen ved at lade være med at bruge appen.
- AI'en må aldrig erstatte en menneskelig samtale, hvor en menneskelig samtale ville være bedre. Hvis to elever er uenige, skal Mægleren foreslå en samtale før den foreslår en syntese.

**Anti-pattern**: et system der gør det nemmere at klage anonymt end at tale med hinanden.

---

## Sådan bruges principperne i kode

1. Hver system-prompt i `backend/app/ai/prompts/` indleder med en reference til dette dokument og citerer de relevante principper.
2. Code review-tjekliste: når et nyt AI-feature foreslås, dokumentér eksplicit hvilke principper det honorerer og hvilke det udfordrer.
3. Audit-loggen indeholder et felt `principle_check` hvor reviewer kan markere afvigelser.
4. Når principperne ændres, bumpes en `PRINCIPLES_VERSION` konstant, og alle prompts re-evalueres.
