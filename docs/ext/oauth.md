# MX: oauth — OAuth 2.0（最後に OpenID Connect）

**前提**: `session-auth`（`auth.login()` で控えを書ける）。✅ 済み
**新しく必要なもの**: Keycloak（コンテナ。`compose.yaml` に足す。外のサービスのアカウントは作らない）
**ステップ**: 4つ

| ステップ | 問い |
| --- | --- |
| oauth-1 | このアプリに合言葉を渡さずに、入るには？（流れを手でたどる） |
| oauth-2 | 受け取った「許可」で、Django にログインするには？ |
| oauth-3 | 途中で許可を横取りされたら？（`state` と PKCE） |
| oauth-4 | 「この人はだれか」を、ちゃんと受け取るには？（OpenID Connect） |

---

## oauth-1: 合言葉を渡さずに、「許可」だけ渡す

**❓ この回の問い**: Basic・セッション・JWT は、どれも**このアプリに合言葉を渡して**ログインした。
→ **「GitHub でログイン」のように、このアプリには合言葉を渡さずに入るには？**

**作るもの**: (1) 手元で動く「ログイン専門のサーバー」Keycloak (2) そこに、このアプリと利用者を登録する設定 (3) ブラウザと curl で、OAuth の流れを1回、手でたどる
**重要度**: 🔴 毎日使う — 「Google でログイン」「GitHub でログイン」は、ぜんぶこの流れ。会社のシステムでも、ログイン専門のサーバーを1つ置く形がふつう
**前ステップとの接続**: Django のコードは、まだ書かない。今日は流れを目で見るだけ。次の oauth-2 で、Django につなぐ

> 🧒 **かみくだくと**: **OAuth**（オーオース）は、合言葉を**ログイン専門の窓口**にだけ見せて、アプリには「この人は OK」という**許可**だけを渡す入り方。
> マンションの管理人に鍵を預けず、「宅配の人を1回だけ入れていい」という**入館証**だけ渡すのと似ている。

### 準備（毎回）

いつもと同じ（Docker Desktop → `docker compose up -d` → `uv run python manage.py runserver`）。今日から、`docker compose up -d` で Keycloak も一緒に起動する。

### 🔁 前回の思い出し

2-6 で作った JWT のアクセストークン（身分証）。中には何が書いてあって、サーバーは何を確かめれば本物と分かった？（「分からない」でよい）

<details><summary>答え</summary>

`user_id`（だれの身分証か）と、サーバーの**署名**。署名を確かめれば、台帳を見ずに本物と分かった。
今日、Keycloak からもらう身分証も、同じ JWT です。今度は**Keycloak が**署名します。中に何が書いてあるかを、③ でのぞきます。

</details>

### 🧭 全体の中のいま

```
ブラウザ → 【Keycloak（ログイン専門の窓口。合言葉はここだけ）】→ ブラウザ → Django（code だけ届く）
curl → 【Keycloak】（code を身分証に引きかえる）
```

今日は、Django の中の図は変わりません。**Django の外**に、新しい窓口が1つ増えます。

🖼️ `docs/visual/django-inside.html` で「oauth-1」を押す。「▶ 許可の流れ」を流して、合言葉が**どこまで**行くかを見る。

### 🗺️ 今日の地図

```
① Keycloak を足す         compose.yaml            ログイン専門の窓口を、コンテナで動かす
② アプリと利用者を登録     keycloak/realm.json     「django-app」と「kc-hanako」を Keycloak に教える
③ 流れを手でたどる         コマンド（＋ブラウザ）   ブラウザでログイン → code → curl で身分証に引きかえる
```

### 🛠️ 先に自分で決める

「GitHub でログイン」を押した。あなたの GitHub の合言葉を、**このアプリ（Django）は知る？**

- **A**: 知る（アプリが GitHub に代わりに送る）
- **B**: 知らない（GitHub の画面で入力し、アプリには許可だけ届く）

<details><summary>考え方</summary>

**B**。合言葉を入力するのは、ログイン専門の窓口（GitHub）の画面です。アプリに届くのは、**1回だけ使える引換券**（`code`）です。
A だと、アプリが悪かったり、漏らしたりすれば、GitHub の合言葉がばれます。OAuth は「アプリを信じきらなくてよい」ためのしくみです。③ で、合言葉が Django に届かないことを確かめます。

</details>

### oauth-1-0. このステップの初出

**道具**: Keycloak（ログイン専門のサーバー）
**OAuth の言葉**: クライアント（`client_id`・`client_secret`）/ リダイレクト URI / 認可コード（`code`）/ トークンエンドポイント

| OAuth の言葉 | 今日の中で、だれのこと | かみくだくと |
| --- | --- | --- |
| 認可サーバー | Keycloak | 合言葉を確かめて、許可を出す窓口 |
| クライアント | Django（`django-app`） | 許可をもらって使うアプリ |
| リソースオーナー | `kc-hanako` | 許可を出す本人 |

---

### チャンク①: Keycloak を足す（`compose.yaml`）

**🤔 先に考える**: Docker 教材の PJ で、コンテナを compose に足したとき、最低限なにを書いた？（イメージ・ポート・…）
（「分からない」でよい）

<details><summary>答え</summary>

`image`（何を動かすか）・`ports`（外からの入口）・`environment`（設定）・`volumes`（ファイルを渡す）。今日も同じ4つ ＋ `command`（起動のしかた）です。

</details>

**🎯 書くもの**: `compose.yaml` の `services:` に、`db` の下へ `keycloak` を足す。
- イメージは `quay.io/keycloak/keycloak:26.4`
- 起動のしかたは `start-dev --import-realm`（開発用に起動し、設定ファイルを読み込む）
- 管理者の名前と合言葉を、環境変数 `KC_BOOTSTRAP_ADMIN_USERNAME`・`KC_BOOTSTRAP_ADMIN_PASSWORD` で `admin` / `admin` に
- ポートは、自分の PC だけから `8080` で入れるように（`db` と同じ `127.0.0.1:` の書き方）
- フォルダ `./keycloak` を、コンテナの `/opt/keycloak/data/import` に**読むだけ**（`:ro`）で渡す

**✍️ 自分で書く**（compose は Docker 教材で何度も書いたので、日本語だけで書く。止まったらヒントを開ける）

<details><summary>ヒント1: 形</summary>

`db:` と同じ深さ（スペース4つ）に `keycloak:` を書き、その下に `image:`・`command:`・`environment:`・`ports:`・`volumes:` を並べる。

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
             interval: 5s
             retries: 10
+
+    keycloak:
+        image: quay.io/keycloak/keycloak:26.4
+        command: start-dev --import-realm   # 開発用に起動し、data/import の設定を読み込む
+        environment:
+            KC_BOOTSTRAP_ADMIN_USERNAME: admin
+            KC_BOOTSTRAP_ADMIN_PASSWORD: admin
+        ports:
+            - "127.0.0.1:8080:8080"
+        volumes:
+            - ./keycloak:/opt/keycloak/data/import:ro

 volumes:
     db-data:
```

</details>

> 🔓 **教材用の簡略化**: 管理者の合言葉 `admin` を、compose にそのまま書いている。自分の PC の中（`127.0.0.1`）だけで使うので、失うものが無い。
> **本番では**: `db` と同じように `.env` から読み、`start-dev` ではなく `start`（HTTPS 必須）で動かす。

**▶️ 確かめる**: まだ起動しない（② の設定ファイルが無いため）。書き方だけ確かめる。

```bash
docker compose config --services
```

```
db
keycloak
```

✅ 検証済み: Docker 29.8.0 / Keycloak 26.4.7（このリポジトリの `compose.yaml` の写しに足して確かめた）

**🔬 1行ずつ分解**（新しく出た部品だけ）

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `quay.io/keycloak/keycloak:26.4` | Keycloak の公式イメージ | Docker Hub ではなく、quay.io という置き場にある | — |
| `start-dev` | 開発モード | HTTP のまま、すぐ使える形で起動する | 本番用の `start` は、HTTPS やホスト名の設定が要る（今回は使わない） |
| `--import-realm` | 設定の読み込み | `/opt/keycloak/data/import` の JSON を、起動のときに読む | 外すと、② の設定が入らない |
| `KC_BOOTSTRAP_ADMIN_*` | 最初の管理者 | 管理画面（`localhost:8080/admin`）に入る名前と合言葉 | — |

**📖 しくみ**
- **何をしているか**: ログイン専門の窓口を、Django とは**別のコンテナ**として足した
- **なぜ別にするか**: 合言葉を預かる場所を、アプリから切り離すため。アプリがいくつ増えても、合言葉を預かるのは Keycloak だけ
- **どういう原理で動くか**: `docker compose up -d` → Keycloak が起動 → `data/import` の JSON を読み、アプリと利用者を登録 → `8080` で待つ

> 📇 **Keycloak**（キークローク） — 正式名称: **Keycloak**（オープンソースの認可サーバー）
> かみくだくと: 「ログインだけ」をする窓口を、自分の PC で動かせる道具。GitHub や Google がやっている役を、手元で練習できる。
> 似た言葉との違い: Google・GitHub = 外のサービス（アカウントが要る）。Keycloak = 自分で動かす（だれのアカウントも要らない）。
> この教材では: `localhost:8080`。realm（区画）は `roadmap`

---

### チャンク②: アプリと利用者を登録する（`keycloak/realm.json`）

**🤔 先に考える**: Keycloak は「どのアプリに」許可を出してよいかを、先に知っておく必要がある。アプリの名前のほかに、もう1つ大事なのは何？
A: アプリの色　B: 許可を**どこへ届けるか**（届け先の住所）　（「分からない」でよい）

<details><summary>答え</summary>

**B**。Keycloak は、ログインが終わったら、ブラウザを**登録された住所にだけ**送り返します。これが**リダイレクト URI** です。
もし「どこへでも送る」だったら、悪いサイトの住所を書くだけで、許可を横取りできてしまいます（③ の 🔎 で確かめる）。

</details>

**🎯 書くもの**: 新しいフォルダ `keycloak/` に `realm.json` を作る。区画（realm）`roadmap` の中に、アプリ（client）`django-app` と、利用者（user）`kc-hanako` を1人ずつ。
空欄は4つ: アプリの名前・届け先の住所・利用者の名前・利用者の合言葉。

**✍️ 自分で書く**（新しいファイル。空欄の4か所だけ自分で書く）

`keycloak/realm.json`

```json
{
  "realm": "roadmap",
  "enabled": true,
  "clients": [
    {
      "clientId": "___",
      "secret": "django-secret",
      "publicClient": false,
      "standardFlowEnabled": true,
      "redirectUris": ["___"]
    }
  ],
  "users": [
    {
      "username": "___",
      "enabled": true,
      "email": "hanako@example.com",
      "emailVerified": true,
      "firstName": "Hanako",
      "lastName": "Keycloak",
      "credentials": [{ "type": "password", "value": "___", "temporary": false }]
    }
  ]
}
```

| 空欄 | 入れるもの |
| --- | --- |
| `clientId` | `django-app` |
| `redirectUris` | `http://localhost:8000/api/auth/oauth/callback`（oauth-2 で、Django に作る住所） |
| `username` | `kc-hanako` |
| `value` | `kcpass123` |

**▶️ 確かめる**: Keycloak を起動して、区画ができたかを見る。初回はイメージの取得に1〜2分かかる。

```bash
docker compose up -d keycloak
docker compose logs keycloak | grep -E "imported|started in"
curl -s localhost:8080/realms/roadmap -w ' %{http_code}\n' | cut -c1-60
```

```
... INFO  [org.keycloak.exportimport.util.ImportUtils] (main) Realm 'roadmap' imported
... INFO  [io.quarkus] (main) Keycloak 26.4.7 on JVM (powered by Quarkus 3.27.1) started in 7.440s. Listening on: http://0.0.0.0:8080
{"realm":"roadmap","public_key":"MIIBIjANBgkqhkiG9w0BAQEFAAOCA
```

✅ 検証済み（`grep` で何も出ないときは、まだ起動中。10秒ほど待ってもう一度）

`public_key` は、Keycloak が身分証に押す**はんこを確かめる鍵**です。oauth-4 で使います。

**🔎 答えの見つけ方**: 区画の名前をまちがえると `{"error":"Realm does not exist"} 404`。そのときは `docker compose logs keycloak` で、JSON の読み込みに失敗していないかを見る。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `"realm"` | 区画（realm） | 利用者とアプリをまとめる箱。1つの Keycloak に、いくつも作れる | — |
| `"clientId"` / `"secret"` | クライアント ID / クライアントシークレット | アプリの名前と、**アプリの**合言葉。身分証に引きかえるとき、Keycloak がアプリを確かめるのに使う | ちがうと 401（③ の 🔎） |
| `"publicClient": false` | 秘密を持てるアプリ | サーバーで動くので、`secret` を隠しておける | — |
| `"standardFlowEnabled": true` | 認可コードの流れ | ③ でたどる流れを使ってよい | `false` にすると、この流れは断られる |
| `"redirectUris"` | リダイレクト URI | ログインのあと、ブラウザを送り返してよい住所の一覧 | 一覧に無い住所は断られる |
| `"temporary": false` | 合言葉の仮かどうか | `true` だと、最初のログインで「合言葉を変えて」と言われる | — |

**📖 しくみ**
- **何をしているか**: Keycloak に「このアプリには許可を出してよい」「この人がいる」と教えた
- **なぜアプリにも合言葉（`secret`）があるか**: 引換券（`code`）を身分証に引きかえるのは、**登録したアプリだけ**にしたいから。引換券を拾った人が、勝手に引きかえられないようにする
- **どういう原理で動くか**: 起動のとき `--import-realm` → `data/import/realm.json` を読む → 区画・アプリ・利用者を作る → **もう区画があれば読まない**（下の 🩺）

> 🩺 **realm.json を直したのに、効かない**: Keycloak は、区画がもうあると読み込みを飛ばします（`Strategy: IGNORE_EXISTING`）。`docker compose restart` では作り直されません。直したら、コンテナを作り直す:
> ```bash
> docker compose up -d --force-recreate keycloak
> ```
> ✅ 検証済み（`redirectUris` を足して、`restart` では 400 のまま、`--force-recreate` で 200 になることを確かめた）

> 📇 **リダイレクト URI** — 正式名称: **Redirect URI**（`redirect_uri`）
> かみくだくと: ログインが終わったあと、Keycloak がブラウザを送り返す**届け先**。前もって登録した住所にしか送らない。
> 似た言葉との違い: リダイレクト（3xx）= 「別の住所へ行って」という返事。リダイレクト URI = その行き先として、**登録してある住所**。
> この教材では: `http://localhost:8000/api/auth/oauth/callback`

---

### チャンク③: 流れを手でたどる（コマンド ＋ ブラウザ）

**🤔 先に考える**: ブラウザで Keycloak にログインしたあと、ブラウザは `localhost:8000/api/auth/oauth/callback` に送り返される。でも、Django にはまだその住所が無い。何が起きる？ そして、**Django に届くもの**の中に、`kcpass123` は入っている？
（「分からない」でよい）

**🎯 書くもの**: (1) ブラウザで「許可をください」の住所を開き、Keycloak でログイン (2) 送り返された住所から `code` を写す (3) **1分以内に**、curl で `code` を身分証に引きかえる (4) 身分証の中身をのぞく

**🔬 1行ずつ分解**（初めて出る住所なので、打つ前に読む）

「許可をください」の住所（ブラウザで開く）:

```
http://localhost:8080/realms/roadmap/protocol/openid-connect/auth?client_id=django-app&response_type=code&redirect_uri=http://localhost:8000/api/auth/oauth/callback
```

| 部品 | 読み方（正式名称） | 意味 |
| --- | --- | --- |
| `.../openid-connect/auth` | 認可エンドポイント | 「許可をください」の窓口。ここでログインの画面が出る |
| `client_id=django-app` | クライアント ID | どのアプリが許可をほしがっているか |
| `response_type=code` | 認可コードの流れ | 「引換券（`code`）で返して」 |
| `redirect_uri=...` | リダイレクト URI | 許可をどこへ届けるか（② で登録した住所と同じでないと断られる） |

**✍️ 自分で書く**（1回目なので、見ながら手で打つ）

**(1) ブラウザで**、上の住所を開く。Keycloak の画面（`Sign in to roadmap`）が出たら、`kc-hanako` / `kcpass123` でログインする。

**(2)** ブラウザは Django の **404 のページ**（`Page not found at /api/auth/oauth/callback`）になる。

> ✅ **この 404 は、うまくいった印**です。`/api/auth/oauth/callback` の窓口は oauth-2 で作るので、今はまだ無い。見るのは画面ではなく、**アドレス欄**のほう。

アドレス欄は、こんな形になっている（下は**見本**。`<ここ>` の部分は、自分のブラウザで毎回ちがう）:

```
http://localhost:8000/api/auth/oauth/callback?session_state=<ここ>&iss=http%3A%2F%2Flocalhost%3A8080%2Frealms%2Froadmap&code=<ここが引換券>
```

`code=` の後ろ（最後まで）が**引換券**です。**自分のブラウザのアドレス欄から**写す。

**(3) 1分以内に**、ターミナルで引きかえる（`CODE='...'` の中に、写した引換券を貼る）。

> ⏱️ 引換券は**1分**で使えなくなる。先にターミナルで `K=`・`R=` を打ち、`CODE='` まで打っておいてから (1) をやると間に合う。間に合わなかったら (1) の住所をもう一度開く（Keycloak にログインしたままなら、入力なしで新しい引換券がもらえる）。

```bash
K=localhost:8080/realms/roadmap/protocol/openid-connect
R=http://localhost:8000/api/auth/oauth/callback
CODE='ここに貼る'
TOKEN=$(curl -s -X POST $K/token -d grant_type=authorization_code \
  -d client_id=django-app -d client_secret=django-secret -d "code=$CODE" -d redirect_uri=$R)
echo "$TOKEN" | cut -c1-60
echo "$TOKEN" | uv run python -c "import json, sys; d = json.load(sys.stdin); print(d['token_type'], d['expires_in'], d['scope'])"
```

**▶️ 確かめる**

```
{"access_token":"eyJhbGciOiJSUzI1NiIsInR5cCIgOiAiSldUIiwia2l
Bearer 300 email profile
```

✅ 検証済み（検証は Keycloak をポート 18080 で動かして行った。8080 でも同じ）

もらえたのは、**Bearer のアクセストークン**（期限 300 秒 = 5分）。2-6 の JWT と同じ形です。

**(4)** 身分証の真ん中（ペイロード）を、Base64 から戻してのぞく:

```bash
echo "$TOKEN" | uv run python -c "import base64, json, sys; t = json.load(sys.stdin)['access_token'].split('.')[1]; print(json.loads(base64.urlsafe_b64decode(t + '==')))"
```

```
{'exp': 1795908205, 'iat': 1795907905, ..., 'iss': 'http://localhost:8080/realms/roadmap', 'sub': '543ede73-782c-47b9-9516-6e2e32ac5c1d', 'typ': 'Bearer', 'azp': 'django-app', ..., 'scope': 'email profile', 'email_verified': True, 'name': 'Hanako Keycloak', 'preferred_username': 'kc-hanako', 'given_name': 'Hanako', 'family_name': 'Keycloak', 'email': 'hanako@example.com'}
```

✅ 検証済み（`sub` などの文字は、ちがってよい）

`preferred_username: 'kc-hanako'`。**Keycloak が「この身分証は kc-hanako のもの」とはんこを押してくれた**ということです。`azp: 'django-app'` は「django-app のために出した」という意味です。

**🔎 答えの見つけ方**: 失敗したときは、Keycloak の返事の `error` を読む。

| 返事 | 意味 |
| --- | --- |
| `{"error":"invalid_grant","error_description":"Code not valid"}` 400 | 引換券が古い（1分過ぎた）か、もう使った |
| `{"error":"unauthorized_client","error_description":"Invalid client or Invalid client credentials"}` 401 | `client_secret` がちがう |
| ブラウザに `We are sorry... Invalid parameter: redirect_uri` | 届け先の住所が、② で登録したものとちがう |

✅ 3つとも検証済み（届け先を `http://evil.example/cb` にすると、ログインの画面すら出ずに断られた）

**📖 しくみ**
- **何をしているか**: 合言葉を Keycloak にだけ見せて、アプリ（今は curl）は**引換券 → 身分証**と受け取った
- **なぜ2段階（引換券 → 身分証）か**: 引換券はブラウザのアドレス欄を通る（履歴などに残る）。だから、引換券は**1分だけ・1回だけ**使えて、引きかえるには**アプリの合言葉**（`client_secret`）も要るようにしてある。身分証そのものは、アプリが Keycloak と直接やり取りして受け取る
- **どういう原理で動くか**: ブラウザが認可エンドポイントへ → Keycloak がログインの画面 → 合言葉が合えば、引換券を付けて `redirect_uri` へ送り返す → アプリが引換券 ＋ `client_secret` をトークンエンドポイントへ → 身分証

```
ブラウザ ──(1) 許可をください──▶ Keycloak
ブラウザ ──(2) kc-hanako / kcpass123──▶ Keycloak        ← 合言葉は、ここだけ
ブラウザ ◀─(3) code を付けて、登録した住所へ送り返す── Keycloak
ブラウザ ──(4) GET /oauth/callback?code=...──▶ Django   ← Django に届くのは code だけ
curl（あとで Django） ──(5) code ＋ client_secret──▶ Keycloak
curl（あとで Django） ◀─(6) アクセストークン── Keycloak
```

> 📇 **認可コード** — 正式名称: **Authorization Code**（`code`）
> かみくだくと: 身分証と引きかえる**引換券**。1分だけ・1回だけ使える。引きかえるには、アプリの合言葉も要る。
> 似た言葉との違い: アクセストークン = 身分証そのもの（API を呼ぶときに見せる）。認可コード = 身分証をもらうための引換券（API には見せない）。
> この教材では: ブラウザのアドレス欄の `code=`

**🧪 壊してみる**: (3) の `TOKEN=$(...)` を、**同じ `CODE` のまま**もう一度打つ。次に、新しく引換券をもらい、**1分待ってから**引きかえる。どちらも予想してから打つ。

```bash
curl -s -X POST $K/token -d grant_type=authorization_code \
  -d client_id=django-app -d client_secret=django-secret -d "code=$CODE" -d redirect_uri=$R -w ' %{http_code}\n'
```

```
{"error":"invalid_grant","error_description":"Code not valid"} 400
```

✅ 検証済み（使い回し・65秒待ち、どちらも同じ返事）

**読み方**: 引換券は「1回だけ・1分だけ」。アドレス欄に残った引換券を、あとでだれかが見つけても、もう使えません。

---

### oauth-1-9. 終わり

**✏️ 自分で地図を描く**（箱の数だけ）

```
① ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
② ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
③ ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
```

<details><summary>答え合わせ</summary>

```
① Keycloak を足した     何を: compose に keycloak のコンテナ          なぜ: 合言葉を預かる場所を、アプリから切り離すため
② アプリと利用者を登録   何を: realm.json に django-app と kc-hanako   なぜ: 許可を出してよいアプリと、届け先を決めておくため
③ 流れを手でたどった     何を: ブラウザでログイン → code → 身分証       なぜ: 合言葉が Django に届かないことを確かめるため
```

</details>

**📝 ひとこと**: 「〜だと思っていたけど、実は〜」を1行。`docs/notes.md` に貯める。
（例: 「『GitHub でログイン』はアプリが代わりに合言葉を送ると思っていたけど、実はアプリには引換券しか届いていなかった」）

**✅ できるようになったこと**
- [ ] OAuth で、合言葉がどこまで行き、アプリに何が届くかを説明できる
- [ ] 引換券（`code`）と身分証（アクセストークン）のちがいを言える
- [ ] リダイレクト URI を登録しておく理由を言える

**⏭️ 次の問い**: 今日は、引換券を**自分で写して** curl で引きかえた。Django の `/oauth/callback` が引換券を受け取り、身分証に引きかえ、**そのまま Django にログイン**させるには？

---
🩺 詰まったら: Q1 動いてる？ / Q2 何て言ってる？ / Q3 呼んだら返事は来る？ のどれから聞く？
❓ 分からない言葉があれば `?: <言葉>` と送ってください。そこだけ説明して、`docs/_glossary.md` に追記します。
▶ **次**: `MX: oauth 2` — 受け取った許可で、Django にログインする
