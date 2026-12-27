# Jishu（jishu-log）

カテゴリごとに学習時間を記録し、ダッシュボードで振り返るアプリ。
FDE志望のポートフォリオ兼、学習のためのプロジェクトです。
仕様の詳細は下記のファイルにあります。仕様と矛盾する実装はしないでください。

@docs/spec.md
@docs/coach-spec.md

## リポジトリ構成

- `backend/`：FastAPI のAPI（課題1の本体）
- `frontend/`：React・TypeScript の画面（AIで生成し、人がレビューする）
- `docs/`：仕様（spec.md）と設計判断のメモ

## 技術スタック

- Python、FastAPI、Pydantic、SQLModel、Alembic
- PostgreSQL（ローカルは既存の環境、CIは GitHub Actions のサービスコンテナ）
- pytest、GitHub Actions
- パッケージ管理は uv

## よく使うコマンド

初回は `backend/.env.example` を `backend/.env` にコピーして、接続先を記入する。

- 依存のインストール：`cd backend && uv sync`
- 開発サーバー：`cd backend && uv run fastapi dev`（API の画面は http://127.0.0.1:8000/docs）
- テスト：`cd backend && uv run pytest`
- Lint：`cd backend && uv run ruff check .`
- 整形：`cd backend && uv run ruff format .`
- マイグレーションの作成：`cd backend && uv run alembic revision --autogenerate -m "説明"`
- マイグレーションの適用：`cd backend && uv run alembic upgrade head`

## 進め方のルール（学習が目的なので必ず守る）

- コードを書く前に、何をどの順で作るかの計画を示し、私の確認を待つ
- 1回の変更は1機能とそのテストまでにする。大きな変更をまとめて行わない
- 初めて使う書き方やライブラリは、なぜそれを選ぶのかを短く説明する
- テストを先に、または同時に書く。正常系と異常系（401・404・409・422）の両方
- 仕様にない機能を勝手に足さない。仕様で決まっていないことは質問する

## コーディングの約束

- 時刻は必ずタイムゾーン付きで扱い、DBにはUTCで保存する（naive な datetime を使わない）
- エラーのステータスコードは spec.md の API一覧に合わせる
- 型ヒントを必ず付ける
- 秘密情報（JWTの鍵、DBの接続情報）は環境変数から読み、リポジトリに入れない
- コミットメッセージはConventional Commits形式、英語で書く

## Jishu Coach（`coach/`）の約束

- coach は Jishu の DB に直接触らず、利用者の JWT を付けて Jishu の API を呼ぶ
- ノートの検索は必ず user_id で絞る
- LLM と Jishu の API はテストでは偽物に差し替える（CI で API キーを使わない）
- `backend/` には手を入れない（必要になったら、先に仕様で理由を書く）

## タスク管理
- タスクは GitHub の Issue で管理している。Issue 番号を言われたら `gh issue view <番号>` で内容を読んでから計画を立てる
- プルリクエストは `gh pr create` で作り、説明に `Closes #<番号>` を入れる