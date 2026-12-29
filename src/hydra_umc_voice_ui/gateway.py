# =============================================================================
# HYDRA-UMC-VOICE-UI - Safe Watch voice-turn gateway contract
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Bounded text-to-intent gateway shared by the Watch cognitive flow.

This v0 endpoint deliberately accepts already-recognized text, not raw audio,
and never sends a physical command. It is a real, deterministic hand-off from
the watch contract to the existing intent parser; an authenticated Server /
Semantic Planner integration can replace the response policy without changing
the wire shape.

("Diálogo de confirmación con vigencia y resultado separado"): a real
confirmation gains its own bounded validity window (`PendingConfirmation`),
not just a boolean `requires_confirmation` flag. This gateway stays
deliberately stateless (no server-side session store) - `PendingConfirmation`
is instead a self-describing, HMAC-signed, single-use token the client
(Watch) holds onto and echoes back on the confirming turn, exactly the same "the client
carries correlation" shape `to_payload()` already uses elsewhere. Solves
this project's own literal acceptance test: a late/replayed confirmation response
can only ever confirm the EXACT action (intent + entities) it was issued
for, at the moment it was issued for it - never "whatever is currently
pending" (there is no such shared, mutable state to accidentally target),
and never past its own real expiry.
"""
from __future__ import annotations

from typing import Any

import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
import re

from .confirmation_proof import ask_autonomy, load_node_token, load_proof_key, proof_identifier, sign_proof
from .messages import language_of, message
from .intent import (
    INTENT_GO_HOME,
    INTENT_QUERY_ERROR,
    INTENT_QUERY_NODE,
    INTENT_START_MISSION,
    INTENT_STATUS,
    INTENT_STOP,
    Intent,
    IntentClassification,
    classify_intent,
    normalize_text,
)
from .queries import DocsQaClient
from .risk import LEVEL_MOVEMENT, RiskTable, load_risk_table
from .speaker import SpeakerStore
from .suggestion import ACCEPTED, DECLINED, Suggestion, answer_suggestion, suggest
from .voice_config import VoiceConfig, WakeConfig, load_voice_config

MAX_TRANSCRIPT_LENGTH = 500
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

# how long a real pending confirmation stays valid after being
# issued. Long enough for a human to actually hear the prompt and
# respond, short enough that a stale/replayed confirmation response
# arriving much later can never authorize a now-outdated action.
CONFIRMATION_VALIDITY_SECONDS = 30.0

MIN_CONFIRMATION_SECRET_LENGTH = 16
# a token is accepted once; this bounds the memory the used-token list may take (about 100 bytes each). One client
# cannot fill it: the HTTP service limits how many requests an address may make a minute (ratelimit.py).
MAX_USED_CONFIRMATIONS = 16384


STOP_CONFIRMATION_ENV = "HYDRA_UMC_VOICE_UI_STOP_REQUIRES_CONFIRMATION"


def stop_requires_confirmation_default(environ: dict[str, str] | None = None) -> bool:
    """Whether a spoken stop must be confirmed (server setting; off unless the variable is exactly "1").

    A stop is never held back by default: confirming is for starting a movement, and a command to stop that waits for a second
    answer can arrive too late. A deployment that prefers to confirm it can switch it on."""
    env = os.environ if environ is None else environ
    return env.get(STOP_CONFIRMATION_ENV, "").strip() == "1"


MIN_CONFIDENCE_ENV = "HYDRA_UMC_VOICE_UI_MIN_CONFIDENCE"
DEFAULT_MIN_CONFIDENCE = 0.6


def min_confidence_default(environ: dict[str, str] | None = None) -> float:
    """How sure the speech recognizer must be before a request that starts a movement is accepted (server setting).

    Only a turn that carries a `confidence` is checked, and a stop is never held back by it. The value is a number from
    0 to 1; 0 switches the check off. A value that is not a number from 0 to 1 is ignored and the default (0.6) stays,
    so a typing mistake never silently opens the check."""
    env = os.environ if environ is None else environ
    raw = env.get(MIN_CONFIDENCE_ENV, "").strip()
    if not raw:
        return DEFAULT_MIN_CONFIDENCE
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_MIN_CONFIDENCE
    return value if 0.0 <= value <= 1.0 else DEFAULT_MIN_CONFIDENCE


HEARD_TEXT_ENV = "HYDRA_UMC_VOICE_UI_INCLUDE_HEARD_TEXT"


def include_heard_text_default(environ: dict[str, str] | None = None) -> bool:
    """Does a reply carry the transcript it was made from (server setting; off unless the variable is exactly "1")?

    What a person said is personal data, and a reply travels through proxies and phone logs that have no need of it. By default
    the interpretation of a reply lists only the rules that matched; a deployment that wants the transcript in the reply (to show
    "I heard ...") can switch it on."""
    env = os.environ if environ is None else environ
    return env.get(HEARD_TEXT_ENV, "").strip() == "1"


ACTIVATION_MODES = ("push_to_talk", "wake_word")
MAX_VOICE_VECTOR_LENGTH = 512
SUBJECT_PATTERN = re.compile(r"^[A-Za-z0-9_.@:+-]{1,128}$")
REQUIRE_SUBJECT_ENV = "HYDRA_UMC_VOICE_UI_REQUIRE_SUBJECT"
RESULT_KEY_ENV = "HYDRA_UMC_VOICE_UI_RESULT_KEY"
MIN_RESULT_KEY_LENGTH = 16


def require_subject_default(environ: dict[str, str] | None = None) -> bool:
    """Must every turn and every confirmation name who asked (server setting; off unless the variable is exactly "1")?

    When a turn names its subject (the server that relays it passes the signed-in user) the confirmation is bound to that subject
    whatever this says. Switching this on also refuses a turn or a confirmation that names nobody."""
    env = os.environ if environ is None else environ
    return env.get(REQUIRE_SUBJECT_ENV, "").strip() == "1"


def result_key(environ: dict[str, str] | None = None) -> bytes | None:
    """The key that signs a confirmed result so the server that relays it can check it (None: results are not signed).

    HYDRA_UMC_VOICE_UI_RESULT_KEY, 16 characters or more, the same value the relaying server holds. It is not the key of the
    confirmation tokens, which never leaves this process."""
    env = os.environ if environ is None else environ
    configured = env.get(RESULT_KEY_ENV, "")
    if not configured:
        return None
    if len(configured) < MIN_RESULT_KEY_LENGTH:
        raise ValueError(f"{RESULT_KEY_ENV} must be at least {MIN_RESULT_KEY_LENGTH} characters")
    return configured.encode("utf-8")


PROOF_KEY_ENV = "HYDRA_UMC_VOICE_UI_PROOF_KEY_FILE"
PROOF_SUBJECT_ENV = "HYDRA_UMC_VOICE_UI_PROOF_SUBJECT"
PROOF_VALIDITY_MS = 30_000
COGNITIVE_URL_ENV = "HYDRA_UMC_VOICE_UI_COGNITIVE_URL"
COGNITIVE_TOKEN_FILE_ENV = "HYDRA_UMC_VOICE_UI_COGNITIVE_TOKEN_FILE"


def proof_subject(entities: dict[str, str] | None, environ: Mapping[str, str] | None = None) -> str:
    """The robot a spoken request names, else the id of the installation."""
    env = os.environ if environ is None else environ
    named = (entities or {}).get("robotId") or (entities or {}).get("robot")
    return proof_identifier(str(named or env.get(PROOF_SUBJECT_ENV, "").strip() or "installation"))


def cognitive_node_refusal(request_id: str, entities: dict[str, str] | None, proof: dict[str, object] | None,
                           environ: Mapping[str, str] | None = None) -> str | None:
    """None when no cognitive node is configured or when it allows the confirmed request; else why it is not honoured."""
    env = os.environ if environ is None else environ
    url = env.get(COGNITIVE_URL_ENV, "").strip()
    if not url:
        return None
    try:
        token = load_node_token(env.get(COGNITIVE_TOKEN_FILE_ENV, "").strip())
    except ValueError as error:
        return str(error)
    allowed, why = ask_autonomy(url, token, source="voice-ui", kind="intent", action_id=proof_identifier(request_id),
                                subject_id=proof_subject(entities, env), proof=proof)
    return None if allowed else why


def confirmation_proof_of(request_id: str, entities: dict[str, str] | None, operator: str, now: datetime, environ: dict[str, str] | None = None) -> dict[str, object] | None:
    """The ConfirmationProof of a confirmed spoken request (None without a key file): the request id as the action, the robot it names (else the id of the
    installation) as the subject. A key file that cannot be used raises ValueError."""
    env = os.environ if environ is None else environ
    path = env.get(PROOF_KEY_ENV, "").strip()
    if not path:
        return None
    approved = int(now.timestamp() * 1000)
    return sign_proof(load_proof_key(path), kind="voice", action_id=proof_identifier(request_id), subject_id=proof_subject(entities, env),
                      operator=proof_identifier(operator or "unnamed"), approved_at_ms=approved, expires_at_ms=approved + PROOF_VALIDITY_MS,
                      approval_id=secrets.token_hex(16))


SIGNED_FIELDS = ("type", "status", "requestId", "intent", "subject", "confirmedAtUtc", "nonce")


def sign_result(payload: dict[str, object], key: bytes) -> str:
    """HMAC-SHA256 (hex) over the canonical JSON (keys sorted, no spaces, UTF-8) of the fields in SIGNED_FIELDS.

    Only what states the confirmation is signed, never the free text of the reason or the age, so a verifier in another language
    rebuilds exactly the same bytes."""
    body = {name: payload[name] for name in SIGNED_FIELDS if name in payload}
    raw = json.dumps(body, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hmac.new(key, raw, hashlib.sha256).hexdigest()


def _load_confirmation_secret() -> bytes:
    """The key that signs confirmation tokens. `HYDRA_UMC_VOICE_UI_CONFIRM_SECRET`
    pins it (so tokens survive a restart or a second worker); without it a random
    key is made per process, which is enough for a 30 second token - a restart only
    makes a pending confirmation ask to be repeated."""
    configured = os.environ.get("HYDRA_UMC_VOICE_UI_CONFIRM_SECRET", "")
    if not configured:
        return secrets.token_bytes(32)
    if len(configured) < MIN_CONFIRMATION_SECRET_LENGTH:
        raise ValueError(
            f"HYDRA_UMC_VOICE_UI_CONFIRM_SECRET must be at least {MIN_CONFIRMATION_SECRET_LENGTH} characters"
        )
    return configured.encode("utf-8")


_confirmation_secret = _load_confirmation_secret()
_used_confirmations: dict[str, datetime] = {}
_used_lock = threading.Lock()


def set_confirmation_secret(secret: bytes | None) -> None:
    """Replace the signing key (tests, or a host that manages the key itself);
    `None` makes a fresh random one. Tokens signed with the old key stop verifying."""
    global _confirmation_secret
    _confirmation_secret = secret if secret else secrets.token_bytes(32)


def _sign(raw: bytes) -> str:
    return hmac.new(_confirmation_secret, raw, hashlib.sha256).hexdigest()[:32]


def _consume_confirmation(pending: "PendingConfirmation", now: datetime) -> str | None:
    """Marks a confirmation as used. Returns why it cannot be used, or None when
    this is its first and only use."""
    with _used_lock:
        for nonce, expires in list(_used_confirmations.items()):
            if expires < now:
                del _used_confirmations[nonce]
        if pending.nonce in _used_confirmations:
            return "this confirmation was already used - repeat the original request to get a new one"
        if len(_used_confirmations) >= MAX_USED_CONFIRMATIONS:
            return "too many confirmations in flight - repeat the request in a moment"
        _used_confirmations[pending.nonce] = pending.issued_at + timedelta(seconds=CONFIRMATION_VALIDITY_SECONDS)
    return None


def encode_suggestion(suggestion: Suggestion) -> str:
    """The question that was asked as a signed token the client sends back with its answer: the gateway keeps no session, so the
    question travels with the client (same key and format as a confirmation token) and carries its own session and expiry."""
    payload = {
        "session": suggestion.session_id,
        "intent": suggestion.intent_name,
        "phrase": suggestion.phrase,
        "expiresAtUtc": suggestion.expires_at.astimezone(timezone.utc).isoformat(),
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return f"{base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')}.{_sign(raw)}"


def decode_suggestion(token: object) -> Suggestion | None:
    """The question inside a token, or None when it is malformed or was not signed by this gateway. Never raises."""
    if not isinstance(token, str) or "." not in token or len(token) > 1024:
        return None
    body, _, signature = token.rpartition(".")
    try:
        raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        if not hmac.compare_digest(_sign(raw), signature):
            return None
        decoded = json.loads(raw)
        return Suggestion(str(decoded["session"]), str(decoded["intent"]), str(decoded["phrase"]), datetime.fromisoformat(decoded["expiresAtUtc"]))
    except (binascii.Error, ValueError, KeyError, TypeError):
        return None


class VoiceTurnValidationError(ValueError):
    """Raised when untrusted Watch input fails the public wire contract."""


class ConfirmationError(ValueError):
    """raised when a confirmation token is malformed, tampered with,
    or otherwise cannot be trusted enough to even check its expiry."""


@dataclass(frozen=True)
class PendingConfirmation:
    """this project's own real, bounded confirmation record. `entities` is stored
    as a sorted tuple of pairs (not a dict) so equality/encoding stay
    deterministic regardless of the source dict's own insertion order.
    """

    request_id: str
    intent_name: str
    entities: tuple[tuple[str, str], ...]
    issued_at: datetime
    nonce: str = field(default_factory=lambda: secrets.token_hex(8))
    # who asked (the signed-in user the relaying server named); empty when nobody was named. A confirmation with a subject
    # confirms only for that same subject.
    subject: str = ""

    @classmethod
    def issue(cls, request_id: str, intent: Intent, now: datetime, subject: str = "") -> "PendingConfirmation":
        return cls(
            request_id=request_id,
            intent_name=intent.name,
            entities=tuple(sorted(intent.entities.items())),
            issued_at=now,
            subject=subject,
        )

    def is_expired(self, now: datetime) -> bool:
        """Mirrors this ecosystem's own established freshness convention
        (HYDRA-UMC-SAFETY-ZONES' calibration.py/observation.py): a
        confirmation timestamped in the future (clock skew) is treated
        as untrustworthy too, never as extra-fresh."""
        age = (now - self.issued_at).total_seconds()
        return age < 0 or age > CONFIRMATION_VALIDITY_SECONDS

    def age_seconds(self, now: datetime) -> float:
        return (now - self.issued_at).total_seconds()

    def encode(self) -> str:
        """A self-describing token signed with HMAC-SHA256 under a server key, so
        only this gateway can mint one: knowing the format (or having seen one)
        is not enough to forge a token for another intent. It carries a random
        nonce, and `confirm_pending_action` accepts each nonce once. Transport
        bearer auth (http_service.py) still decides who may talk to the gateway."""
        payload = {
            "nonce": self.nonce,
            "requestId": self.request_id,
            "intent": self.intent_name,
            "entities": [list(pair) for pair in self.entities],
            "issuedAtUtc": self.issued_at.astimezone(timezone.utc).isoformat(),
        }
        if self.subject:
            payload["subject"] = self.subject
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        body = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        return f"{body}.{_sign(raw)}"

    @classmethod
    def decode(cls, token: str) -> "PendingConfirmation":
        if not isinstance(token, str) or "." not in token:
            raise ConfirmationError("malformed confirmation token")
        body, _, signature = token.rpartition(".")
        try:
            padding = "=" * (-len(body) % 4)
            raw = base64.urlsafe_b64decode(body + padding)
        except (binascii.Error, ValueError) as exc:
            raise ConfirmationError("malformed confirmation token") from exc
        if not hmac.compare_digest(_sign(raw), signature):
            raise ConfirmationError("confirmation token failed its own integrity check")
        try:
            decoded = json.loads(raw)
            return cls(
                request_id=decoded["requestId"],
                intent_name=decoded["intent"],
                entities=tuple((pair[0], pair[1]) for pair in decoded["entities"]),
                issued_at=datetime.fromisoformat(decoded["issuedAtUtc"]),
                nonce=str(decoded["nonce"]),
                subject=str(decoded.get("subject", "")),
            )
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            raise ConfirmationError("malformed confirmation token") from exc


@dataclass(frozen=True)
class VoiceTurn:
    request_id: str
    transcript: str
    locale: str
    subject: str = ""
    # how sure the speech recognizer was of the transcript, from 0 to 1; None when the client does not say
    confidence: float | None = None
    # what the Server asked of this turn (its `options`, set by an administrator); None: the Server said nothing, so the
    # environment of this service, then the built-in default, decide. The environment of this service always wins.
    include_heard_text: bool | None = None
    min_confidence: float | None = None
    # how the person started speaking: "push_to_talk" (a button) or "wake_word" (the device heard the wake word itself); None: not said
    activation: str | None = None
    # the voice of the speaker as a vector of numbers made on the device (never audio); only compared with the enrolled operators when
    # speaker identification is on, and never repeated in a reply, a log or an audit record
    speaker_vector: list[float] | None = field(default=None, repr=False)
    # the token of a question this gateway asked ("did you mean ...?") that this turn answers; only read when `suggestions.enabled`
    suggestion_token: str | None = field(default=None, repr=False)

    @classmethod
    def from_payload(cls, payload: object) -> "VoiceTurn":
        if not isinstance(payload, dict):
            raise VoiceTurnValidationError("request body must be a JSON object")
        if payload.get("type") not in (None, "voice_turn"):
            raise VoiceTurnValidationError("request type must be voice_turn")
        request_id = payload.get("requestId")
        transcript = payload.get("transcript")
        locale = payload.get("locale")
        if not isinstance(request_id, str) or not REQUEST_ID_PATTERN.fullmatch(request_id):
            raise VoiceTurnValidationError("requestId must contain 1-64 letters, digits, _ or -")
        if not isinstance(transcript, str) or not transcript.strip() or len(transcript) > MAX_TRANSCRIPT_LENGTH:
            raise VoiceTurnValidationError(f"transcript must contain 1-{MAX_TRANSCRIPT_LENGTH} characters")
        if not isinstance(locale, str) or not 2 <= len(locale) <= 35:
            raise VoiceTurnValidationError("locale must contain 2-35 characters")
        subject = payload.get("subject", "")
        if subject is None:
            subject = ""
        if not isinstance(subject, str) or (subject and not SUBJECT_PATTERN.fullmatch(subject)):
            raise VoiceTurnValidationError("subject must contain 1-128 letters, digits or . _ @ : + -")
        if not subject and require_subject_default():
            raise VoiceTurnValidationError(f"subject is required ({REQUIRE_SUBJECT_ENV} is on)")
        confidence = payload.get("confidence")
        if confidence is not None and (
            isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0.0 <= confidence <= 1.0
        ):
            raise VoiceTurnValidationError("confidence must be a number from 0 to 1")
        include_heard_text: bool | None = None
        min_confidence: float | None = None
        options = payload.get("options")
        if options is not None:
            if not isinstance(options, dict):
                raise VoiceTurnValidationError("options must be an object")
            heard = options.get("includeHeardText")
            if heard is not None:
                if not isinstance(heard, bool):
                    raise VoiceTurnValidationError("options.includeHeardText must be true or false")
                include_heard_text = heard
            wanted = options.get("minConfidence")
            if wanted is not None:
                if isinstance(wanted, bool) or not isinstance(wanted, (int, float)) or not 0.0 <= wanted <= 1.0:
                    raise VoiceTurnValidationError("options.minConfidence must be a number from 0 to 1")
                min_confidence = float(wanted)
        activation = payload.get("activation")
        if isinstance(activation, dict):
            activation = activation.get("mode")
        if activation is not None and activation not in ACTIVATION_MODES:
            raise VoiceTurnValidationError(f"activation must be one of {', '.join(ACTIVATION_MODES)}")
        suggestion_token = payload.get("suggestionToken")
        if suggestion_token is not None and (not isinstance(suggestion_token, str) or len(suggestion_token) > 1024):
            raise VoiceTurnValidationError("suggestionToken must be text of at most 1024 characters")
        speaker_vector = payload.get("speakerVector")
        if speaker_vector is not None and (
            not isinstance(speaker_vector, list)
            or len(speaker_vector) > MAX_VOICE_VECTOR_LENGTH
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in speaker_vector)
        ):
            raise VoiceTurnValidationError(f"speakerVector must be a list of at most {MAX_VOICE_VECTOR_LENGTH} numbers")
        return cls(
            activation=activation,
            suggestion_token=suggestion_token,
            speaker_vector=None if speaker_vector is None else [float(v) for v in speaker_vector],
            request_id=request_id,
            transcript=transcript.strip(),
            locale=locale,
            subject=subject,
            confidence=None if confidence is None else float(confidence),
            include_heard_text=include_heard_text,
            min_confidence=min_confidence,
        )


@dataclass(frozen=True)
class AssistantReply:
    request_id: str
    text: str
    level: str
    speak: bool
    requires_confirmation: bool
    intent: Intent | None
    # only ever set alongside requires_confirmation=True - the real,
    # bounded pending confirmation the Watch client must echo back
    # (as `confirmationToken`) on the turn that confirms this specific
    # action.
    pending_confirmation: PendingConfirmation | None = None
    # Set to "safety-stop" on a stop request answered without a confirmation, so a consumer can give it priority
    # and translate it into a controlled stop (it never replaces the physical E-STOP).
    priority: str | None = None
    # How the reply was reached, so what happens next can be traced back to
    # what was heard: the text as received, the text the rules actually saw
    # after normalization, and the name of every rule that matched. Present
    # on every reply produced by process_voice_turn().
    interpretation: dict[str, object] | None = None
    # The code of the sentence in `text` and its parameters, and the language the text was made in, so that a client can
    # also compose the sentence itself (messages.py has the eight languages).
    message_code: str | None = None
    message_params: dict[str, str] | None = None
    text_language: str | None = None
    # where an answer from the documentation came from (the citations), only on the answer to a question about a code
    sources: tuple[str, ...] = ()
    # "verified" or "unknown" when the voice of the speaker was checked for this turn (speaker identification on); None otherwise
    speaker: str | None = None
    # a question asked instead of an action ("did you mean status?"): the client sends its token back with the answer
    suggestion: Suggestion | None = None

    @property
    def visual_state(self) -> str:
        """Return a bounded Watch UI hint; it is never a robot-state claim."""

        if self.level == "WARNING":
            return "warning"
        if self.intent is None:
            return "clarification"
        if self.requires_confirmation:
            return "confirmation-required"
        return "acknowledged"

    def to_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "type": "assistant_reply",
            "requestId": self.request_id,
            "text": self.text,
            "level": self.level,
            "speak": self.speak,
            "requiresConfirmation": self.requires_confirmation,
            "visualState": self.visual_state,
        }
        if self.priority is not None:
            payload["priority"] = self.priority
        if self.message_code is not None:
            payload["messageCode"] = self.message_code
            payload["messageParams"] = dict(self.message_params or {})
            payload["textLanguage"] = self.text_language
        if self.intent is not None:
            payload["intent"] = {"name": self.intent.name, "entities": self.intent.entities}
        if self.sources:
            payload["sources"] = list(self.sources)
        if self.speaker is not None:
            payload["speaker"] = {"checked": True, "verified": self.speaker == "verified"}
        if self.interpretation is not None:
            payload["interpretation"] = self.interpretation
        if self.suggestion is not None:
            payload["suggestionToken"] = encode_suggestion(self.suggestion)
            payload["suggestionValiditySeconds"] = max(0, round((self.suggestion.expires_at - datetime.now(timezone.utc)).total_seconds()))
        if self.pending_confirmation is not None:
            payload["confirmationToken"] = self.pending_confirmation.encode()
            payload["confirmationValiditySeconds"] = CONFIRMATION_VALIDITY_SECONDS
        return payload


def process_voice_turn(
    turn: VoiceTurn,
    *,
    now: datetime | None = None,
    stop_requires_confirmation: bool | None = None,
    include_heard_text: bool | None = None,
    min_confidence: float | None = None,
    risk_table: RiskTable | None = None,
    voice_config: VoiceConfig | None = None,
    speakers: SpeakerStore | None = None,
    query_client: DocsQaClient | None = None,
) -> AssistantReply:
    """Parse one Watch request and return an honest, non-actuating reply.

    Uses the ambiguity-aware `classify_intent()` rather than the legacy
    first-match-wins `parse_intent()`: a real transcript that genuinely
    matches more than one known command is a real safety-relevant
    ambiguity - it is never silently resolved to whichever rule happens
    to be declared first, since guessing wrong on a motion command is
    exactly the failure mode this gateway exists to prevent.

    `now` defaults to the real current UTC time - overridable so a test
    can issue a `PendingConfirmation` at a known instant.

    What has to be confirmed depends on the risk level of the action (`risk_table`; default: the file named by
    HYDRA_UMC_VOICE_UI_RISK_FILE, see risk.py): by default a status request and a stop are answered at once and only a
    movement is held for a confirmation; the file can only make this stricter. `stop_requires_confirmation` (default: the
    HYDRA_UMC_VOICE_UI_STOP_REQUIRES_CONFIRMATION setting, off) raises the stop to a movement.

    The interpretation carries the transcript (`heardText`, `normalizedText`) only when `include_heard_text`
    (default: the HYDRA_UMC_VOICE_UI_INCLUDE_HEARD_TEXT setting of this service; when it is not set, the `options` the
    Server sent with the turn; else off) says so.

    A request that starts a movement is not accepted when the turn says how sure the recognizer was (`confidence`)
    and that is below `min_confidence` (default: the HYDRA_UMC_VOICE_UI_MIN_CONFIDENCE setting of this service, else the Server's `options`, else 0.6); a stop and
    a status request are never held back by it.
    """
    if stop_requires_confirmation is None:
        stop_requires_confirmation = stop_requires_confirmation_default()
    # the risk level of each action comes from the configuration file (restrictive default); the older stop setting only raises it
    risk = risk_table if risk_table is not None else load_risk_table()
    if stop_requires_confirmation:
        risk = risk.raised(INTENT_STOP, LEVEL_MOVEMENT)
    # order: the argument, the environment of this service (it wins over the Server), what the Server asked of this turn,
    # the built-in default
    if include_heard_text is None:
        if os.environ.get(HEARD_TEXT_ENV, "").strip() == "" and turn.include_heard_text is not None:
            include_heard_text = turn.include_heard_text
        else:
            include_heard_text = include_heard_text_default()
    if min_confidence is None:
        if os.environ.get(MIN_CONFIDENCE_ENV, "").strip() == "" and turn.min_confidence is not None:
            min_confidence = turn.min_confidence
        else:
            min_confidence = min_confidence_default()
    now = now if now is not None else datetime.now(timezone.utc)
    config = voice_config if voice_config is not None else load_voice_config()
    # the wake word (optional, off by default): the phrase is taken off the start of what was heard
    activated = True
    if config.wake.enabled:
        stripped, activated = _activation(turn, config.wake)
        if stripped != turn.transcript and stripped:
            turn = replace(turn, transcript=stripped)
    classification = classify_intent(turn.transcript)
    stop_won = False
    if config.wake.stop_wins and classification.stop_requested and not (
        classification.is_unambiguous and not classification.negated and classification.matches[0].name == INTENT_STOP
    ):
        # a stop that no negation is next to wins over a far negation and over another command in the same sentence: a stop read wrongly costs nothing
        stop = next(match for match in classification.matches if match.name == INTENT_STOP)
        classification = IntentClassification(matches=(stop,), negated=False, stop_requested=True)
        stop_won = True
    language = language_of(turn.locale)

    def said(code: str, **parameters: str) -> dict[str, Any]:
        """The text of the reply in the language of the turn, and the code that names it."""
        return {
            "text": message(code, turn.locale, **parameters),
            "message_code": code,
            "message_params": {key: str(value) for key, value in parameters.items()},
            "text_language": language,
        }

    interpretation: dict[str, object] = {}
    if include_heard_text:
        interpretation["heardText"] = turn.transcript
        interpretation["normalizedText"] = normalize_text(turn.transcript)
    interpretation["matchedRules"] = sorted({match.name for match in classification.matches})
    if stop_won:
        interpretation["stopWins"] = True
    if not activated:
        # without the wake word nothing is done, except a spoken stop (it costs nothing if it was a mistake) unless the site asks for the word too
        is_stop = classification.is_unambiguous and not classification.negated and classification.matches[0].name == INTENT_STOP
        if not (is_stop and not config.wake.stop_needs_wake):
            return AssistantReply(
                request_id=turn.request_id,
                **said("not_activated"),
                level="ATTENTION",
                speak=True,
                requires_confirmation=False,
                intent=None,
                interpretation=interpretation,
            )
    session = turn.subject or "anonymous"
    # a stop is never read as the answer to a question of the gateway ("no, stop!" is not a "no")
    if config.suggestions.enabled and turn.suggestion_token and not classification.stop_requested:
        asked = decode_suggestion(turn.suggestion_token)
        if asked is not None:
            outcome = answer_suggestion(asked, turn.transcript, session, now)
            if outcome.outcome == ACCEPTED:
                # a yes gives back the phrase that was offered; it goes through the same rules, risk and confirmation as if it had been said
                return process_voice_turn(
                    replace(turn, transcript=asked.phrase, suggestion_token=None),
                    now=now,
                    stop_requires_confirmation=stop_requires_confirmation,
                    include_heard_text=include_heard_text,
                    min_confidence=min_confidence,
                    risk_table=risk_table,
                    voice_config=config,
                    speakers=speakers,
                    query_client=query_client,
                )
            if outcome.outcome == DECLINED:
                return AssistantReply(
                    request_id=turn.request_id,
                    **said("suggest_declined"),
                    level="ATTENTION",
                    speak=True,
                    requires_confirmation=False,
                    intent=None,
                    interpretation=interpretation,
                )
            # expired, another session or not an answer: the turn is handled as an ordinary one
    if classification.negated:
        return AssistantReply(
            request_id=turn.request_id,
            **said("negation"),
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=None,
            interpretation=interpretation,
        )
    if classification.is_no_match:
        asked_back = suggest(turn.transcript, session, now, config.suggestions, risk) if config.suggestions.enabled else None
        if asked_back is not None:
            return AssistantReply(
                request_id=turn.request_id,
                **said("suggest", phrase=asked_back.phrase),
                level="ATTENTION",
                speak=True,
                requires_confirmation=False,
                intent=None,
                interpretation=interpretation,
                suggestion=asked_back,
            )
        return AssistantReply(
            request_id=turn.request_id,
            **said("no_match"),
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=None,
            interpretation=interpretation,
        )
    if classification.is_ambiguous:
        names = ", ".join(sorted({match.name for match in classification.matches}))
        return AssistantReply(
            request_id=turn.request_id,
            **said("ambiguous", names=names),
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=None,
            interpretation=interpretation,
        )
    intent = classification.matches[0]

    if intent.name == INTENT_STATUS and not risk.requires_confirmation(INTENT_STATUS):
        robot = intent.entities.get("robot_id")
        target = message("status_target", turn.locale, robot=robot) if robot else ""
        return AssistantReply(
            request_id=turn.request_id,
            **said("status", target=target),
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=intent,
            interpretation=interpretation,
        )

    if intent.name == INTENT_QUERY_NODE and not risk.requires_confirmation(INTENT_QUERY_NODE):
        # the answer is the server's (it holds the verdicts of the anomaly detector); this is the sentence for a client that gets no more
        return AssistantReply(
            request_id=turn.request_id,
            **said("node_query", node=intent.entities.get("node", "")),
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=intent,
            interpretation=interpretation,
        )

    if intent.name == INTENT_QUERY_ERROR and not risk.requires_confirmation(INTENT_QUERY_ERROR):
        code = intent.entities.get("code", "")
        sources: tuple[str, ...] = ()
        if not config.queries.enabled:
            spoken_query: dict[str, Any] = said("query_off")
        else:
            answer = (query_client or DocsQaClient(config.queries)).ask(code)
            sources = answer.sources
            if answer.status == "answered":
                spoken_query = said("query_answer", errcode=code, answer=answer.text)
            elif answer.status == "not_found":
                spoken_query = said("query_not_found", errcode=code)
            else:
                spoken_query = said("query_unavailable", errcode=code)
        return AssistantReply(
            request_id=turn.request_id,
            **spoken_query,
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=intent,
            interpretation=interpretation,
            sources=sources,
        )

    if intent.name in (INTENT_START_MISSION, INTENT_GO_HOME) and turn.confidence is not None and turn.confidence < min_confidence:
        return AssistantReply(
            request_id=turn.request_id,
            **said("not_sure"),
            level="ATTENTION",
            speak=True,
            requires_confirmation=False,
            intent=None,
            interpretation=interpretation,
        )

    # who is speaking (optional, off by default): a movement is only requested for an enrolled operator. A stop is never held back by it.
    token_subject = turn.subject
    speaker_state: str | None = None
    if config.speaker.enabled and intent.name != INTENT_STOP and risk.requires_confirmation(intent.name):
        store = speakers or SpeakerStore(
            config.speaker.store_file, threshold=config.speaker.threshold, margin=config.speaker.margin, max_speakers=config.speaker.max_speakers
        )
        who = store.identify(turn.speaker_vector) if turn.speaker_vector is not None else None
        if who is None or (turn.subject and turn.subject != who):
            return AssistantReply(
                request_id=turn.request_id,
                **said("speaker_not_authorised"),
                level="WARNING",
                speak=True,
                requires_confirmation=False,
                intent=None,
                interpretation=interpretation,
                speaker="unknown",
            )
        token_subject, speaker_state = who, "verified"

    if intent.name == INTENT_START_MISSION:
        mission = intent.entities.get("mission_id") or message("default_mission", turn.locale)
        spoken = said("start_mission", mission=mission)
    elif intent.name == INTENT_GO_HOME:
        spoken = said("go_home")
    elif intent.name == INTENT_STATUS:
        spoken = said("status_held")
    elif intent.name == INTENT_STOP:
        if not risk.requires_confirmation(INTENT_STOP):
            # Not held back: a stop that waits for a second answer can arrive too late.
            return AssistantReply(
                request_id=turn.request_id,
                **said("stop_now"),
                level="WARNING",
                speak=True,
                requires_confirmation=False,
                intent=intent,
                priority="safety-stop",
                interpretation=interpretation,
            )
        spoken = said("stop_confirm")
    else:  # Defensive: parse_intent may gain a new rule before this policy does.
        spoken = said("needs_policy")

    return AssistantReply(
        request_id=turn.request_id,
        **spoken,
        level="WARNING" if intent.name == INTENT_STOP else "ATTENTION",
        speak=True,
        requires_confirmation=True,
        intent=intent,
        pending_confirmation=PendingConfirmation.issue(turn.request_id, intent, now, token_subject),
        interpretation=interpretation,
        speaker=speaker_state,
    )


def _activation(turn: VoiceTurn, wake: WakeConfig) -> tuple[str, bool]:
    """(what was said without the wake word, whether the turn was started on purpose). A turn started with the button or announced by the
    device as a wake word counts; otherwise the sentence has to begin with one of the wake phrases, which is then taken off."""
    if (turn.activation == "push_to_talk" and wake.allow_push_to_talk) or turn.activation == "wake_word":
        return turn.transcript, True
    heard = turn.transcript.lstrip(" \t,.;:!?-")
    lowered = heard.lower()
    for phrase in wake.phrases:
        if lowered.startswith(phrase) and (len(heard) == len(phrase) or not heard[len(phrase)].isalnum()):
            return heard[len(phrase):].lstrip(" \t,.;:!?-"), True
    return turn.transcript, False


@dataclass(frozen=True)
class ConfirmationResult:
    """this project's own literal design point: confirmation is a real, separate
    result from the original turn's own reply - never folded back into
    a generic AssistantReply with a reused vocabulary. `status` is one
    of "confirmed" / "expired" / "invalid" - never a bare boolean, so a
    caller can tell "too late" apart from "not a real token at all"."""

    status: str
    request_id: str | None
    intent_name: str | None
    entities: dict[str, str] | None
    age_seconds: float | None
    reason: str
    # Only on a confirmed result: who it was confirmed for, when, the one-use nonce of the token and, when a result key is
    # configured, the signature the relaying server checks (see sign_result).
    subject: str | None = None
    confirmed_at: str | None = None
    nonce: str | None = None
    proof: dict[str, object] | None = None

    def to_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {"type": "confirmation_result", "status": self.status, "reason": self.reason}
        if self.request_id is not None:
            payload["requestId"] = self.request_id
        if self.intent_name is not None:
            payload["intent"] = {"name": self.intent_name, "entities": self.entities}
        if self.age_seconds is not None:
            payload["ageSeconds"] = self.age_seconds
        if self.status == "confirmed":
            payload["subject"] = self.subject or ""
            if self.confirmed_at is not None:
                payload["confirmedAtUtc"] = self.confirmed_at
            if self.nonce is not None:
                payload["nonce"] = self.nonce
            key = result_key()
            if key is not None:
                payload["signature"] = sign_result(payload, key)
            if self.proof is not None:
                payload["confirmationProof"] = self.proof
        return payload


def confirm_pending_action(confirmation_token: object, *, subject: object = None, now: datetime | None = None) -> ConfirmationResult:
    """this project's own literal acceptance test: a repeated/replayed confirmation
    token past its own real validity window - or one that never named a
    real pending action at all - must never confirm anything. Only a
    token that is both structurally genuine AND still within
    CONFIRMATION_VALIDITY_SECONDS of when it was issued resolves to
    "confirmed", naming exactly the intent/entities it was issued for
    (read back from the token itself, never re-guessed) - the real
    caller (SERVER/OPS-AGENT) still decides whether that matches what it
    is about to actually do.

    A token issued for a subject confirms only for that same subject (`subject` is who the relaying server says is asking, never
    something the client chose); a token that names nobody is confirmed as before unless HYDRA_UMC_VOICE_UI_REQUIRE_SUBJECT is on.
    """
    now = now if now is not None else datetime.now(timezone.utc)
    if not isinstance(confirmation_token, str) or not confirmation_token:
        return ConfirmationResult(
            status="invalid", request_id=None, intent_name=None, entities=None, age_seconds=None,
            reason="confirmationToken must be a non-empty string",
        )
    try:
        pending = PendingConfirmation.decode(confirmation_token)
    except ConfirmationError as exc:
        return ConfirmationResult(
            status="invalid", request_id=None, intent_name=None, entities=None, age_seconds=None, reason=str(exc),
        )
    asking = subject if isinstance(subject, str) else ""
    if asking and not SUBJECT_PATTERN.fullmatch(asking):
        return ConfirmationResult(
            status="invalid", request_id=None, intent_name=None, entities=None, age_seconds=None,
            reason="subject must contain 1-128 letters, digits or . _ @ : + -",
        )
    if pending.subject and asking != pending.subject:
        # not used up: the person it was issued for can still confirm it
        return ConfirmationResult(
            status="invalid", request_id=None, intent_name=None, entities=None, age_seconds=None,
            reason="this confirmation was issued for someone else" if asking else "this confirmation belongs to a subject and none was named",
        )
    if not pending.subject and require_subject_default():
        return ConfirmationResult(
            status="invalid", request_id=None, intent_name=None, entities=None, age_seconds=None,
            reason=f"this confirmation names nobody and {REQUIRE_SUBJECT_ENV} is on - repeat the request with a subject",
        )
    age = pending.age_seconds(now)
    if pending.is_expired(now):
        reason = (
            f"confirmation is {age:.1f}s old, exceeds the {CONFIRMATION_VALIDITY_SECONDS:.0f}s validity window - "
            "repeat the original request and confirm the new one"
            if age >= 0
            else f"confirmation is timestamped {abs(age):.1f}s in the future - refusing to trust it"
        )
        return ConfirmationResult(
            status="expired", request_id=pending.request_id, intent_name=pending.intent_name,
            entities=dict(pending.entities), age_seconds=age, reason=reason,
        )
    already_used = _consume_confirmation(pending, now)
    if already_used is not None:
        return ConfirmationResult(
            status="invalid", request_id=None, intent_name=None, entities=None, age_seconds=None,
            reason=already_used,
        )
    proof = confirmation_proof_of(pending.request_id, dict(pending.entities), pending.subject, now)
    # a stop is never held back: the cognitive node is only asked about what would start something
    if pending.intent_name != INTENT_STOP:
        refusal = cognitive_node_refusal(pending.request_id, dict(pending.entities), proof)
        if refusal is not None:
            return ConfirmationResult(
                status="invalid", request_id=pending.request_id, intent_name=pending.intent_name, entities=dict(pending.entities), age_seconds=age,
                reason=f"{refusal} - nothing was confirmed; repeat the request",
            )
    return ConfirmationResult(
        status="confirmed", request_id=pending.request_id, intent_name=pending.intent_name,
        entities=dict(pending.entities), age_seconds=age,
        reason=f"{pending.intent_name} confirmed {age:.1f}s after being requested - execution still requires the authenticated primary control",
        subject=pending.subject, confirmed_at=now.astimezone(timezone.utc).isoformat(), nonce=pending.nonce,
        proof=proof,
    )
