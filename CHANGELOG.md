# Changelog

All notable changes to this project are documented here.

## [Unreleased]

- READMEs: the number of automated tests is the one of the last run on GitHub (702).

### Changed

- **The reply to a spoken stop says the stop is not confirmed:** HYDRA-UMC-SERVER now carries out a spoken stop and replaces the reply with the outcome, so the words of this service on its own only say the request was understood and, if the robot does not stop, to press Stop on the screen or the physical E-STOP, in the eight languages.

## [0.3.0] - Spoken stop understood

### Fixed

- **The reply to a spoken stop no longer says the stop was sent:** no program acts on it, so it says the robot is not stopped by voice and asks for Stop on the screen or the physical E-STOP, in the eight languages.
- **The ordinary ways of asking for a stop are understood:** a bare "para" (also repeated or with "todo", "ya", "la misión"), "páralo", "quieto", "basta", "stoppe", "停", "止めろ", "freeze", and every phrase the replies suggest.
- **A stop said with a call or a few words around it is understood too:** "por favor para", "oye para", "para los robots", "para inmediatamente", "parad", "pára", "basta así", "停一下".
- **An alarmed "no" no longer cancels a stop:** "No, stop!", "no no stop" or "can't you stop" stop; "do not stop", "no pares" and the like still do not. A stop is never read as the answer to a suggestion.

### Added

- A screenshot of the command line in the README, in the eight languages, from a real run with made-up sample data.

### Changed

- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

## [0.2.9] - Current shared tools and README, no scheduled workflows

- **The shared project tool is refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

## [0.2.8] - Hardening and fixes

- **A token is no longer sent on to another address by a redirect:** requests that carry a credential followed a `3xx` answer and took the `Authorization` header with them, even to another host. A redirect is now an error: give the final address in the configuration.

- **A web page can no longer use this service through the browser of its own machine:** with no token configured, a page opened on the same computer could point its domain at 127.0.0.1 (DNS rebinding) and read from and post to the API. While the service listens on loopback with no token, a request whose `Host` or `Origin` header does not name this machine now gets `421`; `HYDRA_UMC_VOICE_UI_ALLOWED_HOSTS` lists other names to accept (comma separated). A service with a token is not affected.

- **A number too large for a float is refused instead of failing with an overflow:** every check of a finite number now goes through one helper, and a test keeps `math.isfinite` from being called anywhere else in the package.

- **A voice vector of very large or very small numbers is enrolled instead of being stored as zeros:** the length of the vector was found from the squares of its numbers, which overflow above about 1e154 (the vector became all zeros and could never match a voice) and vanish below about 1e-162 (a valid vector was refused as all zero). The length is now found without squaring. Tests cover the scale of the vector, the enrolled operators (alias, dimensions, limit, close voices, damaged store), the risk table that can only be raised, and the refusals of the confirmation proof, the key and token files and the question to the cognitive node.

## [0.2.7]

- **A near miss of a command can be offered back as a question with a short life (`suggestion.py`, off by default):** a transcript that no rule understood but that is one or two letters from a phrase of a closed vocabulary (`stauts` for `status`) becomes "did you mean status?", never an action. Only an action whose level in the risk table is `informative` can be offered (the default vocabulary is `status` alone; a stop or a movement never is), nothing is offered after a negation or between two equally close phrases, a question expires (`ttl_s`), and a yes counts only from the session that was asked. The caller keeps the question of its session; there is no global pending question. The intent that a yes gives still goes through the gateway like any other. The voice turn of the gateway uses it when `suggestions.enabled` is on (off by default): the question is answered with `messageCode` `suggest` and a signed `suggestionToken` (same key as a confirmation token, carrying its session and expiry, so the gateway keeps no session); the client sends the token back as `suggestionToken` with the yes or no, and a token that is forged, late or from another subject is ignored. A yes is handled as if the phrase had been said (its risk level and confirmation still apply); a no does nothing.
- **Token and password files saved with a byte order mark are read:** a file written by an editor of Windows as "UTF-8 with BOM" kept the mark in front of the secret, so the credential was refused or could not be sent in a header. The mark is dropped now; a file in another encoding (UTF-16) is refused with a clear message.
- **A confirmed spoken request can be asked of the cognitive node:** with `HYDRA_UMC_VOICE_UI_COGNITIVE_URL` (off by default) a confirmation is honoured only when HYDRA-UMC-COGNITIVE-NODE allows it. The question carries the named robot, or the installation, as `subjectId` and the `confirmationProof` when a proof key is set. A stop is never held back.
- **A confirmed spoken request can carry the shared proof:** with `HYDRA_UMC_VOICE_UI_PROOF_KEY_FILE` a confirmed result has `confirmationProof` (the `ConfirmationProof` of the SDK: the request id, the robot it names or the installation, who confirmed, 30 seconds, an identity for one use). Off without the key file.

## [0.2.6]

- **Enrolling and forgetting an operator's voice are written to the audit log:** each call to `/v1/voice/speaker/enroll` and `/forget` adds a signed, chained record (`event` `enroll` or `forget`, outcome `enrolled` or `forgotten`) with the operator as the keyed hash used by the other records, never the name, the voice vector or an address. A test covers it.

- **Enrolling and forgetting voices can have a credential of their own:** with `HYDRA_UMC_VOICE_UI_ENROLL_TOKEN` set, `POST /v1/voice/speaker/enroll` and `/forget` take only that bearer token, so the token that the server uses for the turns can no longer change who is an enrolled operator. Without the variable nothing changes (the service token is the one).

- **A spoken stop can win over a negation that is not next to it, and over another command in the same sentence (`wake.stopWins`):** with it on, "stop, no, stop" and "stop the mission status" now stop (the reply carries `interpretation.stopWins`), while "don't stop", "ne t'arrête pas" and "止めないで" are still answered as negated. A negation counts when it is inside two words before the stop word (one after it in French and German, a few characters around it in Japanese and Chinese). It is the setting `wake.stopWins`, on by default; set it to `false` to keep the previous reading, where a sentence with a stop and another command is asked to be said again. Tests cover the eight languages.

- **The voice service handles a bounded number of requests at the same time:** it serves at most 32 requests at once (`HYDRA_UMC_VOICE_UI_MAX_THREADS`, 1 to 1024) and answers one more with `503` and `Retry-After`, instead of starting a thread for each connection, so a flood of connections cannot exhaust the memory of the gateway. Tested with connections held open.
- **Requests without the right token no longer use up the allowance of the authorised ones:** the check of the token now comes before the limit of requests, and a request without it counts against a smaller allowance of its own (30 a minute by default, `HYDRA_UMC_VOICE_UI_UNAUTHENTICATED_RATE_PER_MINUTE`, 0 turns it off), so a stop turn is not answered `429` because of an unauthenticated flood from the same address. A test covers it.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.5]

- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **The coverage of the tests is measured on every change:** the workflow "Coverage floor" runs the whole suite under line and branch coverage and fails when it falls under 93 %.
- **The client of the documentation service is tested at its edges:** `tests/test_docs_qa_client_edges.py` runs it against an HTTP stand-in that answers with a definition, with nothing, with rubbish, with too much, with an error status and not at all, and checks what the person is told in each case, the cut of the answer and of the citation, the encoding of the code and that the token is sent only when there is a readable one.

- **Every audit line is chained to the one before it (`audit.chain`, on by default):** each record carries `prev`, the hash of the previous line (`genesis` for the first), inside the signed bytes, so a deleted, inserted or reordered whole line is found, not only a changed one. The chain follows rotation, a log from before the chain still verifies, and `python -m hydra_umc_voice_ui.audit` reports the broken lines as `chainBroken` and exits with 1. `GET /health` shows `audit.chain`. Tests with simulated logs only.

- **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- **A fake microphone, recognizer and speaker around the real detector, gateway and alert composer:** `tests/test_fake_audio_devices.py` hands a recording to the streaming voice detector in blocks of 7 to 4096 samples, reads each utterance with a stand-in recognizer, runs the turns through the gateway with the wake word on (a status needs the wake word, a movement waits for confirmation, a stop is accepted with or without it, an unsure reading moves nothing), and plays anomaly verdicts in the eight languages to a fake speaker (spoken once per window, the critical window shorter, a good verdict silent, off by default). Simulator evidence only; no real microphone, wake word model, speech recognizer or loudspeaker was used.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.4] - A spoken question about a node or a motor is understood, in the eight languages: "how is motor 3" becomes the read-only intent querynode with the name of the node (motor3), at the level informative, and the word "status"... (and 2 more changes)

- **A spoken question about a node or a motor is understood, in the eight languages:** "how is motor 3" becomes the read-only intent `query_node` with the name of the node (`motor3`), at the level `informative`, and the word "status" inside it no longer makes it a request for the status of the robot. The service answers that the server reads the state; HYDRA-UMC-SERVER writes the sentence from the latest verdict of the anomaly detector. 13 new tests (427 in all).

- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

- **The folder of the audit log, its keys and the speaker store is configurable and no longer lands at the root of a drive outside Linux:** new `stateDir` in the configuration file and `HYDRA_UMC_VOICE_UI_STATE_DIR` (the variable wins). On Linux the default stays `/var/lib/hydra-umc`; elsewhere it is a folder of the user (`%LOCALAPPDATA%\hydra-umc`). The tests always use their own temporary folder, and a new check fails the run if anything is written under `C:\var` or `/var/lib/hydra-umc`.

## [0.2.3] - The audit log of the voice commands is on by default and every line of it is signed with a keyed hash that a verifier checks, and the service reports whether the log can be written

- **Every audit line is signed (`audit.transcriptHmac`, on by default):** each record of the voice audit log carries `kid` and `sig`, an HMAC-SHA256 of the record, so a changed or forged line is detected. The key is a file outside the repository (`audit.hmacKeyFile`, by default beside the log), created with restrictive permissions when it is missing and never printed. When the key cannot be had the log goes on but marks each line `unsigned` with the reason, and `GET /health` (`audit.signing`, `audit.unsignedRecords`) and `GET /metrics` say so; it never switches itself off. New `python -m hydra_umc_voice_ui.audit` command to check a log (several keys, so a replaced key still verifies old lines). Documented in the gateway guide and in the README in the eight languages; 11 new tests (tampering, forged and stripped lines, missing and damaged key, replaced key, rotation, cost, switch off, command, health and metrics).
- **Changed: the audit log of the voice commands is now ON by default** (`audit.enabled` was off). It keeps its size ceiling (`maxBytes`, 1 MB) and rotation (`maxFiles`, 5 files), writes the person only as a keyed hash and never the transcript, audio, voice vector, locale or address; set `"audit": {"enabled": false}` in the configuration file to switch it off, and `audit.file` to put it elsewhere. The key of the hash is created the first time, beside the log and outside the repository, readable only by its owner.
- **The audit log says when it cannot be written:** `GET /health` carries `audit` (`enabled`, `writable`, `writeErrors`) and `GET /metrics` adds `hydra_umc_voice_ui_audit_enabled`, `hydra_umc_voice_ui_audit_writable` and `hydra_umc_voice_ui_audit_write_errors_total`. A full disk or a missing permission never stops a command, a stop above all.

## [0.2.2] - An activation phrase or push to talk, local speaker identification, error questions answered from the documentation, a voice audit log and spoken alerts

- **A configuration file for the optional voice features** (`HYDRA_UMC_VOICE_UI_CONFIG`, default `/etc/hydra-umc/voice-ui.json`, example in `deploy/voice-ui.json.example`): wake word, speaker identification, questions about error codes, audit log and alerts read aloud, every one of them off until the file switches it on. A value that is not valid is ignored and reported, and a missing or broken file leaves everything off. The body limit of the service is 16 KB (it was 4 KB) so that a voice vector fits next to the text of a turn.
- **Wake word and push-to-talk (optional):** with `wake.enabled` a turn is acted on only when it carries `activation` `push_to_talk` or `wake_word` (announced by the device) or when the transcript begins with one of the wake phrases, which is taken off before the command is read; otherwise the reply is `not_activated` and nothing happens. A spoken stop needs no wake word unless the site asks for it. Tested with simulated turns; the watch side that sends `activation` is not done yet.
- **Speaker identification (optional, local):** with `speaker.enabled` a request that starts a movement is accepted only for an operator who enrolled a voice vector. The device sends the vector of the voice (never audio) with the turn; it is compared with the enrolled ones by cosine similarity with a threshold and a margin, the operator found becomes the subject of the confirmation token, and the confirmation of the primary device is still required. A stop, a status request and a question are never held back by it. The vectors live in one local file written for its owner, `POST /v1/voice/speaker/enroll` and `/forget` (service token required) add and remove them, and no reply, log or audit record ever contains a vector. Tested with simulated vectors; no speaker model runs here.
- **Questions about error codes (optional):** "what does error 0x05 mean" is understood in the eight languages as a read-only question and, with `queries.enabled`, answered from HYDRA-UMC-DOCS-QA with the citation of the document in `sources`; a code the documentation does not define is answered as not found and an assistant that does not answer as unavailable. The question is a new intent, `query_error`, informative in the risk table, and a sentence that asks what a status code means is no longer read as a status request.
- **Audit log of the voice commands (optional):** with `audit.enabled` every turn and confirmation adds one line (request id, event, intent, outcome, how the confirmation went, whether the voice was verified, and the person as a keyed hash or, if the site asks, by name) to a file with a size ceiling and rotation (`maxBytes`, `maxFiles`); the transcript, the locale, audio, voice vectors and addresses are never written. `GET /v1/voice/audit?limit=N` gives the server the last records (service token required). A record that cannot be written never stops a command.
- **Alerts read aloud:** `POST /v1/voice/alert` turns the `speak` text of the system status and the verdicts of the anomaly detector into the sentence to say, in the eight languages, and says whether to say it now: nothing is spoken until `alerts.enabled`, an alert below `alerts.minSeverity` is not, and the same alert is not repeated inside `alerts.repeatSeconds`. The sound is made by the device.
- 60 new tests of these features and of their configuration.

## [0.2.1] - The four spoken commands are understood in the eight languages, the whole chain is tested with synthetic audio and GET /metrics answers in the Prometheus format

- **The four spoken commands are understood in the eight languages of the project.** Start a mission, stop, status and go home are recognised in English, Spanish, German, French, Italian, Portuguese, Japanese and Chinese, whatever the `locale` of the turn is (`intent_languages.py`). A phrase is a command only when it says the whole command, and everyday words that are also prepositions ("para" in Spanish and Portuguese) are never a stop by themselves. Every language has its words of negation: "no pares", "ne t'arrête pas", "止めないで" are answered with a request to say it again, never as the command they deny. The English rules are unchanged.
- **The whole chain is tested with synthetic audio and no recognizer:** a recording made of tones, silence and a constant hum is cut by the voice detector into utterances, a stand-in recognizer says what each one was, and the gateway answers: status at once, a stop with priority and no confirmation, a movement held for the confirmation of the primary device, a movement heard with low confidence asked again, a negated or two-command sentence never run, and the speech over a hum found with the gate relative to the noise. A real speech recognizer is still not part of this repository.
- **`GET /metrics` in the text format of Prometheus:** voice turns by the intent that was understood (the four commands, or `none`), the turns that asked for the confirmation of the primary device, the confirmations checked and the requests refused (no token, too many requests, malformed, too large), with the version and the uptime. It is behind the token when the gateway has one (`/health` stays open). What a person said is never a metric: no transcript, request id, subject or address, and the only label that comes from a turn is one of a closed list.
- 7 new tests of the chain, 7 of the metrics and 69 of the languages; the count in the README is the real one again.

## [0.2.0] - Replies in the language of the client and the risk level of each spoken action read from a file

- **Replies are made in the language of the client:** the text of every reply is composed in English, Spanish, German, French, Italian, Japanese, Chinese or Portuguese according to the `locale` of the voice turn (any other locale gets English). The reply also carries `messageCode`, `messageParams` and `textLanguage`, so that a client can compose the sentence itself. The sentences of the eight languages live in `messages.py`.

- **The risk level of each spoken action is read from a file:** a status request is informative and a stop is answered at once, while starting a mission and going home are movements that always need a confirmation (the restrictive default). `HYDRA_UMC_VOICE_UI_RISK_FILE` (default `/etc/hydra-umc/voice-ui-risk.json`) names a table that can only make this stricter, for example asking to confirm a status request or a stop; an entry that lowers an action, an unknown name and a broken file are ignored and the default stays. The older `HYDRA_UMC_VOICE_UI_STOP_REQUIRES_CONFIRMATION` still raises the stop. Example in `deploy/voice-ui-risk.json.example`.

## [0.1.9] - Block by block voice detection, a minimum confidence and the transcript set by the server, and the universal README

- **Voice activity detection can run block by block:** `StreamingVad` takes samples of any block size and gives back each voice segment as soon as it ends (the same segments as the whole-clip detector for a fixed gate, tested with block sizes from one sample to the whole clip, mono and stereo); `analyze-audio --stream` reads a file one block at a time so its memory does not grow with the recording. With a noise-relative gate the floor is a running estimate. Tested; not run on a live microphone.
- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree.

- **The Server can set the transcript and the minimum confidence for each turn.** A turn may carry `options` (`includeHeardText`, `minConfidence`), which the Server fills from what an administrator saved in Server Admin; the environment of this service still wins, a turn without `options` behaves as before, and a bad value is refused with a 400. Documented in `docs/WATCH_VOICE_GATEWAY.md`. 14 new tests.
- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.
- **A movement heard with low confidence is not accepted.** A turn may carry `confidence` (0 to 1, from the speech recognizer); a request to start a mission or go home below `HYDRA_UMC_VOICE_UI_MIN_CONFIDENCE` (default 0.6, 0 switches it off) is answered with a request to repeat it, with no intent and no confirmation token. A stop and a status request are never held back. Documented in `docs/WATCH_VOICE_GATEWAY.md`. 5 new tests.
- **A voice gate relative to the noise.** `analyze-audio --noise-ratio R` (and `detect_voice_segments(noise_ratio=R)`) uses R times the background noise of the clip as the gate instead of the fixed 500, so a recording with a constant hum is not read as speech; `--threshold` sets the fixed gate. 5 new tests.
- **The reply no longer repeats what was said.** The interpretation of a reply lists only the rules that matched; the transcript (`heardText`, `normalizedText`) is added only when the server sets `HYDRA_UMC_VOICE_UI_INCLUDE_HEARD_TEXT=1`, because what a person said is personal data. The README in the eight languages and `SECURITY.md` say so, and the README states that the rules understand English only and that the `locale` of a turn is checked but not used. 3 new tests.

## [0.1.8] - A spoken stop is no longer held back by a confirmation and one client cannot fill the used-confirmation list any more

- **A confirmation is for the person who asked, and a confirmed result can be verified.** A turn may name its `subject` (HYDRA-UMC-SERVER passes the signed-in user); the signed token carries it and confirms only for that subject, and a refusal does not use the token up. A confirmed result now has `subject`, `confirmedAtUtc` and `nonce`, and an HMAC-SHA256 `signature` when `HYDRA_UMC_VOICE_UI_RESULT_KEY` is set (the server checks it). `HYDRA_UMC_VOICE_UI_REQUIRE_SUBJECT=1` also refuses a turn or a confirmation that names nobody (off by default).
- **A spoken stop is no longer held back by a confirmation.** By default a stop request is answered at once with no confirmation token and `priority: safety-stop` in the reply (it still never replaces the physical E-STOP); starting a movement is confirmed as before. The new server setting `HYDRA_UMC_VOICE_UI_STOP_REQUIRES_CONFIRMATION=1` brings the confirmation of a stop back.
- **One client cannot fill the used-confirmation list any more**: the HTTP service limits the requests of each client address to 120 a minute (`HYDRA_UMC_VOICE_UI_RATE_PER_MINUTE`; 0 turns it off; a bad value stops the service with a clear message) and answers `429` with `retryAfterSeconds` past it; the addresses remembered are bounded too. The used-token list holds 16384 nonces instead of 4096. Before, a holder of the bearer token could issue and confirm 4096 tokens inside their 30 seconds and make every legitimate confirmation wait.
- **`parse-intent` shows what the gateway would do**: it uses the same `classify_intent()` (normalised text, every rule checked) and says when the text is negated or ambiguous, where it used to apply the older first-match-wins parser to the raw text and give a different answer.
- 8 new tests (169 in all).
- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.

## [0.1.7]

- Maturity is functional: nothing here has been verified on real hardware yet.
- The READMEs say, in the eight languages, what is planned and what has only been tested against fakes, emulators or fixtures, and carry a short safety and security status note.

## [0.1.6] - Negations spelled the way recognizers write them

- **Intent parser:** a negation was only recognized in a few exact spellings, so "don't start mission alpha" written with a typographic apostrophe (the form phone keyboards and many recognizers produce), "shouldn't", "wouldn't", "won't", "isn't" or a plain "no" still produced a confirmation token for the command it denied. All apostrophe variants are now read as a plain one, any "...n't" contraction and "no"/"wont" count as negations, and the reply asks the operator to rephrase.
- 76 new tests (161 in all): negation spellings, hostile HTTP bodies and bearer forms, request-field limits, junk confirmation tokens, stereo and degenerate audio, and the serve command.

## [0.1.5] - Negations, mission ids, lighter audio and a quiet, bounded HTTP handler

- **Intent parser:** a negated command ("do not start the mission", "never start mission 5", "don't stop") is no longer turned into the command it denies: the reply asks the operator to rephrase and carries no confirmation token. "start" must now be within three words of "mission", and a filler word is no longer taken as the mission id ("start the mission now" has no id).
- **Audio:** a decoded clip stays in a compact 16-bit array instead of a tuple of Python integers (about 18 times less memory for a long clip, which used to risk the service's memory ceiling).
- **CLI:** `analyze-audio` on an unsupported WAV (8-bit, oversized) reports the error and exits 1 instead of ending with a traceback.
- **HTTP service:** a client that connects and sends nothing is dropped after 15 seconds, and the handler no longer prints a line per request.
- **Hardening and manifest:** the systemd unit gets `PrivateDevices=true`, and the manifest no longer lists speech-to-text and text-to-speech technologies that do not exist yet.
- **Docs:** the CLI reference shows the current version and the real default port 8091 and no longer speaks of streaming, the Dockerfile comment names the real function, and the Watch gateway document says the confirmation relay in the Server is pending and that only English rules exist (85 tests).

## [0.1.4] - Confirmation tokens are signed and accepted once

- **Signed confirmation tokens:** the `confirmationToken` that confirms a stop, a mission start or a go-home is now signed with HMAC-SHA256 under a server key (`HYDRA_UMC_VOICE_UI_CONFIRM_SECRET`, at least 16 characters; without it a random key is made per process and a restart only makes a pending confirmation ask to be repeated). The old token was a SHA-256 prefix of its own content with no secret, so anyone who knew the format could build a valid confirmation for any intent.
- **Accepted once:** each token carries a random nonce and `POST /v1/voice/confirm` accepts it a single time; a second use is `invalid` ("already used"). An expired replay is still reported as `expired`. The list of used nonces is in memory, pruned as tokens expire and capped at 4096; when it is full new confirmations are refused instead of old ones forgotten.
- `deploy/voice-ui.env.example` gains the key, which the OS installer fills with a random value like the other device secrets. `docs/WATCH_VOICE_GATEWAY.md` describes the new token. 7 new tests (80 in all): a forged token built the old way, single use, a replay after expiry, distinct tokens for the same action, a key change, the bounded list, and the minimum key length.

## [0.1.3] - Interpretation record

- Every assistant reply now carries an interpretation block: the text as heard, the text after normalization and the names of every rule that matched, so a later action can be traced back to what was said. Interpreting a request still never authorizes it.

## [0.1.2] - Bounded confirmation validity, and a real Dockerfile

- **A confirmation dialog with a real validity window and a separate result** -
  `requires_confirmation: true` used to be a bare boolean with no real
  validity window: nothing stopped a late or replayed confirmation
  response from authorizing a now-outdated action. `gateway.py` gains
  `PendingConfirmation` - a self-describing, checksummed
  `confirmationToken` naming the exact intent + entities it was issued
  for, riding along on every reply that `requiresConfirmation`. New
  `confirm_pending_action()` and `POST /v1/voice/confirm` report a real,
  separate `confirmation_result` (`confirmed`/`expired`/`invalid`, never
  a bare boolean) - `confirmed` only within a real 30s validity window
  (mirrors HYDRA-UMC-SAFETY-ZONES' own calibration/observation freshness
  convention: a future-timestamped token fails safe too, never treated
  as extra-fresh). This gateway keeps no server-side session store: the
  token itself carries everything needed to verify it, so a changed
  parameter (a different mission, a different robot) always mints its
  own distinct token - an old one, even if genuinely confirmed, can
  never be mistaken for authorizing a different, newer request. 14 new
  tests.
- **New `tests/test_http_service.py`** (18 tests) - found during a
  code-quality review: `http_service.py` - the
  real authenticated Watch HTTP gateway (bearer-token check, body-size
  limiting, error mapping) - had zero dedicated test coverage, unlike
  every other module in this repo, and the one related CLI test only
  covered "port already in use", not real request/response behavior.
  Real end-to-end tests against a live `VoiceGatewayServer`: token
  required/accepted/rejected, `GET /health` never gated, a real
  `POST /v1/voice/turn` round trip reaching the real intent classifier,
  a malformed body, an invalid `VoiceTurn` shape, an oversized body, and
  - over a real raw socket, since `urllib` always sends one - a genuinely
  missing `Content-Length`.
- **`.github/workflows/ci.yml`** - the real `tests/` pytest suite is now
  actually installed and run in CI, matching the fix already landed in
  sibling repos this session. This repo's own baseline workflow only ever
  compile-checked (`py_compile`) `.py` files - it never ran `pytest`, so a
  regression in `tests/` could be merged without CI ever failing. CI-only
  fix, no runtime code changed, no version bump.
- **New `Dockerfile`**, closing the real gap HYDRA-UMC-COGNITIVE-NODE's
  own `docker-compose.yml` named ("do not have published Dockerfiles
  yet"). Same `--host`/`--port` CLI the real CM5 systemd unit
  (`systemd/hydra-umc-voice-ui.service`) already runs, bound to
  `0.0.0.0` instead of `127.0.0.1` - a container's own network namespace
  is the real isolation boundary here, not the loopback bind, and
  `127.0.0.1` inside a container would be unreachable from
  HYDRA-UMC-COGNITIVE-NODE's own container over the compose network.
  Binding beyond loopback still requires a real `HYDRA_UMC_VOICE_UI_TOKEN`
  at run time - `http_service.py`'s own `open_gateway()` already refuses
  otherwise, by design, and this image does not bake one in. Non-root.
  Not build-tested (no Docker runtime on this dev machine) - every
  path/flag matches the one already verified live on the real CM5.

## [0.1.1] - Fixed a real entity-dropping bug in the ambiguity-aware classifier

- **Real bug fixed in `intent.py`**: `normalize_text()` stripped "robot" as
  a filler word before `classify_intent()` (the ambiguity-aware path
  `gateway.py`'s `process_voice_turn()` actually calls in production)
  matched its rules. The STATUS rule's own pattern requires the literal
  word "robot" to capture `robot_id` ("status of robot 3") - stripping it
  first silently destroyed that entity: `classify_intent("status of robot
  42")` returned `entities={}` where the legacy `parse_intent()` (which
  never normalizes) still correctly returned `{"robot_id": "42"}`. A real
  Watch user asking "what is the status of robot 42" got a STATUS reply
  that no longer said which robot. No rule pattern needs "robot" stripped
  to match - every rule already searches rather than requires an exact
  match, so a vocative "hey robot, stop" still classifies correctly with
  "robot" left in. New regression tests in `test_intent.py`/
  `test_gateway.py`; the existing `test_status_turn_...` gateway test
  never asserted on `entities`/reply text, so this shipped untested.
- `audio.load_wav()` now enforces a bounded v0 PCM input contract: 16 MiB of
  decoded PCM and 300 seconds by default. Header metadata is validated before
  frame data is read, so a large recording is rejected deterministically
  instead of consuming an unbounded amount of process memory.
- `assistant_reply.visualState` - a bounded, additive Watch display hint for
  acknowledgement, clarification, confirmation-required and warning states.
  It never claims live robot state and it never authorizes a physical action.
- `systemd/hydra-umc-voice-ui.service` and `deploy/voice-ui.env.example` - a
  loopback-only CM5 service boundary. HYDRA-UMC-SERVER owns the matching token
  and is the only production caller; the gateway still receives recognised
  text only and never actuates a robot.
- `gateway.py` - bounded `voice_turn` validation and a deterministic,
  non-actuating policy that translates the existing intent parser output into
  Watch-compatible `assistant_reply` messages. Motion-related requests are
  explicitly marked `requiresConfirmation`; no request controls a robot.
- `http_service.py` and `serve` - a stdlib HTTP gateway with `GET /health`
  and authenticated `POST /v1/voice/turn`. Binding beyond localhost refuses
  to start unless `HYDRA_UMC_VOICE_UI_TOKEN` is provided.
- `docs/WATCH_VOICE_GATEWAY.md` and gateway contract tests, including a real
  local HTTP request that proves an absent Bearer token is rejected.

## [0.1.0] - Resolved the real port collision with HYDRA-UMC-JOB-DISPATCHER

- **Default port moved 8090 -> 8091.** [0.0.8] flagged, but deliberately
  did not fix, that this gateway's default port was identical to
  HYDRA-UMC-JOB-DISPATCHER's own default - a real problem if both are
  ever deployed on the same CM5 host. Changed here across every real
  reference: `main.py`'s `serve --port` default,
  `systemd/hydra-umc-voice-ui.service`'s `ExecStart`,
  `hydra-umc.project.json`'s `service.port` (the field
  HYDRA-UMC-SERVER's ecosystem live-status probe reads),
  `docs/CLI_REFERENCE.md` and `docs/WATCH_VOICE_GATEWAY.md`.
  HYDRA-UMC-OS's own provisioning/deployment-contract files and
  HYDRA-UMC-SERVER's `docs/REMOTE_API.md` are updated in their own repos'
  matching commits.

## [0.0.9] - Fixed a real version-mirror drift

- **`src/hydra_umc_voice_ui/__init__.py`**'s `__version__` had fallen one
  real build behind `pyproject.toml`/the manifest - running only
  `bump_manifest_version.py` (which only touches its declared
  `native_version.file`, pyproject.toml) without this repo's separate
  `bump_version.py` (the one that keeps `__init__.py` mirrored) leaves
  the two drifting apart. Fixed via the real, intended sequence
  (`bump_version.py` then `bump_manifest_version.py --sync`).

## [0.0.8] - Real ecosystem live-status opt-in

- **`hydra-umc.project.json`** declares its real `service.port` (8090)
  and `health_path` (`/health`) - HYDRA-UMC-SERVER's ecosystem status
  endpoint now does a real HTTP GET against it (expecting 2xx) instead
  of only reporting static manifest metadata. Honest note surfaced while
  doing this across the ecosystem: this default port (8090) is identical
  to HYDRA-UMC-JOB-DISPATCHER's own default - not evaluated here whether
  both are ever expected to run on the same host; flagging it as a real
  fact worth checking before both are deployed together, not fixing it
  as part of this manifest-only change.

## [0.0.7] - Clean CLI errors for two unhandled real-input failures

- **`analyze-audio` on a corrupt/invalid WAV file** (`main.py`'s
  `_run_analyze_audio()`) - `audio.py`'s `load_wav()` opens the file with
  the stdlib `wave` module, which raises `wave.Error` (or `EOFError` on a
  truncated header) for anything that isn't a valid PCM WAV. Neither is an
  `OSError` subclass, so neither was caught anywhere in the call chain -
  a real corrupt recording (once a real microphone starts producing
  files, not just this repo's own hand-written test fixtures) surfaced as
  a raw traceback instead of the same clean `ERROR: ...` + exit code 1
  this function already used for a missing file.
- **`serve` on a port already in use** (`main.py`'s `_run_serve()`) - only
  `ValueError` (the missing-token-on-non-loopback-bind case) was caught
  around `create_voice_gateway()`. `ThreadingHTTPServer.__init__` does the
  real `bind()`/`listen()` and raises a plain `OSError` when the port is
  already taken; unhandled, that showed up as a raw Python traceback in
  the CM5 systemd (`Restart=on-failure`) logs instead of a diagnosable
  error. Now caught alongside the existing `ValueError` handling and
  reported the same way.
- Both were found during internal testing, not from a user report.

- 2 new regression tests (`test_cli.py`) = 32 total: `analyze-audio`
  against a real invalid WAV file (plain text saved with a `.wav`
  extension) asserting a clean error and exit code 1 instead of a
  traceback, and `serve` started against a port a raw socket already has
  bound and listening, asserting the same clean failure instead of one.

## [0.0.6] - Ambiguity-aware intent classification, real text normalization

- **Real intent normalization** (`intent.py`'s `normalize_text()`) - Unicode NFKC (collapses compatibility forms a real speech-to-text transcript can emit, e.g. full-width Latin letters, to their ordinary ASCII equivalent), punctuation-noise stripping, and common filler-phrase removal ("please", "could you", ...), applied before classification so a transcript that's semantically identical to a known command is never treated as an honest non-match just because of how it was encoded or phrased.
- **Real ambiguous-command detection** (`intent.py`'s `classify_intent()`/`IntentClassification`, new) - checks every rule (not first-match-wins like the existing `parse_intent()`, left untouched) and reports every one that genuinely matches. `gateway.py`'s `process_voice_turn()` now uses it: a real transcript matching more than one known command (e.g. one containing both "stop" and "status") gets a real, distinct clarification reply instead of being silently resolved to whichever rule happens to be declared first - the exact failure mode this gateway exists to prevent for a real motion command.
- 10 new tests (`test_intent.py`, `test_gateway.py`) = 30 total, including a concrete ambiguous transcript, real NFKC full-width-Unicode normalization, and the gateway's new end-to-end ambiguous-turn rejection. `parse_intent()` and the existing motion-confirmation policy (`requiresConfirmation`, already real) are unchanged - this is a purely additive safety improvement.

## [0.0.5] - Real v0 audio front-end + rule-based intent parsing
- `audio.py` - real, stdlib-only 16-bit PCM WAV loading (`wave` + `array`,
  no numpy) and energy-gate voice-activity detection
  (`detect_voice_segments()`): splits a clip into real frames, computes
  each frame's real RMS energy, and merges consecutive frames above a
  threshold into voice segments. A real signal-processing primitive a
  future Whisper/Hailo-10 STT step would consume - not transcription
  itself.
- `intent.py` - a real, rule-based intent/entity parser
  (`parse_intent()`) over a small real voice-command vocabulary
  (`start mission [<id>]`, `stop`/`halt`/`abort`, `status [of robot
  <id>]`, `go home`). Honestly rule-based, not a trained NLU model - the
  same reasoning as the sibling HYDRA-UMC-DOCS-QA's real TF-IDF index
  instead of an embedding model: a real, testable kernel today that a
  future ML-based classifier can replace behind the same
  `parse_intent()` contract. Text outside the rule set returns `None`,
  an honest miss, never a guessed intent.
- `main.py` - two new subcommands: `analyze-audio <file.wav>` (prints
  real sample rate/channels/duration/RMS energy/detected voice
  segments) and `parse-intent "<text>"` (prints the real matched intent
  + entities, or an honest no-match). Bare invocation is unchanged:
  identity/version/role.
- 16 new real tests (`tests/`) - real WAV fixtures written via `wave`
  (silence and a real sine tone), VAD correctness (a tone between two
  silent spans is detected as exactly one segment, pure silence detects
  none), intent-parsing coverage for every rule plus an unmatched-text
  case, and a real end-to-end CLI round-trip for both subcommands.

- Proactively reconfigures `stdout`/`stderr` to UTF-8 with a safe
  replace-on-error fallback in `main()`, before printing anything -
  applied up front after the same real bug (`UnicodeEncodeError` on a
  Windows `cp1252` console) was found and fixed live in the sibling
  HYDRA-UMC-DOCS-QA this same session.

## [0.0.3]
- Copyright/license header on every source file and build/run script.
- `CHANGELOG.md` (this file).
- Extended documentation across `README.md` and its 4 translations:
  advanced technical/architecture section, detailed build/run
  troubleshooting, and a full "Related Projects" section.

- Inline comments explaining the *why* behind non-obvious decisions
  (versioning scheme, src-layout, why this child has no hardware/
  firmware/os/models of its own).

## [0.0.0]
- Initial Python scaffolding: `pyproject.toml` (setuptools, src-layout),
  `src/hydra_umc_voice_ui/__init__.py` + `main.py` (real entry point -
  prints identity/version/role, exits 0).
- `bump_version.py` - version bump applied to
  `pyproject.toml` and mirrored into `__init__.py`.
- `build.sh` / `build.bat` - create/activate a venv, install the package
  editable, verify it compiles and imports.
- `run.sh` / `run.bat` - run the entry point.
