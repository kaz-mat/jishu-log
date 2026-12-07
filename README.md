# Jishu（jishu-log）

[![CI](https://github.com/kaz-mat/jishu-log/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kaz-mat/jishu-log/actions/workflows/ci.yml)

日本語 | [English](README.en.md)

カテゴリ（読書、英語、プログラミングなど）ごとに学習時間を記録し、振り返るためのアプリです。名前は「自習」から付けました。

API（`backend/`）と、それを使う画面（`frontend/`、React・TypeScript）があります。画面は AI で生成し、自分でレビューしました。

## 作った理由

- Python、FastAPI、PostgreSQL、GitHub Actions を学び直し、その内容を形にするため
- 毎日、読書、英語、プログラミングなど複数の分野を学習しているので、分野ごとに記録できるアプリがほしかったため

## できること

- ユーザー登録とログイン（JWT）、ユーザーごとのタイムゾーン設定
- カテゴリの登録・変更・アーカイブ
- 学習記録の計測（開始・停止）と、手動での登録・修正・削除
- 集計：今日の合計、期間の合計と1日平均、連続学習日数、日ごとの推移、カテゴリ別の割合
- 画面：計測、ダッシュボード、記録（一覧と週表示）、カテゴリ管理、設定（タイムゾーン、日本語・英語、ダーク・ライト）

## 画面

デモ用のデータで撮影した、ダークテーマの画面です（ライトテーマにも対応しています）。

| ダッシュボード | 計測 |
| --- | --- |
| ![ダッシュボード：今日・直近7日・連続学習日数のカードと、日ごとの積み上げ棒グラフ、カテゴリ別のドーナツグラフ](docs/images/ja/dashboard.png) | ![計測：計測中の経過時間、カテゴリの選択、メモ、今日の合計と連続学習日数](docs/images/ja/timer.png) |

| 記録（週表示） | 記録（一覧） |
| --- | --- |
| ![記録の週表示：月曜始まりの1週間を、時間帯ごとの帯で表示](docs/images/ja/week.png) | ![記録の一覧：期間とカテゴリで絞り込み、日付ごとに表示](docs/images/ja/list.png) |

スマートフォンでは、記録の週表示が1日ずつの表示になります。

<img src="docs/images/ja/phone.png" width="300" alt="スマートフォンでの記録の日表示">

## 使っている技術

| 分類 | 技術 |
| --- | --- |
| API | Python 3.14、FastAPI、Pydantic |
| 画面 | React 19、TypeScript、Vite、Tailwind CSS、TanStack Query、React Router、Recharts、react-i18next |
| DB | PostgreSQL、SQLModel、Alembic |
| テスト・CI | pytest、Ruff、Vitest、oxlint、GitHub Actions |
| パッケージ管理 | uv（API）、npm（画面） |

## ローカルで動かす

### 必要なもの

- [uv](https://docs.astral.sh/uv/)（Python 3.14 がない場合は、uv が用意します）
- PostgreSQL 18
- Node.js（画面を動かす場合。版は `frontend/.nvmrc`）

### 1. リポジトリを取得する

```bash
git clone https://github.com/kaz-mat/jishu-log.git
cd jishu-log/backend
```

以降のコマンドは `backend/` で実行します。

### 2. DB を作る

管理者権限のあるユーザーで PostgreSQL に接続し（例：`psql -d postgres`）、次の SQL を実行します。`<パスワード>` は置き換えてください。

```sql
CREATE ROLE jishu LOGIN PASSWORD '<パスワード>';
CREATE DATABASE jishu OWNER jishu;       -- 開発用
CREATE DATABASE jishu_test OWNER jishu;  -- テスト用
```

記録の時間が重ならないようにするため、マイグレーションで拡張機能 `btree_gist` を有効にします。接続するユーザーには DB の `CREATE` 権限が必要です（上のように所有者にすれば満たせます）。

### 3. 設定する

```bash
cp .env.example .env
```

`.env` に次の値を記入します。`.env` はリポジトリに含めません。

| 変数 | 内容 |
| --- | --- |
| `DATABASE_URL` | 開発用の DB。例：`postgresql+psycopg://jishu:<パスワード>@localhost:5432/jishu` |
| `TEST_DATABASE_URL` | テスト用の DB。例：`postgresql+psycopg://jishu:<パスワード>@localhost:5432/jishu_test` |
| `JWT_SECRET` | 32文字以上のランダムな値。`python3 -c "import secrets; print(secrets.token_hex(32))"` で作れます |
| `CORS_ORIGINS` | 省略可。API の呼び出しを許可する画面のアドレス（既定は `["http://localhost:5173"]`） |

パスワードに `@` や `/` などの記号を含める場合は、URL エンコードが必要です。

### 4. 起動する

```bash
uv sync                      # 依存のインストール
uv run alembic upgrade head  # テーブルの作成
uv run fastapi dev           # 開発サーバーの起動
```

http://127.0.0.1:8000/docs で、API の一覧を見ながら実際に呼び出せます。

### 5. 使ってみる（API）

`/docs` の画面では、`POST /auth/register` で登録した後、右上の「Authorize」で `username` にメールアドレス、`password` にパスワードを入力するとログインできます。

`curl` では次のように呼び出します。

```bash
# ユーザー登録
curl -X POST http://127.0.0.1:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email": "you@example.com", "password": "password123", "timezone": "Asia/Tokyo"}'

# ログイン（応答の access_token を TOKEN に入れる）
curl -X POST http://127.0.0.1:8000/auth/login \
  -d 'username=you@example.com' -d 'password=password123'
TOKEN='<access_token>'

# カテゴリの登録
curl -X POST http://127.0.0.1:8000/categories \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name": "English", "color": "#4F8EF7"}'

# 計測の開始（category_id は、上の応答の id）と停止
curl -X POST http://127.0.0.1:8000/sessions/start \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"category_id": 1, "note": "単語"}'
curl -X POST http://127.0.0.1:8000/sessions/stop -H "Authorization: Bearer $TOKEN"

# 時間を指定した手動の登録
curl -X POST http://127.0.0.1:8000/sessions \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"category_id": 1, "started_at": "2026-12-01T20:00:00+09:00", "ended_at": "2026-12-01T21:00:00+09:00"}'

# 集計
curl "http://127.0.0.1:8000/stats/summary?from=2026-12-01&to=2026-12-07" \
  -H "Authorization: Bearer $TOKEN"
```

### 6. 画面を起動する

API を起動したまま、別のターミナルで実行します。

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

ブラウザで http://localhost:5173 を開き、ユーザー登録から始めます。登録時には、ブラウザのタイムゾーンが送られ、設定画面で変えられます。

| 設定 | 内容 |
| --- | --- |
| `VITE_API_URL` | 画面が呼び出す API のアドレス。省略すると `http://127.0.0.1:8000`。変える場合は `frontend/.env.example` を `frontend/.env.local` にコピーして書き換えます。`VITE_` で始まる値はビルド結果に含まれて誰でも読めるので、秘密情報は書きません |
| `CORS_ORIGINS`（API 側） | 画面のアドレスを許可します。既定の `http://localhost:5173` のままなら、設定は要りません |

API を変えたときは、API を起動した状態で `npm run generate:api` を実行すると、`/openapi.json` から TypeScript の型が作り直されます。

## API 一覧

リクエストと応答の詳細は、起動後の `/docs` か [docs/spec.md](docs/spec.md) を参照してください。`GET /health`、登録、ログイン以外はログインが必要です。

| 分類 | メソッドとパス | 内容 |
| --- | --- | --- |
| 運用 | `GET /health` | 稼働確認 |
| 認証 | `POST /auth/register` | ユーザー登録 |
| 認証 | `POST /auth/login` | ログインして JWT を受け取る |
| ユーザー | `GET /users/me` | 自分の情報 |
| ユーザー | `PATCH /users/me` | タイムゾーンの変更 |
| カテゴリ | `GET /categories` | 一覧 |
| カテゴリ | `POST /categories` | 登録 |
| カテゴリ | `PATCH /categories/{id}` | 変更、アーカイブ |
| カテゴリ | `DELETE /categories/{id}` | 削除（記録がない場合のみ） |
| 計測 | `POST /sessions/start` | 開始 |
| 計測 | `POST /sessions/stop` | 停止 |
| 計測 | `GET /sessions/current` | 計測中の記録 |
| 記録 | `GET /sessions` | 一覧（期間、カテゴリで絞り込み） |
| 記録 | `POST /sessions` | 手動で登録 |
| 記録 | `PATCH /sessions/{id}` | 修正 |
| 記録 | `DELETE /sessions/{id}` | 削除 |
| 集計 | `GET /stats/summary` | 今日と期間の合計、1日平均、連続学習日数 |
| 集計 | `GET /stats/daily` | 日ごと・カテゴリごとの合計 |
| 集計 | `GET /stats/by-category` | カテゴリ別の合計と割合 |

## エラーの応答

エラーには、変わらない `code` と英語の `detail` が入ります。画面は `code` を見て、表示する言語の文章を選びます。

```json
{"code": "category_name_taken", "detail": "A category with this name already exists"}
```

入力の型の誤り（422）は、`code` が `validation_error`、`detail` が FastAPI の標準の配列です。コードの一覧は [docs/spec.md](docs/spec.md) にあります。

## 設計判断

### タイマーはサーバーで管理する

開始時刻をサーバーの DB に保存し、終了するまで `ended_at` を空にします。ブラウザを閉じても計測は消えず、別の端末から確認や停止もできます。

### 大事なルールは API と DB の両方で守る

| ルール | API | DB |
| --- | --- | --- |
| 計測中は1人1件まで | 開始の前に確認する | 部分ユニークインデックス（`ended_at` が空の行だけが対象） |
| 記録の時間は重ならない | 登録と修正の前に確認する | 排他制約（`btree_gist`、`tstzrange`） |

API の確認は、分かりやすいエラーを返すためのものです。ただし、同時に届いたリクエストは両方とも確認を通ることがあるので、最後は DB の制約で防ぎ、409を返します。

### 時刻は UTC で保存し、ユーザーのタイムゾーンで集計する

保存する値は UTC にそろえ、日の区切りはユーザーごとのタイムゾーンの0時にします。集計では PostgreSQL の `AT TIME ZONE` で変換するので、夏時間で1日が23時間や25時間になる日も扱えます。タイムゾーンを変えると、過去の記録も新しいタイムゾーンで集計し直されます。

日をまたぐ記録は、ユーザーのタイムゾーンの0時で分け、各日の分をその日に数えます（23:30〜翌0:30 なら、前日に30分、翌日に30分）。開始した日にまとめて数える方法も考えましたが、止め忘れた計測や長い記録が1日に集中して、1日の合計が24時間を超えてしまうため、按分にしました。一方、記録の一覧は開始した日で絞り込むので、同じ記録の日付が集計と一覧で違って見えることがあります。

実装中に、PostgreSQL と Python で変換結果が違うタイムゾーン名があることが分かり、次のように対応しました。

- `CET`、`EET`、`MET`、`WET` は、PostgreSQL では略称として扱われ夏時間が反映されないため、受け付けない
- 双方が持つタイムゾーンのデータの版が違うと、一部の地域で結果がずれるため、記録の一覧、集計、「今日」の判定を PostgreSQL にそろえる

### JWT は localStorage に保存する

毎日使うアプリなので、ページを再読み込みしたりブラウザを閉じたりした後も、ログインを保ちたいと考えました。保存先はブラウザの `localStorage` です。メモリだけに置くと、再読み込みのたびにログインし直しになります。

`localStorage` は、ページ内で不正なスクリプトが動くと読み取られる危険があります。そのため、HTML の文字列をそのまま画面に差し込まず（React の標準の描画だけを使う）、依存するライブラリを必要なものに絞っています。トークンの有効期限は7日で、401 を受けたら保存したトークンを消してログイン画面に戻します。Cookie（`HttpOnly`）にすると、スクリプトから読めなくなる代わりに、CSRF 対策が必要になります。この API は Cookie を使わない設計なので採りませんでした。

### 画面のエラーは `code` で判別する

API のエラーには、変えない `code` と、英語の `detail` が付きます。画面は `detail` の文章ではなく `code` で、画面の言語（日本語・英語）の文章を選びます。`code` の抜けは、型チェックで見つかるようにしています。

入力の型の誤り（422）の `detail` には、入力した値（パスワードを含む）が入るので、画面にもログにも出しません。分かる入力の誤りは、送る前に画面でも確認します。

### 今の規模に合わせて見送ったこと

- 記録の一覧は期間で絞り込めるので、ページングは入れていません
- 連続学習日数は、毎回、今日までの全記録を日ごとに集計して求めます。記録が大きく増えた場合は見直します

## 作り方

自分を利用者（顧客）に見立て、課題 → 要件 → 実装の順で進めています。これから毎日使い、気づいた点を改善します。

- API の仕様は自分で決めて [docs/spec.md](docs/spec.md) にまとめ、仕様を変えるときは先にこのファイルを更新しています
- 開発には Claude Code を使い、計画と差分を確認しながら進めています。コードはすべて自分でレビューしています
- 作業は GitHub の Issue で分け、テストを付けたプルリクエストを CI が通ってからマージしています
- 画面は AI で生成し、型、API の呼び出し方、エラーの表示、JWT の保存場所を自分でレビューしました

## テストとコードの確認

### API（`backend/`）

```bash
uv run pytest                # テスト（TEST_DATABASE_URL の DB を使う）
uv run ruff check .          # Lint
uv run ruff format --check . # 整形の確認
```

テストは開発用と同じ名前の DB では実行されません。書き込んだデータは、テストごとに取り消します。

### 画面（`frontend/`）

```bash
npm run lint       # oxlint
npm run typecheck  # 型チェック
npm test           # Vitest（日時の変換と表示の関数など）
npm run build      # ビルド
```

プルリクエストと `main` への push では、GitHub Actions が、`backend/` と `frontend/` の変更に応じて同じ確認を実行します。

## リポジトリ構成

| パス | 内容 |
| --- | --- |
| `backend/` | FastAPI の API |
| `frontend/` | 画面（React・TypeScript） |
| `docs/spec.md` | 仕様 |
