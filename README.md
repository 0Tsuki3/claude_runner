# Claude Runner on GCP

Claude API を GCP 上で自動実行するランナー基盤。
Cloud Scheduler による定期タスク実行を主軸に、Webhook によるイベント駆動実行にも対応する。

## アーキテクチャ

```
[定期実行]
Cloud Scheduler ──HTTP POST──→ Cloud Run Service (claude-runner)
                                    │
[イベント駆動]                       ├──→ Anthropic API (Claude)
Pub/Sub / Webhook ──HTTP POST──→    ├──→ Cloud Firestore (タスク履歴・状態)
                                    ├──→ Secret Manager (API キー)
                                    └──→ (将来) remote_mcp の MCP サーバー
```

## 技術スタック

| 項目 | 内容 |
|------|------|
| 言語 | Python 3.12 |
| Claude SDK | `anthropic` (Anthropic Python SDK) |
| HTTP フレームワーク | FastAPI |
| インフラ | Cloud Run Service |
| トリガー | Cloud Scheduler / HTTP Webhook |
| タスク履歴 | Cloud Firestore |
| シークレット管理 | Secret Manager |
| CI/CD | Cloud Build |

## ディレクトリ構成

```
claude_runner/
├── plan.md              # 実装計画
├── README.md
├── Dockerfile
├── requirements.txt
├── .env.example
├── .gitignore
└── src/
    ├── main.py          # FastAPI エントリーポイント
    ├── config.py        # 環境変数・Secret Manager 読み込み
    ├── runner.py        # Claude API 呼び出し・エージェントループ
    ├── tasks/
    │   ├── registry.py  # タスク定義の登録・取得
    │   └── example.py   # サンプルタスク
    └── tools/
        └── base.py      # Claude tool use 用のツール定義基盤
```

## ローカル開発

### セットアップ

```bash
cd claude_runner
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 環境変数

```bash
cp .env.example .env
# .env を編集して ANTHROPIC_API_KEY を設定
```

### 起動

```bash
uvicorn src.main:app --reload --port 8080
```

### エンドポイント

| メソッド | パス | 説明 |
|---------|------|------|
| `GET` | `/health` | ヘルスチェック |
| `GET` | `/tasks` | 登録済みタスク一覧 |
| `POST` | `/run` | タスク実行 |
| `GET` | `/history` | タスク実行履歴 |

## デプロイ

Cloud Build でビルド・デプロイする:

```bash
gcloud builds submit --config cloudbuild.yaml
```
