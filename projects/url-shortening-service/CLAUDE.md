# CLAUDE.md — URL Shortening Service

AI（Claude Code）がこのフォルダで作業するときのルール。

## 1. このアプリは何か

- roadmap.sh の課題「URL Shortening Service」を、**本編とは独立した Django アプリ**として作る。画面（React）も一緒に作る
- 何を作るかは `docs/requirements.md` に書いてある。**要件の正はこのファイルだけ**
- 今の範囲は `POST /shorten` だけ。ほかのエンドポイントは作らない
- **このアプリは「育てながら学ぶ」題材**（`docs/_prompt.md` §0.6、2026-12-12 から）。AI が実装を全部仕上げるのではなく、回ごとに次の順で作る
  1. AI がその回の完成版を作り、動かして確かめ、`見本: 第<N>回` としてコミットする（タグ `l<NN>-sample`）
  2. AI が、その回で学ぶ行だけを消して `✍️ 第<N>回 穴<番号>` の印を置き、`穴: 第<N>回` としてコミットする（タグ `l<NN>-holes`）
  3. AI が教材 `docs/lessons/<NN>-<名前>.md` を書く。**穴は人間が書く。AI は穴を埋めない**（人間に頼まれて答え合わせをするときを除く）

## 2. 技術スタック

| 種類 | 使うもの |
|---|---|
| 言語 | Python 3.14 |
| フレームワーク | Django 5.2 / Django Ninja 1.7（Pydantic 2） |
| DB | MySQL 8.4（本編の Docker コンテナを共有。データベース名は `shortener`） |
| テスト | pytest / pytest-django / Ninja の `TestClient` |
| 道具 | uv / ruff / mypy + django-stubs |

- 仮想環境（`.venv`）はリポジトリ直下のものを共有する。**新しいライブラリは勝手に追加しない**（必要なら理由を添えて人間に聞く）
- 設定は**このフォルダ専用の `.env`** から読む（`DB_NAME=shortener`）。リポジトリ直下の本編の `.env` は読まない・使わない
  - 本編の学習用データベース（`blog`）を誤って使わないため。設定ファイルに書いてあるとおりのデータベースを使う形にする
  - コミットするのは値の入っていない `.env.example` だけ。`.env` は Git の対象外（確認済み）
- タイムゾーンは `TIME_ZONE = "UTC"`

## 3. 置き場所

```
projects/url-shortening-service/
├── CLAUDE.md          このファイル
├── docs/              要件・設計（人間が書く）、lessons/（教材。AI が書く）、setup-db.sql
├── frontend/          画面（React + Vite。ポート 5174）
├── manage.py
├── mypy.ini           このフォルダ専用の mypy 設定
├── pytest.ini         このフォルダ専用の pytest 設定
├── shortener_project/ 設定（settings.py / urls.py）
└── shortener/         アプリ本体（models.py / api.py / tests/）
```

- 設定パッケージ名を `config` にしない（本編の `config` と名前がぶつかるため）
- `frontend/` の書き方は、Zed の保存時の整形（Prettier）に合わせる: 文字列は `"…"`、行末に `;`、字下げは4文字。設定は `frontend/.prettierrc.json`（`tabWidth: 4`）。見本もこの形で書く（2026-12-13 に人間が決めた。見本と答え合わせで全行が違って見えないようにするため）

## 4. コマンド

**すべてこのフォルダ（`projects/url-shortening-service/`）で実行する。**

```sh
uv run python manage.py runserver 8001   # 本編（8000）と同時に動かせるよう 8001
DEBUGPY=1 uv run python manage.py runserver 8001   # Zed のデバッガ（.zed/debug.json の「サーバにアタッチ」）を 5678 番で待つ
uv run python manage.py makemigrations
uv run python manage.py migrate
uv run pytest                            # このフォルダの pytest.ini を使う
uv run ruff check . && uv run ruff format --check .
uv run mypy .

cd frontend && npm run dev               # 画面を http://localhost:5174 で開く（本編の 5173 と同時に動かせる）
```

## 5. やってはいけないこと

- **このフォルダの外のファイルを変更しない**（本編の `blog/`・`shop/`・`config/`、リポジトリ直下の `pyproject.toml` など）
- **MySQL の設定（データベースの作成、権限の付与など）を自分で実行しない**。実行するコマンドを書いて人間に渡し、人間が実行する
- **要件に無い機能を足さない**（短縮コードの指定、リダイレクト、一覧、認証など）。画面は、要件にある API を呼んで結果を見せるものだけ作る
- **要件に書いてあることを、出典（roadmap.sh）の例に合わせて変えない**（例: `id` は数値。出典の例は文字列だが従わない）
- **曖昧なところを推測で埋めない**。要件で決まっていないことに当たったら、実装を止めて人間に質問する
- テストを通すために、テストや要件の方を書き換えない

## 6. 進め方

1. 人間に指示された回を**1回ぶんだけ**作る（§1 の 見本 → 穴 → 教材 の順）。1回で足す要件は、受け入れ条件のうち1つか2つまで
2. 見本では、その回の受け入れ条件をテストに書く → 実装する → テストを通す → 画面から動かして確かめる
3. 終わったら、何を変えたか・どの受け入れ条件を満たしたか・迷ったところを短く報告する

## 7. 完了の定義

**見本のコミット**で、次がすべて満たされたら完了。1つでも満たせなければ、完了と報告しない。穴のコミットでは、穴に関わるテストが落ちてよい（人間が穴を埋めると通る）。

- [ ] `uv run pytest` が全部通る
- [ ] `uv run ruff check .` と `uv run mypy .` でエラーが無い。`frontend/` で `npx tsc -b` と `npm run lint` が通る
- [ ] その回までに足した受け入れ条件それぞれに、対応するテストがある（すべての受け入れ条件は、最後の回までにそろえる）
- [ ] 画面から実際に操作して、その回の「できるようになること」が動いた
- [ ] このフォルダの外のファイルを変更していない
