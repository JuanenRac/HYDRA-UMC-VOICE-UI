# HYDRA-UMC-SERVER carries out the stop and replaces these words with the outcome. On their own they must never claim the robot stopped.
from hydra_umc_voice_ui.messages import MESSAGES

SENT = {"en": "and sent", "es": "y enviada", "de": "gesendet", "fr": "et envoyée", "it": "e inviata", "ja": "送信しました", "zh": "直接发送", "pt": "e enviado"}
ESTOP = {"en": "E-STOP", "es": "emergencia", "de": "NOT-AUS", "fr": "urgence", "it": "emergenza", "ja": "非常停止", "zh": "急停", "pt": "emergência"}


def test_the_stop_reply_does_not_claim_the_stop_was_sent_in_any_language() -> None:
    reply = MESSAGES["stop_now"]
    assert set(reply) == set(SENT)
    for language, text in reply.items():
        assert SENT[language] not in text, language
        assert ESTOP[language] in text, language
