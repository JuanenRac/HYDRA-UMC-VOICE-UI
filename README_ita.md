<!-- =============================================================================
HYDRA-UMC-VOICE-UI - Local speech-to-action front end
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-VOICE-UI banner" width="100%">
</p>

# 🎙️ HYDRA-UMC-VOICE-UI

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | 🇮🇹 <b>Italiano</b> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🔊 Pipeline Speech-to-Action locale accelerata dall'hardware

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/STT-Whisper%20Local-FF6F00.svg" alt="STT">
  <img src="https://img.shields.io/badge/Platform-Hailo--10-green.svg" alt="Platform">
  <img src="https://img.shields.io/badge/Tests-633%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Stato di sicurezza (safety e security):** questo ecosistema non è un sistema di sicurezza certificato. Non esiste ancora un percorso E-STOP hardware, né limiti o interblocchi imposti dal firmware; i comandi di movimento hanno mosso macchine reali solo su una stampante 3D e una macchina pick and place (non su una CNC né su un laser), e nessun arresto qui è una funzione di sicurezza; le immagini firmware sono controllate con CRC-32 e una firma Ed25519, e una compilazione di rilascio rifiuta le chiavi di sviluppo pubblicate (i bootloader di URTC dietro il relè non usano più una chiave condivisa: la scheda principale verifica un record Ed25519 rispetto a una tabella di chiavi pubbliche, e una scheda di espansione installa un'immagine solo se la scheda principale le ha confermato proprio quell'immagine); TLS e TLS reciproco sono opzionali e disattivati per impostazione predefinita; nessuna scheda propria è stata ancora assemblata o provata. Leggi la [base di sicurezza](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) e il [modello delle minacce](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) prima di fidarti di qualsiasi affermazione qui per la sicurezza di una persona.

---

## 📋 In breve

| | |
|---|---|
| Versione | `0.3.0` |
| Maturità | Funzionale |
| Test | 633 (`python -m pytest -q tests`) |
| Tecnologia | Python / Rule-based intent parser / Energy-gate VAD |
| Destinazione | Il Raspberry Pi CM5 di una cella HYDRA-UMC |
| Su hardware reale | Solo simulato: provato con emulatori, test double o simulatori; per questa versione non risulta alcuna esecuzione su hardware reale |

**Vai a:** [Panoramica](#-panoramica) · [Architettura](#-architettura) · [Avvio rapido](#-avvio-rapido) · [Test](#-test) · [Struttura del repository](#-struttura-del-repository) · [Progetti correlati](#-progetti-correlati)

## 🚦 Stato del progetto

Ogni riga è una parte di questo repository e il semaforo dice a che punto è oggi. È scritta in base a ciò che il repository può mostrare (test, compilazioni, esecuzioni), non a ciò che è previsto.

🟢 Fatto e verificato · 🟡 Funziona, con limiti noti · 🟠 Fatto a metà o non ancora verificato · 🔴 Non fatto o non funzionante

| Area | Stato | Cosa significa qui |
|---|---|---|
| Software | 🟡 | Funziona per il suo scopo principale; la verifica di onestà di questo README elenca ciò che manca ancora |
| Test | 🟢 | 633 test automatici, eseguiti a ogni modifica |
| Hardware reale | 🟠 | Solo simulato: provato con emulatori, test double o simulatori; per questa versione non risulta alcuna esecuzione su hardware reale |
| Interfaccia e protocolli | 🟡 | Le rotte o i messaggi offerti sono documentati e provati con un client; non tutti i client li hanno ancora usati |
| Integrazione | 🟠 | I suoi messaggi e le sue rotte sono verificati rispetto ai contratti condivisi dell'SDK; non ha ancora funzionato insieme all'apparecchiatura reale |
| Sicurezza | 🟡 | Il controllo degli accessi, i limiti d'ingresso o le firme sono implementati e provati su un computer; nessuno al di fuori del progetto li ha rivisti |
| Distribuzione | 🟡 | Installato come servizio sul banco prova CM5 con il suo installatore e la sua unità; riavviato a ogni aggiornamento |
| Esercizio | 🟡 | Espone /metrics nel formato testo di Prometheus con un riepilogo dello stato; non è ancora collegato a un pannello di monitoraggio |
| Aggiornamenti | 🟡 | Si aggiorna con HYDRA-UMC-UPDATER (treni firmati, copie di sicurezza e ripristino provati su un computer) |
| Voce | 🟠 | I comandi sono compresi in otto lingue e tutta la catena è provata con audio sintetico; non è stato provato alcun microfono né motore vocale |
| Documentazione | 🟢 | README in otto lingue, verificato rispetto al manifesto a ogni modifica |

## 🎯 Panoramica

**HYDRA-UMC-VOICE-UI** è lo strato di interazione vocale locale per l'ecosistema HYDRA-UMC. Fornisce una pipeline STT (Speech-to-Text) e TTS (Text-to-Speech) ad alte prestazioni accelerata dalla NPU Hailo-10.

Consente agli operatori di controllare le missioni robotiche, interrogare lo stato del sistema e ricevere feedback audio senza alcuna connettività cloud, garantendo la massima privacy e latenza zero.

### Caratteristiche principali:
* 🎧 **Front-end audio (v0):** Caricamento WAV reale, solo stdlib, e rilevamento dell'attività vocale tramite soglia di energia. *(implementato come vera primitiva di elaborazione del segnale - non la trascrizione in sé; vedi BUILD ED ESECUZIONE sotto)*
* 🎙️ **Edge STT:** Modelli Whisper quantizzati per una trascrizione vocale quasi istantanea. *(pianificato - richiede una vera dipendenza da modello)*
* 📢 **TTS naturale:** Sintesi vocale di alta qualità per avvisi di sistema e rapporti sullo stato. *(pianificato)*
* 🧠 **Parser NLU (v0):** Estrazione reale di intenti/entità dal testo riconosciuto, basata su regole, per il Semantic Planner. *(implementato come regole regex su un piccolo vocabolario reale di comandi - non un modello ML addestrato; vedi BUILD ED ESECUZIONE sotto)*
* 🔀 **Classificazione consapevole dell'ambiguità:** `classify_intent()` normalizza il testo (Unicode NFKC, rimozione di riempitivi/punteggiatura) e rifiuta una trascrizione che corrisponde realmente a più di un comando noto invece di indovinarne uno in silenzio. *(implementato; usato dal gateway vocale per Watch più sotto)*
* 🔏 **Conferme firmate e monouso (v0):** il `confirmationToken` che conferma uno stop, l'avvio di una missione o il ritorno alla base è firmato con HMAC-SHA256 sotto una chiave del server (`HYDRA_UMC_VOICE_UI_CONFIRM_SECRET`, almeno 16 caratteri; senza di essa viene creata una chiave casuale per processo), porta un nonce casuale e viene accettato una sola volta: un secondo uso dello stesso token, un token per un'altra intenzione costruito a mano o firmato con un'altra chiave viene rifiutato come `invalid`. Prima il token era un prefisso SHA-256 del proprio contenuto senza segreto, quindi chiunque conoscesse il formato poteva costruire una conferma valida, e una valida poteva essere ripetuta durante i suoi 30 secondi. L'installatore di OS genera la chiave insieme agli altri segreti del dispositivo. *(implementato)*
* 🛑 **Un arresto vocale non viene mai trattenuto (impostazione del server):** per impostazione predefinita una richiesta di arresto riceve risposta immediata, senza token di conferma e con `priority: safety-stop` perché un consumatore la trasformi in un arresto controllato (non sostituisce mai l'arresto di emergenza fisico); l'avvio di un movimento resta confermato. `HYDRA_UMC_VOICE_UI_STOP_REQUIRES_CONFIRMATION=1` riporta la conferma dell'arresto. HYDRA-UMC-SERVER esegue il suo arresto globale per quella risposta e dice «fermato» solo quando ogni robot lo ha confermato; questo servizio da solo non lo dice mai. *(implementato)*
* 🎚️ **Livello di rischio di ogni azione vocale (un file):** una richiesta di stato è informativa e un arresto riceve risposta subito; avviare una missione e tornare alla base sono movimenti e richiedono sempre una conferma. La tabella si legge da `HYDRA_UMC_VOICE_UI_RISK_FILE` (predefinito `/etc/hydra-umc/voice-ui-risk.json`, esempio in `deploy/voice-ui-risk.json.example`) e può solo irrigidire il predefinito: una voce che abbassa un'azione viene ignorata, e un file assente o rotto lascia il predefinito.
* 🔏 **Una conferma vale per chi ha chiesto, e un risultato confermato si può verificare:** un turno può indicare il proprio `subject` (l'utente autenticato per cui HYDRA-UMC-SERVER lo inoltra); il token di conferma firmato lo porta e conferma solo per lo stesso soggetto (un rifiuto non consuma il token). Un risultato confermato porta anche `subject`, `confirmedAtUtc` e il `nonce` monouso e, se `HYDRA_UMC_VOICE_UI_RESULT_KEY` (16 caratteri o più, lo stesso valore di HYDRA-UMC-SERVER) è impostata, una `signature` HMAC-SHA256 che il server verifica prima di credere al risultato. `HYDRA_UMC_VOICE_UI_REQUIRE_SUBJECT=1` rifiuta inoltre un turno o una conferma che non nomina nessuno (disattivato per impostazione predefinita). *(implementato)*
* 🙈 **La risposta non ripete ciò che è stato detto (impostazione del server):** per impostazione predefinita l'interpretazione di una risposta elenca solo le regole riconosciute; `HYDRA_UMC_VOICE_UI_INCLUDE_HEARD_TEXT=1` aggiunge la trascrizione (`heardText`, `normalizedText`), che è un dato personale. Limiti: le regole capiscono solo l'inglese e il `locale` di un turno viene controllato ma non usato. Il Server può impostarlo (e la confidenza minima) a ogni turno anche dalla sua schermata Server Admin; l'ambiente di questo servizio prevale sul Server.
* 🗣️ **Parola di attivazione, push-to-talk e identificazione del parlante (opzionali, tutto spento per impostazione predefinita):** con `wake.enabled` un turno deve iniziare con una frase di attivazione del file di configurazione, con il pulsante (`activation: push_to_talk`) o annunciato dal dispositivo (`wake_word`); uno stop parlato non la richiede a meno che il sito lo chieda. Con `speaker.enabled` un movimento viene richiesto solo per un operatore che ha registrato un vettore vocale (creato sul dispositivo, mai audio; conservato in un file locale, dimenticato su richiesta e non inviato altrove); la conferma del dispositivo principale resta necessaria. Impostazioni in `voice-ui.json` (esempio in `deploy/voice-ui.json.example`). *(lato servizio provato con vettori simulati; il lato orologio è ancora da fare)* Per impostazione predefinita, uno stop pronunciato vince su una negazione che non gli è accanto (`wake.stopWins`, acceso; "non fermarti" resta trattato come negato).
* ❓ **Domande sui codici di errore (opzionale):** «cosa significa l'errore 0x05» è compresa nelle otto lingue e riceve risposta in sola lettura da HYDRA-UMC-DOCS-QA con la citazione del documento; se non c'è una voce, la risposta lo dice invece di indovinare. Spento per impostazione predefinita (`queries.enabled`).
* 📜 **Registro di audit (attivo per impostazione predefinita) e avvisi letti ad alta voce (opzionali):** il registro di audit scrive una riga per comando (id della richiesta, intento, esito, conferma e la persona come hash con chiave; mai il testo, l'audio, il vettore vocale o un indirizzo) con un tetto di dimensione e rotazione, disattivabile con `audit.enabled: false`, leggibile dal server con `GET /v1/voice/audit`; se non può essere scritto il servizio continua (un arresto non viene mai trattenuto) e lo segnala in `/health` e `/metrics`. Ogni riga è inoltre firmata (`audit.transcriptHmac`, attivo per impostazione predefinita) con un HMAC-SHA256 la cui chiave è un file fuori dal repository (`audit.hmacKeyFile`), creato con permessi restrittivi se manca e mai stampato; senza la chiave le righe sono scritte come non firmate con il motivo e `/health` e `/metrics` lo segnalano, e `python -m hydra_umc_voice_ui.audit` verifica un registro. `alerts.enabled` compone le frasi di `POST /v1/voice/alert` per i testi dello stato del sistema e i verdetti di anomalia, con soglia di gravità e senza ripetizioni; il suono lo produce il dispositivo.
* 🛡️ **Cancellazione del rumore:** Ottimizzato per ambienti industriali con elevato rumore ambientale. *(pianificato)*
* 👨‍👩‍👧 **Figlio del Cognitive AI Node:** Gira come uno dei quattro
  servizi fratelli sotto [HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)
  (insieme a VLA-Engine, Semantic-Planner e Docs-QA), condividendo
  l'immagine HydraOS e i pesi dei modelli del padre invece di mantenere
  copie proprie.
* 📦 **Versionamento Contachilometri:** La versione di `pyproject.toml` viene alzata solo dal comando `bump` esplicito (`python tools/hydra_project_tool.py bump`, che esegue `bump_version.py`) - compilare non la cambia mai.

## 🧩 Ruolo in HYDRA-UMC

**HYDRA-UMC-VOICE-UI** è il front end vocale del nodo cognitivo: rileva la voce in un file WAV, analizza con regole un testo già riconosciuto, nelle otto lingue del progetto, per ricavarne un'intenzione e offre un gateway HTTP limitato per il flusso dell'orologio, che chiede una conferma prima di passare qualsiasi cosa. Non riconosce ancora il parlato e non invia mai un comando fisico.

> **Piattaforma:** dove questo README dice CM5, intende il banco pilota che funziona oggi; la piattaforma di destinazione di HYDRA-UMC è un NVIDIA Jetson Orin NX da 16 GB, un progetto non costruito né provato.

## 🏛️ Architettura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-VOICE-UI architecture" width="100%">
</p>

<details>
<summary>Versione testuale del diagramma (Mermaid)</summary>

```mermaid
flowchart LR
    MIC["Ingresso microfono"] --> STT["Whisper STT (Hailo-10)"]
    STT --> NLU["Parser di intenti semantici"]
    NLU --> LOGIC["Logica del nodo cognitivo"]
    LOGIC --> TTS["Motore TTS"]
    TTS --> SPK["Uscita altoparlante"]
```

</details>

### ARCHITETTURA E DECISIONI DI PROGETTAZIONE

Questo repository è un **figlio** della famiglia Cognitive AI Node - il
suo padre, [HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE),
possiede l'immagine HydraOS condivisa e i pesi dei modelli quantizzati, e
collega questo servizio nel suo `docker-compose.yml` insieme ai suoi tre
fratelli (VLA-Engine, Semantic-Planner, Docs-QA):

* **Perché questo figlio non ha hardware/firmware/`os/`/`models/`
  propri.** Gira interamente sul modulo CM5 + Hailo-10 M.2 già posseduto
  dal padre - centralizzare i pesi dei modelli e l'immagine HydraOS in un
  unico posto evita quattro copie divergenti di più gigabyte all'interno
  della famiglia.
* **Perché una struttura `src/`.** Mantiene il pacchetto installabile
  (`hydra_umc_voice_ui`) separato dal tooling nella radice del repo
  (`bump_version.py`), coerentemente con il resto dei progetti Python
  dell'ecosistema.
* **Perché l'invocazione nuda si limita a stampare
  identità/versione/ruolo.** Questo resta un controllo di impalcatura
  leggero e invariato; il vero lavoro v0 vive dietro i suoi sottocomandi:
  `analyze-audio` (vero caricamento WAV + rilevamento dell'attività
  vocale a soglia di energia, `audio.py`), `parse-intent` (vera analisi
  di intenti/entità basata su regole, `intent.py`), e `serve` (il vero
  gateway autenticato dei turni vocali per il Watch, `http_service.py`/
  `gateway.py`). Niente di tutto ciò è la pipeline Whisper STT / TTS
  neurale che la roadmap di questo README descrive - quella richiede
  ancora una vera dipendenza da modello che questo ambiente non ha.
* **Come si inserisce nel resto dell'ecosistema.** Questo servizio è il
  punto di ingresso a mani libere per l'intero Cognitive AI Node:
  l'intento riconosciuto fluisce verso il suo fratello
  HYDRA-UMC-SEMANTIC-PLANNER, e agisce come superficie di controllo
  vocale insieme a HYDRA-UMC-STUDIO e HYDRA-UMC-DSI.
* **Perché `audio.py` usa `wave`/`array` invece di numpy.** La
  decodifica PCM a 16 bit e una vera VAD a soglia di energia non
  richiedono nulla oltre quanto la stdlib già offre - mantenere v0 privo
  di dipendenze significa che il vero front-end audio funziona ovunque
  giri Python, ancora prima che venga installata qualsiasi dipendenza
  STT specifica per Hailo-10.
* **Perché `intent.py` sono vere regole regex, non un modello NLU
  addestrato.** Un piccolo vocabolario reale di comandi
  (start/stop/status/go home) è coperto interamente e onestamente da
  regole oggi - lo stesso ragionamento del vero indice TF-IDF del
  fratello HYDRA-UMC-DOCS-QA invece di un modello di embedding: un
  nucleo reale e testabile ora, che un futuro classificatore basato su
  ML potrà sostituire dietro lo stesso contratto `parse_intent()`,
  quando il parlato riconosciuto dovrà coprire più di questo vocabolario
  v0.
* **Perché audio/testo senza corrispondenze restituisce un fallimento
  onesto, non una supposizione.** `detect_voice_segments()` restituisce
  una lista vuota per il silenzio, e `parse_intent()` restituisce `None`
  per testo fuori dal suo insieme di regole - v0 non ha un modello di
  riserva, quindi non inventa mai un segmento o un intento che non ha
  realmente rilevato.
* **Perché il gateway Watch usa `classify_intent()`, non il
  `parse_intent()` legacy.** `parse_intent()` resta "vince la prima
  corrispondenza" (invariato, ancora testato così com'è) per i chiamanti
  esistenti, ma una trascrizione reale che corrisponde realmente a più
  di un comando noto (ad esempio contenente sia "stop" che "status") è
  un'ambiguità reale e rilevante per la sicurezza in un gateway il cui
  unico compito è decidere se un comando di movimento richiede conferma
  - `classify_intent()` controlla ogni regola e segnala un caso di
  ambiguità reale e distinto invece di risolverlo silenziosamente verso
  qualunque regola sia dichiarata per prima.
* **Perché `normalize_text()` applica Unicode NFKC prima della
  corrispondenza.** Alcune pipeline di speech-to-text emettono lettere
  latine a larghezza intera e altre forme Unicode di compatibilità -
  punti di codice distinti dall'ASCII ordinario, e quindi non "la
  parola" per quanto riguarda un'espressione regolare `\b...\b`. NFKC
  li riduce prima al loro equivalente ordinario, così un comando
  semanticamente identico a una regola nota non viene mai trattato come
  un fallimento onesto solo per come è stato codificato.

### GATEWAY VOCALE PER WATCH (v0)

`python -m hydra_umc_voice_ui.main serve` espone un gateway HTTP locale e volutamente limitato per un'integrazione associata con HYDRA-UMC-WATCH: `GET /health`, `POST /v1/voice/turn` e `POST /v1/voice/confirm`. Il gateway convalida il payload tipizzato `voice_turn`, usa l'analizzatore di intenti deterministico esistente e restituisce `assistant_reply`; non controlla hardware del robot.

Lo sviluppo in loopback può essere eseguito senza token. Un bind non-loopback richiede `HYDRA_UMC_VOICE_UI_TOKEN` e un'intestazione `Authorization: Bearer` corrispondente. Questa API non invia mai audio grezzo e gli intenti relativi al movimento restituiscono sempre `requiresConfirmation: true` insieme a un `confirmationToken` reale e limitato: il client Watch lo rimanda a `POST /v1/voice/confirm`, che riporta `confirmed`/`expired`/`invalid` (mai un semplice booleano) senza inviare nulla da sé. Vedi la sezione sulla conferma di [WATCH_VOICE_GATEWAY.md](docs/WATCH_VOICE_GATEWAY.md) più sotto per il contratto completo.

Una trascrizione che corrisponde realmente a più di un comando noto viene rifiutata con una risposta reale e distinta invece di essere risolta silenziosamente in un'unica interpretazione:

```json
// POST /v1/voice/turn
{"type": "voice_turn", "requestId": "watch-voice-001", "transcript": "stop the status check", "locale": "en-US"}

// -> {"type":"assistant_reply","requestId":"watch-voice-001","text":"That request matched more than one action (status, stop). Please rephrase it more specifically.","level":"ATTENTION","speak":true,"requiresConfirmation":false,"visualState":"clarification","interpretation":{"heardText":"stop the status check","normalizedText":"stop the status check","matchedRules":["status","stop"]}}
```

Vedere [WATCH_VOICE_GATEWAY.md](docs/WATCH_VOICE_GATEWAY.md) per il contratto completo della richiesta e il limite di distribuzione, e [CLI_REFERENCE.md](docs/CLI_REFERENCE.md) per ogni esempio reale `analyze-audio`/`parse-intent`/`serve` catturato dalla CLI installata.

## 🖼️ Schermate

Catturate su un banco di prova con dati di esempio inventati e senza alcuna installazione reale dietro.

<p align="center">
  <img src="images/screenshots/parse-intent.png" alt="Analisi dell'intento" width="100%">
</p>

<p align="center"><em>`parse-intent` trasforma frasi trascritte in un intento e i suoi dati.</em></p>

## 🚀 Avvio rapido

Richiede Python 3.10 o successivo.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh analyze-audio clip.wav
./run.sh parse-intent "stop robot one"
./run.sh serve --port 8091
```

## 🧪 Test

633 test automatici si eseguono con `python -m pytest -q tests`. Non richiedono hardware né nulla al di fuori di questa macchina.

La CI esegue `HYDRA_UMC_CI=1 python tools/ci_validate.py`, che controlla il manifesto, i documenti, gli otto README e le immagini.

## 🏗️ Compilazione e rilascio

Richiede Python >= 3.10.

```bash
# Linux / macOS / Git Bash
./build.sh   # crea .venv, installa il pacchetto (editable), verifica l'import
./run.sh     # esegue il punto di ingresso

# Windows (cmd)
build.bat
run.bat
```

`build.sh`/`build.bat` non cambiano mai la versione (solo `python tools/hydra_project_tool.py bump` la alza), ed eseguono la vera
suite di test (`pytest tests/`). Output atteso di un `run.sh` senza
argomenti:

```text
HYDRA-UMC-VOICE-UI v0.3.0
Voice UI (Hailo-10) - local STT/TTS pipeline for hands-free robotic mission control.
```

I sottocomandi reali analizzano un file WAV o elaborano testo già
trascritto:

```bash
./run.sh analyze-audio recordings/command.wav
./run.sh parse-intent "start mission alpha"

# Windows
run.bat analyze-audio recordings\command.wav
run.bat parse-intent "status of robot 3"
```

### 🩺 Risoluzione dei problemi

* **`python: comando non trovato` / il build fallisce al passo 1.**
  Richiede Python >= 3.10 nel `PATH`. Su Windows, installalo da
  [python.org](https://python.org) e spunta "Add to PATH" durante
  l'installazione; su Linux/macOS di solito si chiama `python3`.
* **`build.sh` non riesce ad attivare il venv.** `python3 -m venv .venv`
  posiziona lo script di attivazione in un percorso diverso a seconda
  della piattaforma: `.venv/bin/activate` su Linux/macOS,
  `.venv/Scripts/activate` su Windows (anche per un venv Python Windows
  usato da Git Bash). `build.sh` verifica già entrambi i percorsi - se
  continua a fallire, elimina `.venv/` e riesegui `./build.sh` per
  ricrearlo da zero.
* **`pip install -e .` fallisce.** Di solito per un `.venv/` obsoleto.
  Elimina la cartella `.venv/` e riesegui `./build.sh`/`build.bat` per
  ricrearla.
* **`import OK` non viene mai stampato.** Significa che `python -c
  "import hydra_umc_voice_ui"` è fallito - riesegui con il venv attivo
  per vedere il traceback reale.

## 📂 Struttura del repository

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-VOICE-UI" width="100%">
</p>

<details>
<summary>Versione testuale dell'albero</summary>

```text
HYDRA-UMC-VOICE-UI/
├── src/hydra_umc_voice_ui/          codice sorgente
│   ├── __init__.py                  Descrizione e versione del pacchetto
│   ├── audio.py                     Caricamento WAV reale + rilevamento attività vocale per energia
│   ├── intent.py                    Parser reale di intenti/entità basato su regole + classify_intent() consapevole dell'ambiguità
│   ├── gateway.py                   Gateway testo-a-intento limitato, condiviso dal flusso cognitivo di Watch
│   ├── http_service.py              Piccolo confine HTTP stdlib per il percorso vocale Watch-a-cognitive
│   ├── main.py                      Punto di ingresso + sottocomandi reali `analyze-audio`/`parse-intent`
│   └── ratelimit.py                 Un limite di richieste per indirizzo client a finestra scorrevole (perché un client non riempia l'elenco delle conferme)
├── tests/                           Test reali: fixture WAV, VAD, regole di intento, gateway, CLI end-to-end
├── docs/                            Documentazione e catalogo dei comandi
├── images/                          Banner e schermate del README
├── deploy/
├── systemd/                         unità di servizio
├── tools/                           strumenti del progetto e controlli della CI
├── .github/                         workflow di CI e modelli di segnalazione
├── Dockerfile                       Immagine container minima per il gateway HTTP autenticato (non-root)
├── pyproject.toml                   Metadati del pacchetto (versione a incremento contachilometri)
├── bump_version.py                  Incremento di versione stile contachilometri (eseguito solo dal comando `bump` esplicito)
├── bump_manifest_version.py         Sincronizza la versione di hydra-umc.project.json con quella nativa (--sync)
├── build.sh / build.bat             Crea il venv, installa (con extra dev), verifica l'import, esegue i test
├── build-test.sh / build-test.bat   Wrapper non-mutante per tools/build_test.py (non tocca versione/manifest/CHANGELOG)
├── run.sh / run.bat                 Esegue il punto di ingresso (inoltra gli argomenti, es. `analyze-audio`)
├── CHANGELOG.md                     cosa è cambiato in ogni versione
├── hydra-umc.project.json           manifesto: versione, maturità, famiglia
└── test.sh                          esegue i test
```

</details>

## 🗺️ Roadmap e limiti noti

**Limiti noti oggi**

* **Fase 1:** Distribuzione del motore VLA e elaborazione dell'input multi-modale su Hailo-10.
* **Fase 2:** Integrazione del pianificatore semantico con modelli comportamentali di sciame e memoria a lungo termine.
* **Fase 3:** Esecuzione locale a bassa latenza dell'interfaccia vocale e cancellazione del rumore industriale.
* **Fase 4:** Supporto multilingue (inglese, spagnolo, tedesco, francese) e integrazione completa con Dashboard AI.

## 🌍 Lingue

Questo README e i documenti del repository esistono in otto lingue: inglese, spagnolo, tedesco, francese, italiano, giapponese, cinese e portoghese (Portogallo). Sono scritti insieme e la CI verifica che gli otto file abbiano le stesse sezioni e gli stessi link. Questo repository non ha uno schermo né un catalogo di messaggi propri, quindi non ci sono stringhe di interfaccia da tradurre.

## 🔗 Progetti correlati

Questo progetto fa parte dell'ecosistema robotico HYDRA-UMC dello stesso autore (JuanenRac / Electro Hobby 3D). Vale la pena conoscerlo, poiché una richiesta potrebbe in realtà riguardare uno di questi invece di questo repository.

**Progetto Padre**
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — hub di integrazione per la pipeline cognitiva Hailo-10 (orchestrazione LLM/VLA/voce); il genitore di cui questo repository è una fase o un consumatore specifico, all'interno della propria pipeline cognitiva.

**Progetti Fratelli** — le altre fasi/consumatori della pipeline cognitiva Hailo-10 propria di HYDRA-UMC-COGNITIVE-NODE
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — vera scomposizione dei task basata su regole e recupero semantico degli errori sui codici errore MCU.
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — vera codifica/decodifica di token d'azione e generazione di traiettoria per un modello Vision-Language-Action.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — vera ricerca documentale TF-IDF (solo libreria standard) sui documenti Markdown di questo ecosistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — tecnico di manutenzione IA locale e con cancelli di policy per l'ecosistema stesso - osserva, diagnostica e propone correzioni; i due livelli di rischio più alti non sono deliberatamente ancora implementati.

**Direttamente Correlati**
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — dashboard di controllo web con visualizzazione 3D multi-robot in tempo reale; un'altra superficie di controllo vocale dell'ecosistema, accanto a questo servizio.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interfaccia touch nativa per il touchscreen DSI da 7" a bordo, incorporata direttamente nel CM5; un'altra superficie di controllo vocale dell'ecosistema, accanto a questo servizio.

**Fa Anche Parte dell'Ecosistema**

*Hardware e Piattaforma di Base*
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — il progetto della scheda madre del braccio robotico: host NVIDIA Jetson Orin NX + STM32H757 dual-core (la CM5 resta il banco pilota), pensato per coordinare fino a 8 bracci utensile via CAN-OTA/SPI-OTA (firmware in fase iniziale; nessuna scheda assemblata per ora).
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — livello prodotto riproducibile su Raspberry Pi OS per il CM5: agente in sola lettura, config/profili validati, provisioning WiFi al primo contatto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — il contratto JSON-Schema condiviso e la barriera software di controllo dei job contro cui ogni bridge valida i propri comandi (non è una funzione di sicurezza certificata).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registro dichiarativo e validatore di manifesti adattatore per connettori di macchine esterne; estende la propria idea di contratto dell'SDK alle macchine esterne senza sostituire i progetti di gateway industriale.

*Backend Centrale e Client*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — il vero backend headless (REST/WebSocket) con cui parla davvero ogni client di controllo.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro di comando sciame desktop (PySide6) per più server contemporaneamente, pacchettizzato come eseguibile standalone.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — app di controllo nativa per Android con login biometrico e un companion Wear OS abbinato.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — app di controllo per iOS/iPadOS (SwiftUI) con sincronizzazione WebSocket in tempo reale.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — creatore/editor grafico desktop di URDF che invia i modelli finiti al catalogo di STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor desktop di modelli STL, che trasforma/sostituisce/rimuove/aggiunge veri pezzi nello stesso catalogo di modelli modificato anche da HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — barriera di coordinamento per flotte AGV/AMR tramite un publisher MQTT VDA 5050 (testato solo contro una flotta emulata).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinatore ad alto livello per celle CNC con accesso a stato/byte di controllo GRBL (testato solo contro un emulatore).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — barriera di coordinamento per droidi con zampe/umanoidi, con un mittente di comandi per Boston Dynamics Spot (testato solo contro un emulatore).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinatore per celle laser che legge 3 segnali GPIO di chiave/involucro/interblocco (testato solo contro un chip simulato; non può armare né far partire un laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinatore ad alto livello sicuro per il flusso schede del pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — barriera di coordinamento sicura per stampanti 3D Moonraker/Klipper, con comandi di lavoro reali e controllati.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinatore con un trasporto ROS 2 rclpy importato in modo lazy (non ancora eseguito contro un'installazione ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — barriera di coordinamento per UAV dotati di fotocamera, con un mittente di comandi MAVLink (testato solo contro un emulatore).

*Piattaforma Strumenti URTC*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware per la scheda fisica dell'Universal Robot Tool Controller, oltre 25 profili utensile su bus CAN.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — strumento desktop con GUI per il flashing delle schede URTC, CAN-OTA più SWD/JTAG a chip intero.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — strumento desktop di diagnostica CAN-bus dal vivo per schede URTC, un pannello per profilo utensile.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — alternativa basata su browser a URTC-TESTER tramite la Web Serial API, senza installazione locale.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — gateway davanti al bus CAN di URTC: elenco di identificatori consentiti, limite di frequenza e chiave di sessione; software provato su computer, non ancora su un bus reale.

*Nodo IA Visione (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — hub di integrazione per la pipeline di visione Hailo-8, con un vero controllo di prontezza hardware per fase.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registro reale di modelli compilati con verifica di caricamento sicuro per architettura Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — generatore reale di pipeline GStreamer + config MediaMTX, con una vera barriera di integrazione HailoRT.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — legge di correzione Position-Based Visual Servoing con autorizzazione condizionata allo stato di zona; ancora nessuna stima di posa da telecamera.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — logica v0 di violazione zona, freschezza di calibrazione e richiesta E-STOP che legge le posizioni degli oggetti da un file; nessun rilevatore la alimenta e nessun E-STOP fisico è ancora collegato.

*Orchestrazione e Sciame*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — hub di integrazione con un vero contratto di health-report gRPC/Protobuf e una macchina a stati di missione.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — vera coda di lavori basata su priorità con deduplicazione, su una vera API HTTP.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — vero watchdog di salute della flotta basato su gRPC, con retry/backoff e rilevamento di discrepanza d'identità.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — vero pianificatore di percorsi 3D basato su RRT, con vera validazione delle collisioni ostacolo/spazio di lavoro.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — vera sincronizzazione di stato CRDT LWW-Element-Map, con property test per la convergenza multi-cella.

*Gemello Digitale e Simulazione*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — hub di integrazione per il motore di gemello digitale, con un vero contratto di sincronizzazione per compatibilità di versione.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — router hardware-in-the-loop con un interblocco software di collisione tra simulazione e hardware reale (testato senza hardware reale).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — vera cinematica diretta e validazione dei limiti articolari su un vero sottoinsieme URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — vero generatore procedurale di scene 2D con esportazione di annotazioni YOLO/COCO.

*Dati e Analisi*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — vero archivio di serie temporali basato su sqlite3, con una vera API HTTP di ingestione/query.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — vero rilevatore di anomalie FFT + baseline statistica, con monitoraggio della deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — vero calcolo OEE/disponibilità sullo storico di DATALAKE, con esportazione CSV riproducibile.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — vera pipeline di ingestione CAN/WebSocket verso DATALAKE, con deduplicazione per sequenza.

*Gateway Industriale*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — hub di integrazione che inoltra ai protocolli industriali, con un vero livello di allowlist dei comandi/backpressure.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — vero spazio di indirizzi OPC-UA, verificato con una vera sessione client del protocollo binario.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — vero broker MQTT con autenticazione opzionale per client e ACL sui topic.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — veri endpoint XML `/probe` e `/current` di MTConnect, con output in modalità degradata.

*Strumenti Complementari e Operazioni dell'Ecosistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — pannelli Smart Summaries e Anomaly Highlighting su DATALAKE/ANOMALY-DETECTOR, con un fallback statistico onesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI di flotta con un vero e stabile contratto di exit-code, un client live reale della stessa API di HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — app companion WearOS con schemi di avviso aptico e un relay vocale verso il telefono abbinato (non ancora eseguita su un orologio fisico).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware per un rack di montaggio schede con decodifica reale dell'ID utensile e logica di preriscaldamento Smart Idle.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware più un vero companion di visione Python per una testa utensile di ispezione termica/RGB.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — strumento amministrativo desktop che scopre, clona e aggiorna ogni repository di questo ecosistema.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — strumento desktop Windows/Linux che costruisce un'immagine della CM5 pronta da scrivere, precaricata con le versioni più aggiornate dell'ecosistema, con configurazione di primo avvio Wi-Fi/utente/SSH in stile Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinatore di incidenti di manutenzione: un ruolo edge a basso privilegio raccoglie uno snapshot di inventario/salute sanificato, un ruolo control-plane lo rende in sola lettura e chiede a un provider di IA di suggerire una diagnosi - non applica mai una patch né distribuisce nulla.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — host di sviluppo riproducibile (Raspberry Pi 5 / CM5) che conserva il codice sorgente dell'ecosistema ed esegue attività delimitate di build/test tramite una coda durevole; un ruolo di sviluppo dedicato, esplicitamente distinto da un CM5 operativo.

## 📚 Documentazione

Dove leggere di più:

* [Base di sicurezza dell'ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modello delle minacce dell'ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Registro delle modifiche di questo repository](CHANGELOG.md)
* [Licenza di questo repository](LICENSE.md)

## 🤝 Contribuire e comunità

* Prima di una pull request esegui `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (oppure `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): deve stampare `CI_VALIDATION=PASS`. Non eseguire `build.sh` né `build.bat` per questa verifica; compilare non è verificare.
* I otto README sono scritti da un'unica fonte in HYDRA-UMC-DOCS; non modificarli a mano. Cambia la fonte e riscrivili con `tools/make_readmes.py`.
* Non affermare in un README ciò che non è stato eseguito: scrivi «simulato» o «non provato su hardware» quando è la verità.
* Vedi [CONTRIBUTING.md](CONTRIBUTING.md), il [codice di condotta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) e [SUPPORT.md](SUPPORT.md).

## 👤 AUTORE

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENZA

GPL-3.0-or-later - [LICENSE](LICENSE).
