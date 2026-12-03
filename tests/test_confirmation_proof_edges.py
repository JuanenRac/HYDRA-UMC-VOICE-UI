# =============================================================================
# HYDRA-UMC-VOICE-UI - tests/test_confirmation_proof_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The refusals of the confirmation proof: malformed proofs, unusable key and token files, and a node that answers badly."""

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from hydra_umc_voice_ui.confirmation_proof import (
    MAX_PROOF_VALIDITY_MS,
    ask_autonomy,
    check_node_url,
    load_node_token,
    load_proof_key,
    proof_identifier,
    sign_proof,
    verify_proof,
)

KEY = b"edge-key-" + b"0123456789abcdef" * 2
T0 = 1_700_000_000_000


def make(**changes):
    values = dict(kind="approval", action_id="act-1", subject_id="robot-1", operator="ana", approved_at_ms=T0, expires_at_ms=T0 + 10_000, approval_id="a" * 32)
    values.update(changes)
    return sign_proof(KEY, **values)


def verify(proof, now=T0 + 500, action="act-1", subject="robot-1"):
    return verify_proof(KEY, proof, expected_action_id=action, expected_subject_id=subject, now_ms=now)


class Identifier(unittest.TestCase):
    def test_a_name_that_fits_is_kept_and_one_that_does_not_is_hashed_to_a_fitting_identifier(self):
        self.assertEqual(proof_identifier("robot-1"), "robot-1")
        hashed = proof_identifier("ana maria@example.com")
        self.assertTrue(hashed.startswith("sha256:"))
        self.assertEqual(len(hashed), 64)
        self.assertEqual(hashed, proof_identifier("ana maria@example.com"))
        self.assertEqual(len(proof_identifier("x" * 65)), 64)

    def test_an_empty_identifier_is_refused(self):
        with self.assertRaises(ValueError):
            proof_identifier("")


class KeyFile(unittest.TestCase):
    def test_a_missing_file_is_a_value_error_that_does_not_name_the_path(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError) as caught:
                load_proof_key(str(Path(folder) / "none.key"))
        self.assertNotIn(folder, str(caught.exception))

    def test_a_short_key_is_refused_and_a_long_one_is_stripped(self):
        with tempfile.TemporaryDirectory() as folder:
            short = Path(folder) / "short.key"
            short.write_bytes(b"x" * 31 + b"\n")
            os.chmod(short, 0o600)
            with self.assertRaises(ValueError) as caught:
                load_proof_key(str(short))
            self.assertNotIn("xxxxx", str(caught.exception))
            good = Path(folder) / "good.key"
            good.write_bytes(b"  " + KEY + b"\r\n")
            os.chmod(good, 0o600)
            self.assertEqual(load_proof_key(str(good)), KEY)

    @unittest.skipUnless(os.name == "posix", "file modes are a POSIX matter")
    def test_a_key_readable_by_others_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "open.key"
            path.write_bytes(KEY)
            os.chmod(path, 0o644)
            with self.assertRaises(ValueError):
                load_proof_key(str(path))


class Verification(unittest.TestCase):
    def test_a_genuine_proof_passes(self):
        self.assertEqual(verify(make()), (True, ""))

    def test_everything_that_is_not_a_proof_is_not_well_formed(self):
        good = make()
        broken = [
            None, "text", 7, [], {},
            {**good, "schema_version": "2.0"},
            {**good, "kind": "root"},
            {**good, "extra": 1},
            {k: v for k, v in good.items() if k != "operator"},
            {**good, "action_id": "has space"},
            {**good, "subject_id": 5},
            {**good, "operator": ""},
            {**good, "approved_at_ms": True},
            {**good, "approved_at_ms": 1.5},
            {**good, "expires_at_ms": -1},
            {**good, "approval_id": "A" * 32},
            {**good, "approval_id": "a" * 31},
            {**good, "approval_id": 3},
            {**good, "signature": "A" * 64},
            {**good, "signature": "a" * 63},
            {**good, "signature": None},
        ]
        for proof in broken:
            with self.subTest(proof=repr(proof)[:60]):
                ok, why = verify(proof)
                self.assertFalse(ok)
                self.assertIn("well formed", why)

    def test_a_changed_field_breaks_the_signature(self):
        good = make()
        for name, value in (("operator", "eve"), ("approved_at_ms", T0 + 1), ("expires_at_ms", T0 + 20_000), ("approval_id", "b" * 32), ("kind", "voice")):
            tampered = {**good, name: value}
            ok, why = verify(tampered)
            self.assertFalse(ok, name)
            self.assertIn("signature", why)

    def test_a_proof_for_another_action_or_subject_is_refused(self):
        self.assertIn("different action", verify(make(), action="act-2")[1])
        self.assertIn("different subject", verify(make(), subject="robot-2")[1])

    def test_the_validity_must_be_positive_and_at_most_an_hour(self):
        self.assertIn("validity", verify(make(expires_at_ms=T0))[1])
        self.assertIn("validity", verify(make(expires_at_ms=T0 - 5))[1])
        self.assertIn("validity", verify(make(expires_at_ms=T0 + MAX_PROOF_VALIDITY_MS + 1), now=T0 + 1)[1])
        self.assertEqual(verify(make(expires_at_ms=T0 + MAX_PROOF_VALIDITY_MS), now=T0 + 1), (True, ""))

    def test_a_proof_given_in_the_future_is_refused_beyond_the_tolerance(self):
        proof = make()
        self.assertEqual(verify(proof, now=T0 - 5_000), (True, ""))
        self.assertIn("future", verify(proof, now=T0 - 5_001)[1])

    def test_an_expired_proof_is_refused_at_the_exact_instant(self):
        proof = make()
        self.assertEqual(verify(proof, now=T0 + 9_999), (True, ""))
        self.assertIn("expired", verify(proof, now=T0 + 10_000)[1])

    def test_a_signed_proof_without_an_identity_cannot_be_accepted(self):
        import hashlib
        import hmac

        from hydra_umc_voice_ui import confirmation_proof as module

        proof = {"schema_version": "1.0", "kind": "voice", "action_id": "act-1", "subject_id": "robot-1", "operator": "ana",
                 "approved_at_ms": T0, "expires_at_ms": T0 + 1000}
        proof["signature"] = hmac.new(KEY, module._message(proof), hashlib.sha256).hexdigest()
        ok, why = verify(proof)
        self.assertFalse(ok)
        self.assertIn("identity", why)

    def test_signing_refuses_what_would_not_be_well_formed(self):
        with self.assertRaises(ValueError):
            make(operator="has space")
        with self.assertRaises(ValueError):
            make(kind="root")


class NodeAddress(unittest.TestCase):
    def test_a_plain_http_or_https_address_is_accepted_without_the_trailing_slash(self):
        self.assertEqual(check_node_url(" http://127.0.0.1:8080/ "), "http://127.0.0.1:8080")
        self.assertEqual(check_node_url("https://node.local"), "https://node.local")

    def test_anything_else_is_refused(self):
        for url in ("ftp://node", "node:8080", "http://", "http://u:p@node", "http://user@node", "http://node/?q=1", "http://node/#x", ""):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    check_node_url(url)


class NodeToken(unittest.TestCase):
    def read(self, data: bytes) -> str:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "node.token"
            path.write_bytes(data)
            return load_node_token(str(path))

    def test_no_file_means_no_token(self):
        self.assertEqual(load_node_token(""), "")

    def test_a_token_is_stripped_and_a_bom_is_ignored(self):
        self.assertEqual(self.read(b"\xef\xbb\xbf" + b"t" * 16 + b"\n"), "t" * 16)

    def test_short_or_unprintable_or_non_ascii_tokens_and_unreadable_files_are_refused(self):
        for data in (b"t" * 15, b"tok\x01" + b"t" * 20, "tókén".encode("utf-8") + b"t" * 20, b"\xff\xfe\xfa" * 10):
            with self.subTest(data=data[:8]):
                with self.assertRaises(ValueError):
                    self.read(data)
        with self.assertRaises(ValueError):
            load_node_token(str(Path(tempfile.gettempdir()) / "hydra-no-such-token-file"))


class Answers(BaseHTTPRequestHandler):
    reply = (200, b'{"decision": "allow"}', {})
    seen: list = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        Answers.seen.append((self.path, self.headers.get("Authorization"), json.loads(self.rfile.read(length))))
        status, body, headers = Answers.reply
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class AskingTheNode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Answers)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(5)

    def ask(self, reply, token="", proof=None):
        Answers.reply = reply
        Answers.seen = []
        return ask_autonomy(self.url, token, source="voice", kind="move", action_id="act-1", subject_id="robot-1", proof=proof, timeout=5)

    def test_an_allow_is_the_only_yes_and_the_question_carries_the_token_and_the_proof(self):
        proof = make()
        self.assertEqual(self.ask((200, b'{"decision": "allow"}', {}), token="t" * 16, proof=proof), (True, ""))
        path, auth, question = Answers.seen[0]
        self.assertEqual(path, "/autonomy/evaluate")
        self.assertEqual(auth, "Bearer " + "t" * 16)
        self.assertEqual(question["confirmationProof"], proof)
        self.assertEqual((question["subjectId"], question["actionId"], question["humanConfirmed"]), ("robot-1", "act-1", True))

    def test_without_token_or_proof_neither_is_sent(self):
        self.assertTrue(self.ask((200, b'{"decision": "allow"}', {}))[0])
        _, auth, question = Answers.seen[0]
        self.assertIsNone(auth)
        self.assertNotIn("confirmationProof", question)

    def test_a_denial_gives_a_reason_only_when_it_has_the_expected_shape(self):
        self.assertEqual(self.ask((200, b'{"decision": "deny", "reason": "needs_review"}', {})), (False, "the autonomy policy did not allow it (needs_review)"))
        for body in (b'{"decision": "deny", "reason": "Needs Review!"}', b'{"decision": "deny", "reason": 5}', b'{"decision": "deny"}', b'{"decision": "ALLOW"}'):
            with self.subTest(body=body):
                ok, why = self.ask((200, body, {}))
                self.assertFalse(ok)
                self.assertIn("no reason given", why)

    def test_an_error_a_redirect_or_a_garbled_answer_is_a_refusal(self):
        for reply in ((500, b"{}", {}), (403, b"{}", {}), (302, b"", {"Location": self.url + "/elsewhere"}),
                      (200, b"not json", {}), (200, b"[]", {}), (200, b'"allow"', {}), (200, b"", {})):
            with self.subTest(status=reply[0], body=reply[1][:10]):
                self.assertEqual(self.ask(reply), (False, "the cognitive node could not be asked"))

    def test_a_node_that_is_not_there_or_an_address_that_is_not_one_is_a_refusal(self):
        self.assertEqual(ask_autonomy("ftp://node", "", source="voice", kind="m", action_id="a", subject_id="s", proof=None, timeout=1),
                         (False, "the cognitive node could not be asked"))
        closed = HTTPServer(("127.0.0.1", 0), Answers)
        port = closed.server_port
        closed.server_close()
        self.assertEqual(ask_autonomy(f"http://127.0.0.1:{port}", "", source="voice", kind="m", action_id="a", subject_id="s", proof=None, timeout=1),
                         (False, "the cognitive node could not be asked"))


if __name__ == "__main__":
    unittest.main()
