# Claude Runner on GCP 実装計画

## 📋 システム概要

Claude API を GCP 上で自動実行するランナー基盤。
Cloud Scheduler による定期タスク実行を主軸に、Webhook/Pub/Sub によるイベント駆動実行にも対応する。

Cloud Run Service として稼働し、HTTP リクエストをトリガーに Claude がタスクを自律的に処理する。

### アーキテクチャ

```
[定期実行]
Cloud Scheduler ──HTTP POST──→ Cloud Run Service (claude-runner)
                                    │
[イベント駆動]                       ├──→ Anthropic API (Claude)
Pub/Sub / Webhook ──HTTP POST──→    ├──→ Cloud Firestore (タスク履歴・状態)
                                    ├──→ Secret Manager (API キー)
                                    └──→ (将来) remote_mcp の MCP サーバー
```

---

## ✅ システム作成ルール

### 1. Git 管理
- プロジェクト開始時に必ず git init を行う
- 各フェーズ完了時・意味のある単位でこまめにコミットする
- コミットメッセージは変更内容が分かるように記載する
- .gitignore を適切に設定する（APIキー・秘密情報は絶対にコミットしない）

### 2. README 管理
- README.md にシステムの仕様を記載する
- 記載内容：システム概要・機能一覧・使い方・環境構築手順・技術スタック
- 実装が進んだら README も随時更新する

### 3. plan.md 管理
- 実装前にこのファイルでフェーズ・手順を設計する
- 各フェーズの細かい作業は Cursor 実装時に判断してよい
- フェーズ完了時に [ ] → [x] とステータスを更新する

---

## 🗂️ 技術スタック

| 項目 | 内容 |
|------|------|
| 言語 | Python 3.12 |
| Claude SDK | `anthropic` (Anthropic Python SDK) |
| HTTP フレームワーク | FastAPI (軽量・非同期対応) |
| インフラ | Cloud Run Service |
| トリガー | Cloud Scheduler (定期) / HTTP Webhook (イベント駆動) |
| タスク履歴 | Cloud Firestore |
| シークレット管理 | Secret Manager |
| CI/CD | Cloud Build |
| GCP プロジェクト | `kurukuru-data-platform` |

### SDK 選定理由

**Anthropic SDK を採用**（Agent SDK ではなく）：
- Agent SDK はエージェントループ・ガードレール等が組み込み済みで便利だが、まだ新しく変更が多い
- Anthropic SDK はシンプルで安定しており、tool use で十分にエージェント的な動作が可能
- 将来 Agent SDK に移行したくなったら、タスク定義部分はそのまま再利用できる設計にしておく

---

## 📁 ディレクトリ構成

```
claude_on_gcp/
└── claude_runner/
    ├── plan.md
    ├── README.md
    ├── Dockerfile
    ├── requirements.txt
    ├── cloudbuild.yaml
    ├── .env.example
    ├── .gitignore
    └── src/
        ├── main.py              # FastAPI エントリーポイント
        ├── config.py            # 環境変数・Secret Manager 読み込み
        ├── runner.py            # Claude API 呼び出し・エージェントループ
        ├── tasks/
        │   ├── __init__.py
        │   ├── registry.py      # タスク定義の登録・取得
        │   └── example.py       # サンプルタスク
        └── tools/
            ├── __init__.py
            └── base.py          # Claude tool use 用のツール定義基盤
```

---

## 🚀 実装フェーズ

### Phase 1: 環境構築
- [x] `claude_on_gcp/claude_runner/` ディレクトリ作成
- [x] git init・.gitignore 作成
- [x] requirements.txt 作成（anthropic, fastapi, uvicorn, google-cloud-firestore, google-cloud-secret-manager）
- [x] .env.example 作成
- [x] Dockerfile 作成
- [x] README.md 初版作成
**ステータス:** 完了

---

### Phase 2: コア実装（Claude Runner）
- [x] `src/config.py` — 環境変数読み込み・Secret Manager 連携
- [x] `src/runner.py` — Claude API 呼び出しのコアロジック
  - メッセージ送信 → tool use レスポンス → ツール実行 → 再送信のループ
  - タイムアウト・リトライ・エラーハンドリング
- [x] `src/tools/base.py` — tool use 用のツール定義インターフェース
  - ツールのスキーマ定義と実行を統一的に扱う仕組み
**ステータス:** 完了

---

### Phase 3: タスク管理・HTTP エンドポイント
- [x] `src/tasks/registry.py` — タスク定義の登録・ルックアップ
  - タスク名 → (system prompt, tools, 設定) のマッピング
- [x] `src/tasks/example.py` — サンプルタスク（動作確認用）
- [x] `src/main.py` — FastAPI アプリ
  - `POST /run` — タスク名を受け取り Claude を実行
  - `GET /health` — ヘルスチェック
  - `GET /tasks` — 登録済みタスク一覧
  - `POST /run/scheduler` — Cloud Scheduler 用エンドポイント
- [ ] 認証ミドルウェア（Cloud Scheduler / 内部通信用の OIDC トークン検証）→ Phase 5 で実装
**ステータス:** 完了

---

### Phase 4: タスク履歴・Firestore 連携
- [x] Firestore にタスク実行履歴を保存
  - タスク名、開始/終了時刻、ステータス、結果サマリー、トークン使用量
- [x] 実行結果の照会エンドポイント `GET /history`
**ステータス:** 完了

---

### Phase 5: GCP デプロイ・Cloud Scheduler 設定
- [x] Cloud Build（cloudbuild.yaml）設定
- [ ] Cloud Run Service へデプロイ（手動実行）
- [ ] Secret Manager に Anthropic API Key を登録（手動実行）
- [ ] Cloud Scheduler ジョブ作成（手動実行）
- [ ] OIDC 認証の設定（cloudbuild.yaml に --no-allow-unauthenticated 設定済み）
**ステータス:** コード準備完了（デプロイは手動実行）

---

### Phase 6: テスト・動作確認
- [x] ローカルでサーバー起動確認（uvicorn）
- [x] GET /health — 正常応答確認
- [x] GET /tasks — タスク一覧取得確認（hello, summarize）
- [x] POST /run — API Key 未設定時の適切なエラーハンドリング確認
- [ ] POST /run — API Key 設定後のサンプルタスク実行確認
- [ ] Cloud Run 上でヘルスチェック確認（デプロイ後）
- [ ] Cloud Scheduler → タスク自動実行確認（デプロイ後）
- [ ] Firestore に履歴が保存されることを確認（デプロイ後）
**ステータス:** ローカル基本動作確認完了

---

## 📝 メモ・決定事項

### 認証方式
- Cloud Scheduler → Cloud Run の認証は **OIDC トークン** を使用（GCP 標準）
- 外部 Webhook からの呼び出しは Phase 6 以降で検討（API Key or IAM）

### MCP 連携（将来検討）
- remote_mcp の MCP サーバーと連携する場合、`src/tools/` にMCPクライアントを追加する想定
- 現時点では Runner 内にツールを直接実装し、必要になったら MCP 経由に切り替える

### Anthropic API Key 管理
- Secret Manager シークレット名: `anthropic-api-key`
- Cloud Run サービスアカウントに secretAccessor ロールを付与

### コスト概算（月額）
| リソース | 概算 |
|---|---|
| Cloud Run（タスク実行時のみ課金） | ~$5–20（実行頻度次第） |
| Anthropic API | タスク内容・頻度次第 |
| Cloud Scheduler | 無料枠内（3ジョブまで） |
| Firestore | ~$0–5 |
| Secret Manager | ~$0.10 |
