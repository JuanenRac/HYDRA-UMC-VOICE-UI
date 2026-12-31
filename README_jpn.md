<!-- =============================================================================
HYDRA-UMC-VOICE-UI - Local speech-to-action front end
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-VOICE-UI banner" width="100%">
</p>

# 🎙️ HYDRA-UMC-VOICE-UI

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | 🇯🇵 <b>日本語</b> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🔊 ローカルでハードウェアアクセラレーションされる音声-動作パイプライン

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/STT-Whisper%20Local-FF6F00.svg" alt="STT">
  <img src="https://img.shields.io/badge/Platform-Hailo--10-green.svg" alt="Platform">
  <img src="https://img.shields.io/badge/Tests-633%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.3.0-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **安全性とセキュリティの現状:** このエコシステムは認証された安全システムではありません。ハードウェアの E-STOP 経路、ファームウェアが強制する制限やインターロックはまだありません。動作コマンドで実機が動いたのは 3D プリンターとピックアンドプレース機だけで(CNC やレーザーは未実施)、ここでの停止はいずれも安全機能ではありません。ファームウェアイメージは CRC-32 と Ed25519 署名で検査し、リリースビルドは公開済みの開発用鍵を拒否します(リレーの先の URTC のブートローダーは共有鍵を使わなくなりました。メイン基板が公開鍵の表に対して Ed25519 のレコードを検証し、拡張ボードはメイン基板がそのイメージ自体を確認した場合にだけイメージをインストールします)。TLS と相互 TLS は任意で、既定では無効です。独自基板はまだ実装も試験もされていません。ここに書かれた内容を人の安全のために頼る前に、[セキュリティベースライン](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)と[脅威モデル](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)をお読みください。

---

## 📋 ひと目で

| | |
|---|---|
| バージョン | `0.3.0` |
| 成熟度 | 機能する |
| テスト | 633 (`python -m pytest -q tests`) |
| 技術 | Python / Rule-based intent parser / Energy-gate VAD |
| 対象 | HYDRA-UMC セルの Raspberry Pi CM5 |
| 実機での確認 | シミュレーションのみ：エミュレーター、模擬部品、シミュレーターで試験済み。このバージョンについて実機での動作記録はありません |

**移動：** [概要](#-概要) · [アーキテクチャ](#-アーキテクチャ) · [クイックスタート](#-クイックスタート) · [テスト](#-テスト) · [リポジトリの構成](#-リポジトリの構成) · [関連プロジェクト](#-関連プロジェクト)

## 🚦 プロジェクトの状況

各行はこのリポジトリの一部分で、信号は今日どこまで進んでいるかを示します。計画ではなく、リポジトリが示せるもの（テスト、ビルド、実行）に基づいて書かれています。

🟢 完了・検証済み · 🟡 動作する（既知の制限あり） · 🟠 一部のみ、または未検証 · 🔴 未実装または動作しない

| 領域 | 状態 | ここでの意味 |
|---|---|---|
| ソフトウェア | 🟡 | 主な目的では動作します。足りない点はこの README の正直さの確認に書かれています |
| テスト | 🟢 | 自動テスト 633 件。変更のたびに実行されます |
| 実機 | 🟠 | シミュレーションのみ：エミュレーター、模擬部品、シミュレーターで試験済み。このバージョンについて実機での動作記録はありません |
| インターフェースとプロトコル | 🟡 | 提供するルートやメッセージは文書化され、クライアントで試験済みです。すべてのクライアントがまだ使ったわけではありません |
| 連携 | 🟠 | メッセージとルートは SDK の共通契約に照らして検証されていますが、実機と一緒に動かしたことはありません |
| セキュリティ | 🟡 | アクセス制御、入力の制限、署名のいずれかは実装されコンピューター上で試験済みですが、プロジェクト外の誰もレビューしていません |
| デプロイ | 🟡 | CM5 のテストベンチにインストーラーとユニット付きのサービスとして導入され、更新のたびに再起動されます |
| 運用 | 🟡 | Prometheus テキスト形式の /metrics と健全性の概要を公開しますが、監視ダッシュボードにはまだ接続していません |
| アップデート | 🟡 | HYDRA-UMC-UPDATER で更新します（署名付きトレイン、バックアップ、ロールバックはコンピューター上で試験済み） |
| 音声 | 🟠 | コマンドは 8 言語で理解され、全体の流れは合成音声で試験済みですが、マイクや音声エンジンは試していません |
| ドキュメント | 🟢 | 8 言語の README。変更のたびにマニフェストと照合されます |

## 🎯 概要

**HYDRA-UMC-VOICE-UI** は、HYDRA-UMC エコシステムのローカル音声インタ
ラクション層です。Hailo-10 NPU によって加速される高性能な STT（音声認識）
と TTS（音声合成）のパイプラインを提供します。

これにより、オペレーターはクラウド接続なしにロボットミッションを制御し、
システムステータスを照会し、音声フィードバックを受け取ることができ、
最大限のプライバシーとゼロレイテンシーを実現します。

### 主な機能：
* 🎧 **オーディオフロントエンド（v0）：** 標準ライブラリのみによる実際の WAV 読み込みと、エネルギー閾値による音声活動検出。*（実際の信号処理プリミティブとして実装済み——文字起こし自体ではありません。下記の「ビルドとリリース」を参照）*
* 🎙️ **エッジ STT：** ほぼ瞬時の音声書き起こしのための量子化された Whisper モデル。*（計画中——実際のモデル依存関係が必要です）*
* 📢 **自然な TTS：** システムアラートとステータスレポート向けの高品質な音声合成。*（計画中）*
* 🧠 **NLU パーサー（v0）：** 認識されたテキストからの、ルールベースによる実際の意図/エンティティ抽出。Semantic Planner に提供します。*（小さな実際のコマンド語彙に対する正規表現ルールとして実装済み——学習済み ML モデルではありません。下記の「ビルドとリリース」を参照）*
* 🔀 **あいまいさを考慮した分類：** `classify_intent()` はテキストを正規化し（Unicode NFKC、フィラー語/句読点の除去）、複数の既知コマンドに本当に一致する文字起こしを、黙って1つに絞り込むのではなく拒否します。*（実装済み；下記の Watch 音声ゲートウェイで使用されます）*
* 🔏 **署名付きの使い切り確認（v0）：** 停止・ミッション開始・帰還を確認する `confirmationToken` は、サーバー鍵（`HYDRA_UMC_VOICE_UI_CONFIRM_SECRET`、16 文字以上。未設定ならプロセスごとにランダムな鍵を生成）による HMAC-SHA256 で署名され、ランダムなナンスを持ち、1 回だけ受け付けられます。同じトークンの 2 回目の使用、手作りした別の意図のトークン、別の鍵で署名されたトークンは `invalid` として拒否されます。以前のトークンは秘密を使わず自身の内容の SHA-256 先頭部分だけだったため、形式を知っていれば誰でも有効な確認を作れ、有効なものは 30 秒の間に再利用できました。OS インストーラーは他のデバイスシークレットと一緒にこの鍵を生成します。*（実装済み）*
* 🛑 **音声による停止は決して保留されません（サーバー設定）：** 既定では停止要求は確認トークンなしで即座に応答され、`priority: safety-stop` が付くため、利用側が制御された停止に変換できます（物理的な非常停止の代わりにはなりません）。動作の開始は引き続き確認されます。`HYDRA_UMC_VOICE_UI_STOP_REQUIRES_CONFIRMATION=1` で停止の確認が復活します。 HYDRA-UMC-SERVER はこの応答に対して全体停止を実行し、すべてのロボットが確認した場合にのみ「停止した」と伝えます。このサービス単体がそう言うことはありません。 *(実装済み)*
* 🎚️ **音声操作ごとのリスクレベル(ファイル):** 状態の問い合わせは情報提供、停止は直ちに応答されます。ミッション開始と帰還は動作であり、常に確認が必要です。表は `HYDRA_UMC_VOICE_UI_RISK_FILE`(既定は `/etc/hydra-umc/voice-ui-risk.json`、例は `deploy/voice-ui-risk.json.example`)から読み込まれ、既定をより厳しくする方向にのみ変更できます。操作を緩める項目は無視され、ファイルが無い、または壊れている場合は既定のままです。
* 🔏 **確認は依頼した本人のためのもので、確認済みの結果は検証できます：** ターンは `subject`（HYDRA-UMC-SERVER が中継するサインイン中のユーザー）を指定でき、署名付きの確認トークンがそれを保持して、同じ subject に対してのみ確認します（拒否してもトークンは消費されません）。確認済みの結果には `subject`、`confirmedAtUtc`、使い切りの `nonce` も含まれ、`HYDRA_UMC_VOICE_UI_RESULT_KEY`（16 文字以上、HYDRA-UMC-SERVER が持つものと同じ値）が設定されていれば、サーバーが結果を信じる前に検証する HMAC-SHA256 の `signature` が付きます。`HYDRA_UMC_VOICE_UI_REQUIRE_SUBJECT=1` にすると、誰も指定しないターンや確認も拒否します（既定はオフ）。*（実装済み）*
* 🙈 **応答は話された内容を繰り返しません（サーバー設定）：** 既定では、応答の解釈には一致したルールだけが載ります。`HYDRA_UMC_VOICE_UI_INCLUDE_HEARD_TEXT=1` を設定すると文字起こし（`heardText`、`normalizedText`）が加わります。これは個人データです。制限：ルールは英語のみを理解し、ターンの `locale` は検証されますが使われません。 サーバーも Server Admin 画面から、ターンごとにこれ(および最小信頼度)を設定できます。このサービスの環境変数がサーバーより優先されます。
* 🗣️ **ウェイクワード、プッシュトゥトーク、話者識別（任意、すべて既定でオフ）：** `wake.enabled` では、ターンは設定ファイルのウェイクフレーズで始まるか、ボタン（`activation: push_to_talk`）またはデバイスからの通知（`wake_word`）が必要です。音声の停止はサイトが求めない限り不要です。`speaker.enabled` では、音声ベクトルを登録したオペレーターに対してのみ動作が要求されます（ベクトルはデバイスで作られ、音声そのものではありません。ローカルの 1 ファイルに保存され、要求で削除され、どこにも送信されません）。メイン機器の確認は引き続き必要です。設定は `voice-ui.json`（例は `deploy/voice-ui.json.example`）。*（サービス側は模擬ベクトルでテスト済み。ウォッチ側は未対応）* 既定では、停止の発話は、すぐ隣にない否定よりも優先されます（`wake.stopWins`、オン。「止まらないで」は引き続き否定として扱われます）。
* ❓ **エラーコードに関する質問（任意）：** 「エラー 0x05 とは」は 8 言語で理解され、HYDRA-UMC-DOCS-QA から読み取り専用で、文書の出典付きで回答されます。項目がない場合は推測せずその旨を答えます。既定でオフ（`queries.enabled`）。
* 📜 **監査ログ（既定でオン）と読み上げ警報（任意）：** 監査ログはコマンドごとに 1 行（リクエスト ID、意図、結果、確認、鍵付きハッシュとしての本人。テキスト、音声、音声ベクトル、アドレスは含みません）を書き、サイズ上限とローテーションがあり、`audit.enabled: false` でオフにでき、サーバーは `GET /v1/voice/audit` で読めます。書き込めない場合もサービスは動き続け（停止は決して保留されません）、`/health` と `/metrics` で知らせます。各行は HMAC-SHA256 でも署名され（`audit.transcriptHmac`、既定でオン）、鍵はリポジトリ外のファイル（`audit.hmacKeyFile`）で、無ければ制限された権限で作成され、表示されることはありません。鍵がない場合は行が理由付きの「未署名」として書かれ、`/health` と `/metrics` で知らせます。`python -m hydra_umc_voice_ui.audit` でログを検証できます。`alerts.enabled` は、システム状態のテキストと異常判定について `POST /v1/voice/alert` の文を作り、重大度のしきい値があり、繰り返しません。音を出すのはデバイスです。
* 🛡️ **ノイズキャンセリング：** 高い環境ノイズを伴う産業環境向けに最適化。*（計画中）*
* 👨‍👩‍👧 **認知 AI ノードの子プロジェクト：**
  [HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE) の下で 4 つの兄弟サービスの 1 つとして動作します（VLA-Engine、Semantic-Planner、Docs-QA と並んで）。独自のコピーを保持するのではなく、親プロジェクトの HydraOS イメージとモデルの重みを共有します。

## 🧩 HYDRA-UMC での役割

**HYDRA-UMC-VOICE-UI** は認知ノードの音声フロントエンドです。WAV ファイル内の音声を検出し、認識済みのテキストを（プロジェクトの 8 言語で）ルールで意図に解析し、何かを引き渡す前に確認を求める、ウォッチ用の上限付き HTTP ゲートウェイを提供します。音声認識はまだ行わず、物理的なコマンドは送りません。

> **プラットフォーム：** この README の「CM5」は、現在動作している試験用ベンチを指します。HYDRA-UMC の目標プラットフォームは NVIDIA Jetson Orin NX 16 GB ですが、これは製作も試験もされていない設計です。

## 🏛️ アーキテクチャ

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-VOICE-UI architecture" width="100%">
</p>

<details>
<summary>図のテキスト版（Mermaid）</summary>

```mermaid
flowchart LR
    MIC["Microphone Input"] --> STT["Whisper STT (Hailo-10)"]
    STT --> NLU["Semantic Intent Parser"]
    NLU --> LOGIC["Cognitive Node Logic"]
    LOGIC --> TTS["TTS Engine"]
    TTS --> SPK["Speaker Output"]
```

</details>

### アーキテクチャと設計上の決定

本リポジトリは Cognitive AI Node ファミリーの**子プロジェクト**です——
親プロジェクトである [HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE) が共有の HydraOS イメージと量子化モデルの重みを保持し、本サービスを他の 3 つの兄弟プロジェクト（VLA-Engine、Semantic-Planner、Docs-QA）とともに `docker-compose.yml` に接続します：

* **本子プロジェクトに独自のハードウェア/ファームウェア/`os/`/`models/` がない理由。** 親プロジェクトが既に保有する CM5 + Hailo-10 M.2 モジュール上で完全に動作します——モデルの重みと HydraOS イメージを 1 か所に集約することで、ファミリー全体で数 GB にも及ぶモデルの重みが 4 つの食い違ったコピーとして存在することを避けられます。
* **`src/` レイアウトを採用した理由。** インストール可能なパッケージ（`hydra_umc_voice_ui`）をリポジトリルートのツール（`bump_version.py`）から分離し、エコシステム内の他のすべての Python プロジェクトで使用されているレイアウトと一致させるためです。
* **裸の呼び出しが今日も身元/バージョン/役割のみを表示する理由。** それは今も変わらない、軽量な足場チェックのままだ。実際の v0 の作業はそのサブコマンドの背後にある——`analyze-audio`（実際の WAV 読み込み + エネルギー閾値による音声活動検出、`audio.py`）、`parse-intent`（実際のルールベースの意図/エンティティ解析、`intent.py`）、そして `serve`（Watch 向けの実際に認証された音声ターンゲートウェイ、`http_service.py`/`gateway.py`）。これらはいずれも、この README 自身のロードマップが説明する Whisper STT / ニューラル TTS パイプラインではない——それには依然として、この環境にはない本物のモデル依存関係が必要だ。
* **エコシステムの他の部分との関係。** 本サービスは、Cognitive AI Node 全体へのハンズフリーなエントリポイントです：認識された意図は兄弟プロジェクトである HYDRA-UMC-SEMANTIC-PLANNER に流れ、HYDRA-UMC-STUDIO や HYDRA-UMC-DSI と並んで音声制御インターフェースとして機能します。
* **`audio.py` が numpy ではなく `wave`/`array` を使う理由。** 16 ビット PCM のデコードと実際のエネルギー閾値 VAD は、標準ライブラリがすでに提供するもの以外何も必要としません——v0 を依存関係なしに保つことで、実際のオーディオフロントエンドは、Hailo-10 固有の STT 依存関係がインストールされる前でも、Python が動くあらゆる場所で動作します。
* **`intent.py` が学習済み NLU モデルではなく実際の正規表現ルールである理由。** 小さな実際のコマンド語彙（start/stop/status/go home）は、今日ルールによって完全かつ正直にカバーされています——これは兄弟プロジェクトである HYDRA-UMC-DOCS-QA が埋め込みモデルではなく実際の TF-IDF インデックスを使う理由と同じです：認識された音声がこの v0 語彙以上をカバーする必要が出てきたときに、将来 ML ベースの分類器が同じ `parse_intent()` 契約の背後で置き換えられる、実際に機能するテスト可能なカーネルを今持っているということです。
* **一致しないオーディオ/テキストが推測ではなく正直な失敗を返す理由。** `detect_voice_segments()` は無音に対して空リストを返し、`parse_intent()` はルールセット外のテキストに対して `None` を返します——v0 にはフォールバックモデルがないため、実際には検出していないセグメントや意図を捏造することは決してありません。
* **Watch ゲートウェイが旧来の `parse_intent()` ではなく `classify_intent()` を使う理由。** 既存の呼び出し元に対しては `parse_intent()` は引き続き「最初に一致したものが勝つ」動作のまま変更されず、これまで通りテストされます。しかし、複数の既知コマンドに本当に一致する実際の文字起こし（例えば "stop" と "status" の両方を含む場合）は、運動コマンドに確認が必要かどうかを判断することが全ての役割であるゲートウェイにとって、実在の、安全性に関わるあいまいさです——`classify_intent()` はすべてのルールをチェックし、たまたま最初に宣言されたルールへ黙って解決するのではなく、実在の、明確に区別されるあいまいなケースを報告します。
* **`normalize_text()` がマッチングの前に Unicode NFKC を適用する理由。** 一部の音声認識パイプラインは全角ラテン文字やその他の互換 Unicode 形式を出力します——これらは通常の ASCII とは異なるコードポイントであり、`\b...\b` 正規表現にとっては「その単語」とは見なされません。NFKC はまずそれらを通常の等価な形式に変換するため、既知のルールと意味的に同一のコマンドが、単にエンコードの違いだけを理由に正直な不一致として扱われることはありません。

### WATCH 音声ゲートウェイ（v0）

`python -m hydra_umc_voice_ui.main serve` は、ペアリングされた HYDRA-UMC-WATCH 統合用に意図的に制限されたローカル HTTP ゲートウェイを公開します。エンドポイントは `GET /health`、`POST /v1/voice/turn`、`POST /v1/voice/confirm` です。ゲートウェイは型付き `voice_turn` ペイロードを検証し、既存の決定論的なインテントパーサーを使用して `assistant_reply` を返します。ロボットハードウェアを制御するものではありません。

ループバック開発はトークンなしで実行できます。ループバック以外へのバインドには `HYDRA_UMC_VOICE_UI_TOKEN` と一致する `Authorization: Bearer` ヘッダーが必要です。この API が生の音声を転送することはなく、移動に関係するインテントは常に `requiresConfirmation: true` を、実在し範囲が限定された `confirmationToken` とともに返します。Watch クライアントはそれを `POST /v1/voice/confirm` に返送し、`confirmed`/`expired`/`invalid`（単なる真偽値ではない）が報告されます。このエンドポイント自体は何も送出しません。完全な契約は下の [WATCH_VOICE_GATEWAY.md](docs/WATCH_VOICE_GATEWAY.md) の確認セクションを参照してください。

複数の既知コマンドに本当に一致する文字起こしは、単一の解釈へ黙って解決されるのではなく、実在の、明確に区別される応答とともに拒否されます：

```json
// POST /v1/voice/turn
{"type": "voice_turn", "requestId": "watch-voice-001", "transcript": "stop the status check", "locale": "en-US"}

// -> {"type":"assistant_reply","requestId":"watch-voice-001","text":"That request matched more than one action (status, stop). Please rephrase it more specifically.","level":"ATTENTION","speak":true,"requiresConfirmation":false,"visualState":"clarification","interpretation":{"heardText":"stop the status check","normalizedText":"stop the status check","matchedRules":["status","stop"]}}
```

完全なリクエスト契約とデプロイ境界については [WATCH_VOICE_GATEWAY.md](docs/WATCH_VOICE_GATEWAY.md) を、インストール済みCLIから実際に取得した `analyze-audio`/`parse-intent`/`serve` の全実例については [CLI_REFERENCE.md](docs/CLI_REFERENCE.md) を参照してください。

## 🖼️ スクリーンショット

テストベンチで架空のサンプルデータを使って撮影したもので、実際の設備は接続されていません。

<p align="center">
  <img src="images/screenshots/parse-intent.png" alt="インテント解析" width="100%">
</p>

<p align="center"><em>`parse-intent` は文字起こしした文をインテントとそのデータに変換します。</em></p>

## 🚀 クイックスタート

Python 3.10 以上が必要です。

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh analyze-audio clip.wav
./run.sh parse-intent "stop robot one"
./run.sh serve --port 8091
```

## 🧪 テスト

`python -m pytest -q tests` で自動テスト 633 件を実行します。 ハードウェアも、このマシンの外にあるものも必要ありません。

CI は `HYDRA_UMC_CI=1 python tools/ci_validate.py` を実行し、マニフェスト、文書、8 つの README、図を検査します。

## 🏗️ ビルドとリリース

Python >= 3.10 が必要です。

```bash
# Linux / macOS / Git Bash
./build.sh   # .venv を作成し、パッケージを（editable モードで）インストールし、インポートを検証します
./run.sh     # エントリポイントを実行します

# Windows (cmd)
build.bat
run.bat
```

`build.sh`/`build.bat` はバージョンを変更せず（上げるのは `python tools/hydra_project_tool.py bump` だけです）、実際のテストスイートを
実行します（`pytest tests/`）。引数なしの `run.sh` の予期される出力：

```text
HYDRA-UMC-VOICE-UI v0.3.0
Voice UI (Hailo-10) - local STT/TTS pipeline for hands-free robotic mission control.
```

実際のサブコマンドは、WAV ファイルを分析するか、すでに文字起こしされた
テキストを処理します：

```bash
./run.sh analyze-audio recordings/command.wav
./run.sh parse-intent "start mission alpha"

# Windows
run.bat analyze-audio recordings\command.wav
run.bat parse-intent "status of robot 3"
```

### 🩺 トラブルシューティング

* **`python: command not found` / ビルドがステップ 1 で失敗する。** `PATH` 上に Python >= 3.10 が必要です。Windows では [python.org](https://python.org) からインストールし、セットアップ中に「Add to PATH」がチェックされていることを確認してください。Linux/macOS では通常 `python3` という名前が使われます。
* **`build.sh` が venv をアクティブ化できない。** `python3 -m venv .venv` は、プラットフォームごとに異なる場所にアクティベートスクリプトを配置します：Linux/macOS では `.venv/bin/activate`、Windows（Git Bash から使用される Windows Python venv でも同様）では `.venv/Scripts/activate`。`build.sh` は既に両方のパスをチェックしています——それでも失敗する場合は、`.venv/` を削除して `./build.sh` を再実行し、ゼロから再構築してください。
* **`pip install -e .` が失敗する。** 通常は `.venv/` が古くなっていることが原因です。`.venv/` フォルダを削除して `./build.sh`/`build.bat` を再実行し、再作成してください。
* **`import OK` が一度も表示されない。** `python -c "import hydra_umc_voice_ui"` 自体が失敗したことを意味します——venv がアクティブな状態で再実行し、実際のトレースバックを確認してください。

## 📂 リポジトリの構成

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-VOICE-UI" width="100%">
</p>

<details>
<summary>ツリーのテキスト版</summary>

```text
HYDRA-UMC-VOICE-UI/
├── src/hydra_umc_voice_ui/          ソースコード
│   ├── __init__.py                  パッケージの説明とバージョン
│   ├── audio.py                     実際の WAV 読み込み + エネルギーによる音声活動検出
│   ├── intent.py                    実際のルールベース意図/エンティティパーサー + あいまいさを考慮した classify_intent()
│   ├── gateway.py                   Watchの認知フローが共有する、範囲を限定したテキスト→意図ゲートウェイ
│   ├── http_service.py              Watch→認知の音声経路のための小さなstdlib HTTP境界
│   ├── main.py                      エントリポイント + 実際の `analyze-audio`/`parse-intent` サブコマンド
│   └── ratelimit.py                 クライアントアドレスごとのスライディングウィンドウ式リクエスト制限 (1つのクライアントが確認リストを埋め尽くせないように)
├── tests/                           実際のテスト：WAV フィクスチャ、VAD、意図ルール、gateway、エンドツーエンド CLI
├── docs/                            ドキュメントとコマンドカタログ
├── images/                          README のバナーとスクリーンショット
├── deploy/
├── systemd/                         サービスユニット
├── tools/                           プロジェクトのツールと CI の検査
├── .github/                         CI ワークフローと Issue テンプレート
├── Dockerfile                       認証付き HTTP ゲートウェイ用の最小コンテナイメージ（非 root）
├── pyproject.toml                   パッケージのメタデータ
├── bump_version.py                  明示的なバージョン更新
├── bump_manifest_version.py         hydra-umc.project.json のバージョンをネイティブ版と同期(--sync)
├── build.sh / build.bat             venv 作成、インストール（dev エクストラ付き）、インポート検証、テスト実行
├── build-test.sh / build-test.bat   tools/build_test.py の非破壊ラッパー（バージョン/マニフェスト/CHANGELOGは変更しない）
├── run.sh / run.bat                 エントリポイントを実行（引数を転送、例：`analyze-audio`）
├── CHANGELOG.md                     各バージョンの変更点
├── hydra-umc.project.json           マニフェスト：バージョン、成熟度、ファミリー
└── test.sh                          テストを実行
```

</details>

## 🗺️ ロードマップと既知の制限

**現時点の既知の制限**

* **フェーズ 1：** Hailo-10 上での VLA エンジンのデプロイとマルチモーダル入力処理。
* **フェーズ 2：** 意味プランナーと群行動モデルおよび長期記憶の統合。
* **フェーズ 3：** 音声 UI の低遅延ローカル実行と産業用ノイズキャンセリング。
* **フェーズ 4：** 多言語サポート（英語、スペイン語、ドイツ語、フランス語）と Dashboard AI との完全統合。

## 🌍 言語

この README とリポジトリの文書は、英語・スペイン語・ドイツ語・フランス語・イタリア語・日本語・中国語・ポルトガル語（ポルトガル）の 8 言語で提供されています。8 つのファイルは同時に書かれ、同じ節と同じリンクを持つことを CI が確認します。 このリポジトリには独自の画面もメッセージカタログもないため、翻訳すべきインターフェース文字列はありません。

## 🔗 関連プロジェクト

本プロジェクトは、同じ作者(JuanenRac / Electro Hobby 3D)による HYDRA-UMC ロボティクスエコシステムの一部です。リクエストが実はこの中のどれかについてのものである可能性があるため、知っておく価値があります。

**親プロジェクト**
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — Hailo-10 コグニティブパイプライン(LLM/VLA/音声オーケストレーション)の統合ハブ。本リポジトリは、その自身のコグニティブパイプライン内における特定の段階・消費者として、この親の一部を成す。

**兄弟プロジェクト** —— HYDRA-UMC-COGNITIVE-NODE 自身の Hailo-10 コグニティブパイプラインにおける他の段階・消費者
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — MCU エラーコードに対する、実際のルールベースのタスク分解と意味的エラー復旧。
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — Vision-Language-Action モデル向けの、実際のアクショントークンのエンコード/デコードと軌道生成。
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — このエコシステム自身の Markdown ドキュメントに対する、標準ライブラリのみの実際の TF-IDF 文書検索。
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — エコシステム自身のための、ローカルでポリシーゲート付きのAIメンテナンス技術者 — 観察、診断し、修正を提案する;最上位の2つのリスクレベルは意図的にまだ実装されていない。

**直接関連**
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — リアルタイムのマルチロボット 3D 可視化を備えたウェブ制御ダッシュボード。本サービスと並ぶ、エコシステムのもう一つの音声制御サーフェス。
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — 本体搭載の 7 インチ DSI タッチスクリーン向けネイティブタッチ UI、CM5 自体に組み込み。本サービスと並ぶ、エコシステムのもう一つの音声制御サーフェス。

**エコシステムの他のプロジェクト**

*コアハードウェア&プラットフォーム*
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — ロボットアームのマザーボードの設計——NVIDIA Jetson Orin NX ホスト + デュアルコア STM32H757(CM5 はパイロット試験台として残る)、CAN-OTA/SPI-OTA 経由で最大 8 本のツールアームを統括することを目指す(ファームウェアは初期段階で、実装済みの基板はまだない)。
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — CM5 向けの再現可能な Raspberry Pi OS プロダクト層——読み取り専用エージェント、検証済み設定/プロファイル、WiFi 初回接続プロビジョニング。
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — すべてのブリッジが自身のコマンドを検証する共有 JSON-Schema 契約とソフトウェアのジョブゲート境界(認証済みの安全機能ではない)。
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — 外部マシン用コネクタのための宣言的アダプターマニフェストのレジストリとバリデーター。SDK 自身の契約という発想を外部マシンにまで拡張し、産業用ゲートウェイ系のプロジェクトを置き換えることはありません。

*コアバックエンド&クライアント*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — すべての制御クライアントが実際に通信する、本物のヘッドレスバックエンド(REST/WebSocket)。
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — 複数のサーバーを同時に扱えるデスクトップ(PySide6)スウォームコマンドセンター、スタンドアロン実行ファイルとしてパッケージ化。
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — 生体認証ログインとペアリングされた Wear OS コンパニオンを備えたネイティブ Android 制御アプリ。
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — リアルタイム WebSocket 同期を備えた iOS/iPadOS 制御アプリ(SwiftUI)。
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — 完成したモデルを STUDIO 自身のカタログへ送信するデスクトップ用グラフィカル URDF 作成/編集ツール。
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — HYDRA-UMC-EDITOR-URDF も編集する同じモデルカタログ内で、実在するパーツを変換/置換/削除/追加するデスクトップ STL モデルエディタ。
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — VDA 5050 MQTT パブリッシャーによる AGV/AMR フリートの調整境界(エミュレートしたフリートに対してのみテスト済み)。
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — GRBL ステータス/制御バイトへのアクセスを持つ、CNC セルの高レベルコーディネーター(エミュレーターに対してのみテスト済み)。
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — Boston Dynamics Spot コマンド送信機能を持つ、脚型/ヒューマノイドドロイドの調整境界(エミュレーターに対してのみテスト済み)。
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — キー/筐体/インターロックの GPIO 信号 3 系統を読み取るレーザーセルのコーディネーター(模擬チップに対してのみテスト済み。レーザーの武装や発射はできない)。
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — OpenPnP ピックアンドプレースの基板フローを安全に統括する高レベルコーディネーター。
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — 実際にゲート制御されたジョブコマンドを持つ、Moonraker/Klipper 3D プリンター向けの安全な調整境界。
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — 遅延インポートの rclpy ROS 2 トランスポートを持つコーディネーター(ROS 2 環境ではまだ実行していない)。
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — MAVLink コマンド送信機能を持つ、カメラ搭載 UAV の調整境界(エミュレーターに対してのみテスト済み)。

*URTC ツールプラットフォーム*
- **[URTC](https://github.com/JuanenRac/URTC)** — 物理的な Universal Robot Tool Controller 基板向けファームウェア、CAN バス経由の 25 以上のツールプロファイル。
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — URTC 基板用のデスクトップ GUI 書き込みツール、CAN-OTA およびフルチップ SWD/JTAG。
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — URTC 基板向けのデスクトップ CAN バスライブ診断ツール、ツールプロファイルごとに 1 パネル。
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — Web Serial API を使ったブラウザベースの URTC-TESTER の代替、ローカルインストール不要。
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — URTC の CAN バスの前に置くゲートウェイ：許可する識別子のリスト、レート制限、セッション鍵。コンピューター上でテスト済みで、実際のバスではまだ試していません。

*ビジョン AI ノード(Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — Hailo-8 ビジョンパイプラインの統合ハブ、段階ごとの実際のハードウェア準備状況チェック付き。
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — Hailo アーキテクチャ/チェックサムによる安全読み込み検証を備えた、実際のコンパイル済みモデルレジストリ。
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — 実際の HailoRT 統合境界を持つ、実際の GStreamer パイプライン + MediaMTX 設定生成器。
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — ゾーン状態を条件に承認する Position-Based Visual Servoing 補正則。カメラによる姿勢推定はまだない。
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — ファイルから物体位置を受け取る、ゾーン侵入・キャリブレーション鮮度・E-STOP 要求の v0 ロジック。検出器は接続されておらず、物理 E-STOP もまだ配線されていない。

*オーケストレーション&スウォーム*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — 実際の gRPC/Protobuf ヘルスレポート契約とミッションステートマシンを持つ統合ハブ。
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — 実際の HTTP API 上に構築された、優先度ベースの実際のジョブキュー(重複排除付き)。
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — リトライ/バックオフとアイデンティティ不一致検出を備えた、実際の gRPC ベースのフリートヘルスウォッチドッグ。
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — 実際の障害物/ワークスペース衝突検証を備えた、実際の RRT ベースの 3D 経路プランナー。
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — 複数セルの収束についてプロパティテストされた、実際の CRDT LWW-Element-Map 状態同期。

*デジタルツイン&シミュレーション*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — 実際のバージョン互換性同期契約を持つ、デジタルツインエンジンの統合ハブ。
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — シミュレーションと実機の間にソフトウェアの衝突インターロックを備えたハードウェア・イン・ザ・ループのルーター(実機なしでテスト済み)。
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — 実際の URDF サブセットに対する、実際の順運動学と関節限界検証。
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — YOLO/COCO アノテーションのエクスポート機能を持つ、実際のプロシージャル 2D シーンジェネレーター。

*データ&分析*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — 実際の取り込み/クエリ HTTP API を備えた、実際の sqlite3 ベースの時系列ストア。
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — ドリフト監視を備えた、実際の FFT + 統計ベースラインによる異常検知器。
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — DATALAKE の履歴に対する実際の OEE/稼働率計算、再現可能な CSV エクスポート付き。
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — シーケンス重複排除機能を備えた、DATALAKE への実際の CAN/WebSocket 取り込みパイプライン。

*産業用ゲートウェイ*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — 実際のコマンド許可リスト/バックプレッシャー層を持つ、産業用プロトコルへ中継する統合ハブ。
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — 実際のバイナリプロトコルクライアントセッションで検証された、実際の OPC-UA アドレス空間。
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — クライアント単位のオプション認証とトピック ACL を備えた、実際の MQTT ブローカー。
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — 縮退モード出力を備えた、実際の MTConnect `/probe` および `/current` XML エンドポイント。

*補完ツール&エコシステム運用*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — 誠実な統計フォールバックを備えた、DATALAKE/ANOMALY-DETECTOR 上のスマートサマリーと異常ハイライトパネル。
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — 実際の安定した終了コード契約を持つフリート CLI、HYDRA-UMC-SERVER 自身の API の本物のライブクライアント。
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — 触覚アラートのパターンとペアリング済みスマートフォンへの音声リレーを備えた WearOS コンパニオンアプリ(物理的なウォッチではまだ実行していない)。
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — 実際の工具 ID デコードと Smart Idle 予熱ロジックを備えた、基板搭載ラック用ファームウェア。
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — サーマル/RGB 検査ツールヘッド向けの、ファームウェアと実際の Python ビジョンコンパニオン。
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — このエコシステム内のすべてのリポジトリを検出・クローン・更新する、管理用デスクトップツール。
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — エコシステムの最新バージョンをプリロードした、書き込み可能なCM5イメージを構築するWindows/Linuxデスクトップツール。Raspberry Pi Imager方式の初回起動Wi-Fi/ユーザー/SSH設定を備える。
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — 保守インシデントコーディネーター: 低権限のエッジ役割がサニタイズされたインベントリ/ヘルスのスナップショットを収集し、コントロールプレーン役割がそれを読み取り専用でレンダリングして AI プロバイダーに診断の提案を依頼します - パッチを適用することも、何かをデプロイすることも決してありません。
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — 再現可能な開発ホスト（Raspberry Pi 5 / CM5）。エコシステムのソースコードを保管し、永続キューのもとで境界の明確なビルド/テストタスクを実行する。運用中の CM5 とは明確に異なる、開発専用の役割。

## 📚 ドキュメント

さらに読むには：

* [エコシステムのセキュリティ基準](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [エコシステムの脅威モデル](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [このリポジトリの変更履歴](CHANGELOG.md)
* [このリポジトリのライセンス](LICENSE.md)

## 🤝 コントリビュートとコミュニティ

* プルリクエストの前に `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py`（または `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`）を実行してください。`CI_VALIDATION=PASS` と表示される必要があります。この確認に `build.sh` や `build.bat` は使わないでください。ビルドは検査ではありません。
* 8 つの README は HYDRA-UMC-DOCS の 1 つのソースから書かれます。手で編集しないでください。ソースを変更し、`tools/make_readmes.py` で書き直します。
* 実行していないことを README に書かないでください。事実であれば「シミュレーションのみ」「実機では未確認」と書きます。
* [CONTRIBUTING.md](CONTRIBUTING.md)、[行動規範](CODE_OF_CONDUCT.md)、[SECURITY.md](SECURITY.md)、[SUPPORT.md](SUPPORT.md) を参照してください。

## 👤 作者

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 ライセンス

GPL-3.0-or-later - [LICENSE](LICENSE).
