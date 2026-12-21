# oauth 第2回（応用）: Keycloak から戻ると、「kc-hanako でログイン中」と出る

**重要度**: 🔴 毎日使う。「Google でログイン」を付けたアプリは、裏でかならずこの回の引き換え（code → 身分証。身分証の正式名称はアクセストークン）をしています。ここが分かると、ログインがうまくいかないときに「ブラウザ側か、サーバーどうしか」を切り分けられます。
**前提**:
- oauth 第1回: 「Keycloak でログイン」を押すと、引換券（認可コード。code）を持って戻ってくる
- MX session-auth: `auth.login(request, user)` でセッションの Cookie を出す
**この回で新しく学ぶこと**:
- **トークンリクエスト**: このアプリが、Keycloak に**直接**（ブラウザを通さずに）code を持って行き、身分証（アクセストークン）に引き換える
**書く量**: 3か所、合わせて12行ほど（`accounts/oauth.py` 5行と4行、`Login.tsx` 3行）。

この回は **応用の回**です（全7回の計画は [README.md](README.md)）。第1回の図の「(4) code を持って戻る」の先に、矢印を足します。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第1回で、ブラウザは `code=…` を持って `/api/auth/oauth/callback` に戻ってきました。この `code` は、**ブラウザのアドレス欄と履歴に残ります**。それでも困らないのは、なぜでしたか？（「分からない」でかまいません）

<details><summary>答え</summary>

`code` は、それだけでは何もできない**引換券（認可コード）**だからです。身分証（アクセストークン）とは違い、API も呼べません。しかも **1回だけ使えて、すぐ切れます**（Keycloak では60秒）。

今日は、その引換券を、このアプリが Keycloak に持って行きます。そのとき「引換券を拾っただけの人」が引き換えられないように、何を一緒に見せるのか。それが今日の中心です。

</details>

---

## ① 今日できるようになること

**ログインのページの「Keycloak でログイン」を押し、Keycloak で合言葉（パスワード）を打つと、ログインのページに戻ってきて「kc-hanako でログイン中（Keycloak）」と出ます。** 第1回の「引換券（認可コード）が届きました（まだログインはしていません）」が、**本当のログイン**に変わります。

```mermaid
flowchart LR
    A["第1回<br/>code を持って戻る<br/>「まだログインはしていません」"] -->|この回のあと| B["code を身分証に引き換え<br/>Django のセッションでログイン<br/>「kc-hanako でログイン中」"]
```

**今のままだと何が困るか**: 第1回の callback は、`code` を受け取って捨てているだけです。`code` を見ても「だれなのか」は書いてありません（ただの長い文字列です）。このアプリは、まだだれもログインさせられません。

**実務では、こんな場面で役立ちます。**

- 「Google でログイン」のあとに「ログインできない」と言われたとき、ブラウザ側（リダイレクト）で止まったのか、サーバーどうし（引き換え）で止まったのかを、今日見る2つの場所（Network タブと runserver の画面）で切り分ける
- 外のサービス（GitHub・Slack など）と連携するとき、管理画面で「Client ID」と「Client Secret」を発行して、サーバーの設定に入れる。今日、その2つが**どこで、何のために**使われるかが分かる

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。図の `(1)`〜`(9)` は、③ で見るやり取りの番号です。**太い線（(5)(6)）は、ブラウザを通りません。**

```mermaid
flowchart LR
    subgraph Browser["ブラウザ"]
        R["React（localhost:5173）<br/>Login.tsx<br/>✍️ 穴③: 「いまだれ？」"]
    end
    P["vite の proxy<br/>/api → 8000"]
    subgraph Django["Django（8000）"]
        C["/api/auth/oauth/callback<br/>accounts/oauth.py<br/>✍️ 穴①: 引き換えに渡す5つ<br/>✍️ 穴②: ログインさせる"]
        M["/api/auth/oauth/me<br/>（見本で用意）"]
    end
    subgraph KC["Keycloak（localhost:8080）"]
        T["/token<br/>引き換えの窓口"]
        I["/token/introspect<br/>身分証を調べる窓口"]
    end
    R -- "(4) code を持って戻る" --> P --> C
    C == "(5) code → 身分証" ==> T
    C == "(6) この身分証はだれの？" ==> I
    C -. "(7) Set-Cookie: sessionid" .-> R
    R -- "(9) Cookie を付けて「いまだれ？」" --> P --> M
```

---

## 🛠️ 先に自分で決める

`code` を Keycloak に持って行くと、身分証（**アクセストークン**）が返ってきます（このあと ③ で見ます）。でも、このアプリが知りたいのは「**この人はだれか**（kc-hanako か）」です。身分証から「だれか」を知るには、どうしますか？

- **A.** 身分証の中身を、このアプリが自分で読む（中身は JWT。本編 2-6 で中身を開いて見た、あの形）
- **B.** 身分証を Keycloak に見せて、「これはだれの身分証？ まだ有効？」と聞く
- **C.** 身分証を Keycloak の「利用者の情報」の窓口（エンドポイント。`/userinfo`）に見せて、プロフィールをもらう

どれにするか、理由を一言で決めてください。

<details><summary>この回で選んだもの（決めてから開く）</summary>

この回は **B** にします。

- **A** は、手元で読むだけなら一番速い方法です。でも、読む前に「本当に Keycloak が出したものか（署名）」「まだ切れていないか」を確かめなければ、にせものを信じてしまいます。その確かめ方は第6回で学びます。それに、OAuth の規格は「アクセストークンの中身はアプリが読むものではない」としています（中身の形は認可サーバーの自由）
- **C** を試すと、Keycloak は **403 `Missing openid scope`** と断ります。`/userinfo` は OpenID Connect の窓口で、第5回の `scope=openid` が要るからです
- **B** は、OAuth の規格（RFC 7662 **トークンイントロスペクション**）の方法です。発行した本人（Keycloak）に聞くので、にせものや切れた身分証なら `"active": false` と返ってきます

あなたが A を選んだなら、その考えは第5回・第6回でそのまま使います。

</details>

---

## ② 完成見本を触る

穴のある2つのファイルを、見本（タグ `oauth-02-sample`）の中身に一時的に入れ替えます。Keycloak も作り直して、ログインを覚えていない状態にします。

```sh
# リポジトリ直下で
git restore --source=oauth-02-sample -- accounts/oauth.py frontend/src/pages/Login.tsx
docker compose up -d --force-recreate keycloak
```

20秒ほど待ってから、画面で確かめます（準備は第1回と同じ。ターミナル1〜3。ブラウザは **localhost** で開きます）。

1. http://localhost:5173/login の「Keycloak でログイン」を押す
2. Keycloak の画面で `kc-hanako` / `kcpass123` → Sign In
3. アドレス欄が `localhost:5173/login?oauth=loggedin` に戻り、「**kc-hanako でログイン中（Keycloak）**」と出る

テストも動かします。

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py
```

→ **5 passed**。

> 💡 初めて Keycloak でログインすると、Django の DB に `kc-hanako` という User が1人できます（パスワードを持たない User です。穴②で見ます）。2回目からは、同じ User を使います。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。

---

## ③ 裏のやり取りを見る

**🤔 先に考える**: 第1回の Network タブ（Doc）には5行が並びました。今日は、code を身分証（アクセストークン）に引き換えるやり取りが増えます。Network タブの行は増えると思いますか？ **A. 増える（Keycloak の /token 行きの行が出る）** / **B. 増えない**

<details><summary>答え</summary>

**B** です。引き換えは、**Django が Keycloak に直接**送ります。ブラウザは通らないので、ブラウザの Network タブには出ません。代わりに、Django 側の記録（ターミナル2の runserver の画面）で見ます。下の手順で、2か所を見比べます。

</details>

### 見る手順

1. F12 → **Network** タブ → **Preserve log** に✓（第1回と同じ）
2. Keycloak を作り直す（`docker compose up -d --force-recreate keycloak`、20秒待つ）。ログインを覚えていると (2)(3) が飛ばされるため
3. ターミナル2（runserver）で Enter を何回か押して、空行を作っておく（ここから下が、今日のログインの記録）
4. 「Keycloak でログイン」を押し、kc-hanako で Sign In する
5. Network タブで **Doc** を押す → 次に **Fetch/XHR** を押す

**ブラウザから見えるもの**（Network タブ）:

| # | 絞り込み | Status | どこへ | 何が起きたか |
| --- | --- | --- | --- | --- |
| (1) | Doc | 302 | `localhost:5173/api/auth/oauth/login` | 第1回と同じ |
| (2) | Doc | 200 | `localhost:8080/…/auth?response_type=code&…` | 第1回と同じ |
| (3) | Doc | 302 | `localhost:8080/…/login-actions/authenticate?…` | 第1回と同じ |
| (4) | Doc | 302 | `localhost:5173/api/auth/oauth/callback?…&code=…` | **ここで (5)(6)(7) が起きる**。返事が出るまで、少し時間がかかる |
| (8) | Doc | 200 | `localhost:5173/login?oauth=loggedin` | ログインのページ |
| (9) | Fetch/XHR | 200 | `localhost:5173/api/auth/oauth/me` | 「いまだれ？」→ `{"username": "kc-hanako"}` |

それぞれ、次を見ます。

- **(4)** の Headers → Response Headers に、**`Set-Cookie: sessionid=…`** がある。これが (7) のログイン。第1回の (4) には無かった
- **(9)** の Headers → Request Headers に、**`Cookie: sessionid=…`** がある。(4) でもらった Cookie を、ブラウザが自分で付けて送っている。**Response** タブに `{"username": "kc-hanako"}`
- (4) の Request URL の `code=…` を、別のタブに**もう一度**貼って開いてみる → `?oauth=failed` に戻される（理由は 🧪 で見ます）

**ブラウザから見えないもの**（ターミナル2）: (4) の行の**少し上**に、次の4行が出ています（SQL の行が間に混ざります）。

```
→ Keycloak へ POST /token
← Keycloak から 200（access_token, expires_in, refresh_expires_in, refresh_token, token_type, not-before-policy, session_state, scope）
→ Keycloak へ POST /token/introspect
← Keycloak から 200（exp, iat, auth_time, jti, iss, sub, typ, azp, sid, acr, …, username, token_type, active）
"GET /api/auth/oauth/callback?session_state=…&code=… HTTP/1.1" 302 0
```

これが (5)(6) です。Django は、(4) の返事を返す**前に**、Keycloak と2往復しています。

> 💡 ログには、返ってきた項目の**名前だけ**を出しています（`post_form` の中の `logger.info`）。身分証（アクセストークン）の**中身**をログに出すと、ログを読める人がだれでもその身分証を使えてしまうからです。

### 見たものを図にすると

```mermaid
sequenceDiagram
    participant B as ブラウザ
    participant D as このアプリ（5173 → Django）
    participant K as Keycloak（8080）
    Note over B,K: (1)〜(3) は第1回と同じ（Keycloak で合言葉を打つ）
    B->>D: (4) GET /api/auth/oauth/callback?code=…
    rect rgb(255, 245, 220)
    Note over D,K: ブラウザを通らない（Network タブに出ない）
    D->>K: (5) POST /token（code・client_id・client_secret …）
    K-->>D: 200 access_token（身分証）
    D->>K: (6) POST /token/introspect（身分証・client_id・client_secret）
    K-->>D: 200 active: true, username: kc-hanako
    end
    Note over D: (7) auth.login → セッションを作る
    D-->>B: 302 Location: /login?oauth=loggedin ＋ Set-Cookie: sessionid
    B->>D: (8) GET /login?oauth=loggedin
    B->>D: (9) GET /api/auth/oauth/me（Cookie: sessionid）
    D-->>B: 200 {"username": "kc-hanako"}
```

> 📇 **アクセストークン** — 正式名称: **access token**（この教材では「身分証」と呼ぶ）
> かみくだくと: 「この人（kc-hanako）が、このアプリ（django-app）に許可を出した」ことを示す札です。期限は短く、Keycloak では5分です。
> 似たものとの違い: code（引換券。認可コード）は1回きり・60秒で、それだけでは何もできません。アクセストークンは、期限内なら何度でも見せられます。だから、ブラウザを通る道（アドレス欄）には載せず、サーバーどうしの道で受け取ります。本編 2-6 の JWT の access と同じ役割ですが、今日の身分証を出したのは Keycloak です。
> 根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-1.4

> 📇 **クライアントシークレット** — 正式名称: **client secret**（この教材では「アプリの合言葉」と呼ぶ）
> かみくだくと: Keycloak とこのアプリ（サーバー）だけが知っている、**アプリの**合言葉（パスワード）です。利用者の合言葉（kcpass123）とは別のものです。
> この教材では: `keycloak/realm.json` の `"secret": "django-secret"` と、`accounts/oauth.py` の `CLIENT_SECRET`。ブラウザには一度も渡りません（React のコードにも書きません。書くと、だれでも見られます）。
> 根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-2.3.1

> 📇 **トークンイントロスペクション** — 正式名称: **OAuth 2.0 Token Introspection（RFC 7662）**
> かみくだくと: 身分証を発行した窓口（認可サーバー。Keycloak）に見せて、「まだ有効？ だれのもの？」と聞くことです。窓口は、有効なら `"active": true` と持ち主の情報を、無効なら `"active": false` だけを返します。
> 根拠: https://datatracker.ietf.org/doc/html/rfc7662#section-2

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- accounts/oauth.py frontend/src/pages/Login.tsx
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。まず、穴の状態でテストを動かしてみます。

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py
```

```
E       AssertionError: assert {} == {'grant_type'...ngo-app', ...}
E           accounts.models.User.DoesNotExist: User matching query does not exist.
E       AssertionError: assert '/login?oauth=loggedin' == '/login?oauth=failed'
3 failed, 2 passed
```

> 💡 テストは、本物の Keycloak を呼びません。`post_form`（Keycloak に POST する関数）を、決まった返事をする**にせもの**に差し替えています（`tests/test_oauth.py` の `fake_keycloak`）。Keycloak が止まっていてもテストは動きます。

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① accounts/oauth.py<br/>(5) 引き換えの窓口に渡す5つ"] --> B["穴② accounts/oauth.py<br/>(7) 有効なら、その人でログイン"] --> C["穴③ Login.tsx<br/>(9) 「いまだれ？」と聞いて出す"]
```

---

### チャンク①: 穴① — 引き換えの窓口に渡す5つ（`accounts/oauth.py`）

穴の状態の `oauth_callback` の始めは、こうなっています。`post_form`（見本で用意）は、Keycloak の窓口（エンドポイント）に**直接** POST して、返ってきた JSON を辞書にする関数です。

```python
    try:
        # (5) 引換券（code）を、身分証（アクセストークン）に引き換える
        token = post_form(
            f"{KEYCLOAK_URL}/token",
            {
                # ✍️ oauth 第2回 穴①: ここを書く（5行。引き換えの窓口に渡す5つ）
            },
        )
```

**🤔 先に考える**: 引き換えの窓口に `code` だけを持って行ったとします。もし `code` が途中で盗まれていたら、盗んだ人も同じように窓口へ持って行けてしまいます。窓口が「**持ってきたのは、本当にこのアプリか**」を確かめるには、`code` のほかに何を見せればいいでしょう？ **A. 利用者の合言葉（パスワード。kcpass123）** / **B. アプリの名前と、アプリの合言葉（クライアントシークレット）**

<details><summary>答え</summary>

**B** です。アプリの名前（`client_id`）と、アプリの合言葉（`client_secret`）を見せます。`client_secret` は Keycloak とこのアプリのサーバーだけが知っているので、`code` を拾っただけの人には引き換えられません。

利用者の合言葉（A）は、このアプリは知りません。第1回で確かめたとおり、利用者の合言葉は Keycloak にだけ打たれます。

</details>

引き換えの窓口に渡すものは、第1回の穴①（認可リクエストの3つ）と**同じ形の辞書**です。2回目なので、**穴うめ**で書きます。

**🎯 書くもの**: `# ✍️ oauth 第2回 穴①` のコメント行の代わりに、次の5行。`___` を埋めます。

```python
                "grant_type": "___",  # 「引換券（認可コード）を持ってきました」
                "code": ___,  # その引換券
                "redirect_uri": ___,  # 引換券をもらったときと同じ戻り先
                "client_id": ___,  # 引き換えに来たのは、どのアプリか
                "client_secret": ___,  # 本当にそのアプリか（アプリの合言葉）
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `"grant_type": "___"` | 「何を持ってきたか」の種類の名前。引換券（認可コード）を英語で、`_` でつなぐ |
| `"code": ___` | 関数の引数。`def oauth_callback(request, code: str)` |
| `"redirect_uri": ___` | 第1回の穴①で使った定数 |
| `"client_id": ___` / `"client_secret": ___` | ファイルの上の方の定数 |

<details><summary>ヒント1: grant_type</summary>

`authorization_code`（オーソリゼーション・コード）。OAuth の規格の「4.1.3. Access Token Request」に、この名前で書いてあります。

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
             f"{KEYCLOAK_URL}/token",
             {
-                # ✍️ oauth 第2回 穴①: ここを書く（5行。引き換えの窓口に渡す5つ）
+                "grant_type": "authorization_code",  # 「引換券（認可コード）を持ってきました」
+                "code": code,  # その引換券
+                "redirect_uri": REDIRECT_URI,  # 引換券をもらったときと同じ戻り先
+                "client_id": CLIENT_ID,  # 引き換えに来たのは、どのアプリか
+                "client_secret": CLIENT_SECRET,  # 本当にそのアプリか（アプリの合言葉）
             },
         )
```

</details>

**▶️ 確かめる**: `uv run pytest tests/test_oauth.py` → `test_callback_exchanges_code_for_token` が通り、**2 failed, 3 passed** になります。残りの2つは穴②です。

画面でも試せます。「Keycloak でログイン」→ Sign In すると、`?oauth=loggedin` に戻りますが、**名前は出ません**。ターミナル2には `← Keycloak から 200（access_token, …）` まで出ています。引き換えはできたけれど、まだだれもログインさせていない状態です。

**🔎 答えの見つけ方**: 窓口に渡すものの一覧は、OAuth の規格（RFC 6749）の「4.1.3. Access Token Request」にあります。窓口の住所（URL）は、http://localhost:8080/realms/roadmap/.well-known/openid-configuration の `token_endpoint` に書いてあります。根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-4.1.3

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる（Keycloak の返事） |
| --- | --- | --- | --- |
| `"grant_type": "authorization_code"` | グラントタイプ | 「認可コードを持ってきたので、身分証（アクセストークン）をください」 | 400 `Missing form parameter: grant_type` |
| `"code": code` | 認可コード | 第1回で (4) に付いてきた引換券 | 使用済み・60秒より古いと 400 `Code not valid` |
| `"redirect_uri": REDIRECT_URI` | リダイレクト URI | 認可リクエスト（第1回の穴①）と**同じ**戻り先（リダイレクト URI） | 無い・違うと 400 `Incorrect redirect_uri` |
| `"client_id": CLIENT_ID` | クライアント ID | このアプリの名前 | 401 `Invalid client or Invalid client credentials` |
| `"client_secret": CLIENT_SECRET` | クライアントシークレット | このアプリの合言葉 | 無い・違うと 401 `Invalid client or Invalid client credentials` |
| `post_form(…)`（見本で用意） | ― | `urllib`（Python に最初から入っている道具）で、フォームの形（`a=1&b=2`）にして POST し、返事の JSON を辞書にする | Keycloak が 400・401 を返すと `HTTPError` を投げる → `except` で `?oauth=failed` へ |

なぜ `redirect_uri` をもう一度送るのでしょう？ 引換券をもらったときの戻り先と、引き換えに来たときの戻り先が同じかを Keycloak が比べることで、「別の戻り先で受け取った引換券を、こちらに持ち込む」ことを防ぐためです（RFC 6749 4.1.3）。

**📖 しくみ**

- **何をしているか**: callback に届いた `code` を、このアプリの名前と合言葉と一緒に、Keycloak の `/token` に POST しています。返事の `access_token` が身分証です。
- **なぜ必要か**: `code` には「だれか」が書いてなく、ブラウザを通ってきたので盗まれているかもしれません。アプリの合言葉を見せられる本物のアプリだけが、`code` を身分証に変えられるようにしています。
- **どういう原理で動くか**: Keycloak は、`client_id` と `client_secret` が登録（realm.json）と合うか、`code` がこのアプリに出したもので、未使用で、60秒以内か、`redirect_uri` が出したときと同じかを確かめます。全部合えば、`code` を「使用済み」にして身分証を返します。この POST は Django（Python）から送るので、ブラウザの Network タブには出ません。

---

### チャンク②: 穴② — 有効なら、その人でログインさせる（`accounts/oauth.py`）

穴の状態の `oauth_callback` の終わりは、こうなっています。

```python
    # (7) 有効な身分証なら、その人として、Django のセッションでログインする
    # ✍️ oauth 第2回 穴②: ここを書く（4行。身分証が有効なら、その人で Django にログインさせる）
    # 次の1行は仮の行。穴②を書いたら消す（書く前に「info と auth を使っていない」と怒られないため）
    _ = (info, auth.login)
    return HttpResponseRedirect("/login?oauth=loggedin")
```

`info` には、(6) で Keycloak に聞いた返事（辞書）が入っています。③ のターミナル2で見た項目のうち、今日使うのは2つです。

```python
{"active": True, "username": "kc-hanako", ...}   # 有効な身分証のとき
{"active": False}                                # 切れた・にせもの・取り消された身分証のとき
```

**🤔 先に考える**: (6) で Keycloak が `"active": False` と返したら、どうしますか？ **A. それでも username があればログインさせる** / **B. ログインさせずに `?oauth=failed` へ戻す**

<details><summary>答え</summary>

**B** です。`active` が `False` の返事には、そもそも `username` がありません。そして「Keycloak が有効と言わなかった身分証（アクセストークン）」で人をログインさせると、切れた身分証や取り消された身分証でも入れてしまいます。

</details>

`auth.login(request, user)` は、MX session-auth の `session_login` で1度書きました。3回目以降の段階として、**日本語の説明（🎯）とヒントだけ**を見て書きます。

**🎯 書くもの**: 仮の行（`_ = (info, auth.login)`）を消して、次の順に4行で書く。

1. `info` の `"active"` が本当（True）でなければ、`/login?oauth=failed` へリダイレクトして終わる（2行）
2. `info` の `"username"` から、Django の User を取り出す。見本で用意した `user_from_keycloak(…)` を使う（1行）
3. その User で、Django のセッションでログインさせる（1行）

<details><summary>ヒント1: 1 の形</summary>

`except` の中の `return HttpResponseRedirect("/login?oauth=failed")` と同じ返し方です。「本当でなければ」は `if not …:`。

</details>

<details><summary>ヒント2: 3 の形</summary>

`accounts/api.py` の `session_login` の中に、同じ1行があります（ファイルの頭で `from django.contrib import auth` しているので、`auth.` から始まります）。

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     # (7) 有効な身分証なら、その人として、Django のセッションでログインする
-    # ✍️ oauth 第2回 穴②: ここを書く（4行。身分証が有効なら、その人で Django にログインさせる）
-    # 次の1行は仮の行。穴②を書いたら消す（書く前に「info と auth を使っていない」と怒られないため）
-    _ = (info, auth.login)
+    if not info["active"]:
+        return HttpResponseRedirect("/login?oauth=failed")
+    user = user_from_keycloak(info["username"])
+    auth.login(request, user)
     return HttpResponseRedirect("/login?oauth=loggedin")
```

</details>

**▶️ 確かめる**: `uv run pytest tests/test_oauth.py` → **5 passed**。

画面では、まだ名前は出ません（穴③）。でも、Network タブの (4) の Response Headers に `Set-Cookie: sessionid=…` が出ていれば、ログインはできています。http://localhost:5173/api/auth/oauth/me を別のタブで開くと、`{"username": "kc-hanako"}` が見えます。

**🔎 答えの見つけ方**: ログインできたか分からないときは、(a) Network タブの (4) に `Set-Cookie` があるか、(b) `/api/auth/oauth/me` を開いて 401 か 200 か、の順に見ます。401 なら、(7) まで届いていません。ターミナル2に `Keycloak に断られた: …` があれば (5)(6) で止まっています。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `if not info["active"]:` | ― | Keycloak が「有効」と言わなければ止める | 無いと、`"active": False` のとき `info["username"]` で `KeyError` → 500 |
| `user_from_keycloak(…)`（見本で用意） | ― | 同じ名前の User を探し、いなければ作る（`get_or_create`）。作るときは**合言葉（パスワード）を使えなくして**（`set_unusable_password`）、空のプロフィールも作る | ― |
| `auth.login(request, user)` | ― | セッションを作り、返事に `Set-Cookie: sessionid=…` を付ける（session-auth と同じ） | 無いと、引き換えまでできても、Cookie が出ず、だれもログインしない |

**📖 しくみ**

- **何をしているか**: Keycloak が有効と言った身分証の持ち主（`username`）に当たる Django の User を用意し、その人として Django のセッションでログインさせています。
- **なぜ必要か**: このアプリの API（`django_auth` を付けた `/me` など）は、Keycloak の身分証ではなく、**Django のセッションの Cookie** を見ます。Keycloak で確かめた人を、このアプリの中の「ログイン中の人」につなぎ直す必要があります。身分証そのものはブラウザに渡さないので、画面のコード（JavaScript）から盗まれることもありません。
- **どういう原理で動くか**: `auth.login` は、DB のセッションの表に「このセッション番号 = User kc-hanako」と書き、その番号を `Set-Cookie` で返します。ブラウザは、以後 `localhost:5173` へのリクエストに、その Cookie を自動で付けます。Django は Cookie の番号から User を引きます（session-auth で見たとおり）。

> ⚠️ **まだ残っている危ないところ**（この回では、わざと残しています）
> - **`username` で User を結びつけている**: Keycloak 側で、だれかが名前を `admin` に変えられたら、Django の `admin` としてログインできてしまいます。名前は変わりうるので、実務では変わらない番号（`sub`）で結びつけます → **第6回**
> - **行きと帰りが同じ人か確かめていない**（`state` が無い）: 悪い人が、**自分の** code が付いた callback の住所（URL）をあなたに開かせると、あなたのブラウザが**悪い人として**ログインします → **第3回**
> - **code を盗まれたときの守りが client_secret だけ** → **第4回**（PKCE）

---

### チャンク③: 穴③ — 「いまだれ？」と聞いて出す（`frontend/src/pages/Login.tsx`）

穴の状態の `Login.tsx` の上の方は、こうなっています。

```tsx
    const [oauthUser, setOauthUser] = useState(""); // Keycloak でログインした人の名前

    // Keycloak から戻ってログインできたら（?oauth=loggedin）、いまだれでログイン中かを Django に聞く
    useEffect(() => {
        if (searchParams.get("oauth") !== "loggedin") return;
        // ✍️ oauth 第2回 穴③: ここに、Django に「いまだれ？」と聞いて、名前を setOauthUser に入れる処理を書く（3行）
        void setOauthUser; // 仮の行。穴③を書いたら消す（書く前に「使っていない」と怒られないため）
    }, [searchParams]);
```

画面の下の方には、`{oauthUser && <p>{oauthUser} でログイン中（Keycloak）</p>}` が用意してあります。`oauthUser` に名前が入れば、画面に出ます。

**🤔 先に考える**: 「いまだれ？」を聞く先は、どちらにしますか？ **A. `${API_URL}/auth/oauth/me`（`http://127.0.0.1:8000/api/…`。今までの API の呼び方）** / **B. `/api/auth/oauth/me`（画面と同じ住所（URL）、localhost:5173 の中）**

<details><summary>答え</summary>

**B** です。(4) の `Set-Cookie` は、`localhost:5173` から届いた返事に付いていました。ブラウザは Cookie を「**localhost** の Cookie」としてしまい、`localhost` へのリクエストにだけ付けます。`127.0.0.1` は、同じパソコンでも**別の名前の住所**なので、Cookie は付きません。A だと、Django は「ログインしていない人」と見て 401 を返します。

第1回で vite の proxy を用意したのは、このためです。

</details>

`fetch(…).then(…).then(…)` は、第4部で何度も書きました。今日は、住所の選び方が新しいので、**穴うめ**で書きます。

**🎯 書くもの**: 仮の行（`void setOauthUser; …`）を消して、`// ✍️ oauth 第2回 穴③` の行の代わりに、次の3行。`___` を埋めます。

```tsx
        fetch("___")
            .then((res) => res.___())
            .then((me: { username: string }) => ___(me.username));
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `fetch("___")` | 上の 🤔 の答え。`accounts/oauth.py` の `@router.get("/me")` と、`/api/auth/oauth` をつなげる |
| `res.___()` | 返事の本文を JSON として読む（`src/api/client.ts` の `getJson` の中にもある） |
| `___(me.username)` | 名前を入れる箱を書き換える関数（すぐ上の `useState` の2つ目） |

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
         if (searchParams.get("oauth") !== "loggedin") return;
-        // ✍️ oauth 第2回 穴③: ここに、Django に「いまだれ？」と聞いて、名前を setOauthUser に入れる処理を書く（3行）
-        void setOauthUser; // 仮の行。穴③を書いたら消す（書く前に「使っていない」と怒られないため）
+        // API_URL（127.0.0.1:8000）ではなく、同じ住所（/api）に聞く。ログインの Cookie は、この住所にだけ付く
+        fetch("/api/auth/oauth/me")
+            .then((res) => res.json())
+            .then((me: { username: string }) => setOauthUser(me.username));
     }, [searchParams]);
```

</details>

**▶️ 確かめる**: 「Keycloak でログイン」→ Sign In → 「**kc-hanako でログイン中（Keycloak）**」と出れば完成です（Keycloak がログインを覚えていれば、パスワードの画面は出ずに戻ってきます）。

**🔎 答えの見つけ方**: 名前が出ないときは、Network タブの **Fetch/XHR** で `me` の行を見ます。Status が 401 なら、Request Headers に `Cookie: sessionid=…` があるか（無ければ、住所が `127.0.0.1` になっていないか）。行そのものが無ければ、アドレス欄が `?oauth=loggedin` になっているか。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `fetch("/api/auth/oauth/me")` | ― | 画面と同じ住所（localhost:5173）の `/api/…` に聞く。vite の proxy が Django へ取り次ぐ | `http://127.0.0.1:8000/api/…` にすると Cookie が付かず 401 |
| `/me` の `auth=django_auth`（見本で用意） | ― | セッションの Cookie で「いまだれか」を決める（session-auth の `/me-session` と同じ） | ― |
| `setOauthUser(me.username)` | ― | 名前を箱に入れる → React が画面を描き直す | ― |

**📖 しくみ**

- **何をしているか**: `?oauth=loggedin` で戻ってきたら、Django の `/api/auth/oauth/me` に「いまだれ？」と聞き、返ってきた名前を画面に出しています。
- **なぜ必要か**: callback（(4)）は、ブラウザをリダイレクトするだけの返事なので、画面に名前を渡せません。画面は、ログインの結果（Cookie）を使って、あらためて Django に聞く必要があります。
- **どういう原理で動くか**: ブラウザは、住所の名前（`localhost`）ごとに Cookie をしまい、同じ名前の住所へのリクエストに自動で付けます。画面と API を同じ住所にしておけば、`fetch` に何も足さなくても Cookie が届きます。

---

### 🧪 壊してみる（同じ引換券をもう一度使う）

③ の最後で、(4) の住所（URL。`…/callback?…&code=…`）をもう一度開くと `?oauth=failed` になりました。なぜでしょう？

**予想**: 次のどれだと思いますか？ **A. 60秒たって、引換券（認可コード）が切れた** / **B. 引換券は1回しか使えない** / **C. Cookie が無い**

<details><summary>結果</summary>

ターミナル2に、こう出ています。

```
→ Keycloak へ POST /token
Keycloak に断られた: 400 {"error":"invalid_grant","error_description":"Code not valid"}
```

答えは **B**（60秒以内に開き直しても同じです）。引換券は、1回引き換えたら使えません。

もう1つ、規格に書いてある大事な動きがあります。**使用済みの引換券がもう一度持ち込まれたら、その引換券で出した身分証（アクセストークン）も取り消してよい**（RFC 6749 4.1.2）。Keycloak はそうします。curl で確かめた結果です（手順は省略）。

```
1回目の引き換え      → access_token をもらう
その身分証を調べる   → {"active": true, "username": "kc-hanako", …}
同じ code でもう一度 → {"error":"invalid_grant","error_description":"Code not valid"}
さっきの身分証を調べる → {"active": false}
```

「同じ引換券が2回来た」＝「だれかが盗んで使ったかもしれない」ので、Keycloak は念のため、出した身分証まで無効にします。今日、callback のあとに `/token/introspect` で「まだ有効？」を聞いているのは、こういう取り消しにも気づけるようにするためです。

</details>

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、自分で書いたもので、② と同じ動きになることを確かめます。

1. Keycloak を作り直す（`docker compose up -d --force-recreate keycloak`）→ 「Keycloak でログイン」→ kc-hanako で Sign In → 「**kc-hanako でログイン中（Keycloak）**」
2. ③ と同じく、Network タブで (4) の `Set-Cookie`、(9) の `Cookie` を確かめ、ターミナル2で (5)(6) の4行を確かめる
3. テストと型チェック

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py     # → 5 passed
uv run ruff check . && uv run mypy .
cd frontend && npx tsc -b && npm run lint
```

4. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff oauth-02-sample -- accounts/oauth.py frontend/src/pages/Login.tsx
```

---

## 🔍 第1回の図のどこを、どの行が担当しているか

| 第1回の図の矢印 | 担当している行 |
| --- | --- |
| ② 「この人を確かめて」とブラウザを送る | `oauth_login`（第1回の穴①） |
| ④ 引換券（認可コード。code）を持たせて、ブラウザを戻す | `oauth_callback(request, code)` の引数 `code` |
| **（今日足した）** 引換券を身分証（アクセストークン）に引き換える | 穴①（`/token` に5つ） |
| **（今日足した）** 身分証を調べて、ログインさせる | `/token/introspect` と穴② |

| 観点 | session-auth（本編のセッション） | **今日（Keycloak → セッション）** |
| --- | --- | --- |
| 合言葉（パスワード）を確かめるのは | このアプリ（`authenticate`） | **Keycloak** |
| ログインのあと、ブラウザが持つもの | `sessionid` の Cookie | **同じ**（`sessionid` の Cookie） |
| Django の DB の User | 合言葉つき | **合言葉なし**（`set_unusable_password`） |
| ログインまでの往復 | 1回（POST） | ブラウザ4回 ＋ サーバーどうし2回 |

ログインが済んだあとは、どちらも**同じセッションの Cookie** です。違うのは「だれが合言葉を確かめたか」だけです。

---

## ✏️ 自分で地図を描く

一部を `＿＿＿` にした地図です。各 `＿＿＿` に一言ずつ書き込みます。

```
ブラウザ ──(4) code を持って戻る──▶ Django /oauth/callback
   Django ──(5) code・client_id・＿＿＿ ──▶ Keycloak /token（ブラウザは ＿＿＿）
   Django ◀── 200 ＿＿＿（身分証）
   Django ──(6) 身分証 ──▶ Keycloak /token/introspect
   Django ◀── 200 ＿＿＿: true, username: kc-hanako
   Django: (7) ＿＿＿(request, user) → セッションを作る
ブラウザ ◀── 302 /login?oauth=loggedin ＋ ＿＿＿: sessionid
ブラウザ ──(9) Cookie を付けて /api/auth/oauth/me（住所は ＿＿＿。127.0.0.1 だと Cookie が付かない）
```

<details><summary>答え合わせ</summary>

1. `client_secret`（アプリの合言葉）/ 通らない（Network タブに出ない）
2. `access_token`
3. `active`
4. `auth.login`
5. `Set-Cookie`
6. `localhost:5173`（`/api/…`。vite の proxy が Django へ取り次ぐ）

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: Keycloak でログインしたら、ブラウザが身分証（アクセストークン）を持つのだと思っていたけど、実は、身分証はサーバーだけが持っていて、ブラウザはいつものセッションの Cookie を持っているだけだった。

## ✅ できるようになったこと

- [ ] code を身分証（アクセストークン）に引き換えるとき、`client_secret` を一緒に見せる理由を、「code を拾った人」の場面で説明できる
- [ ] ログインのやり取りのうち、Network タブに出るものと出ないもの（ターミナル2で見るもの）を分けて言える
- [ ] 同じ code をもう一度使うと何が起きるか（`Code not valid`、出した身分証も無効）を予想できる

## ⏭️ 次の問い（第3回）

今日のログインは、Keycloak から戻ってきた `code` を、**だれが持ってきたかを気にせずに**引き換えています。

悪い人が、Keycloak に**自分（悪い人）**としてログインし、戻り先の住所（リダイレクト URI。`…/callback?code=悪い人の code`）を手に入れて、それをあなたに開かせたらどうなるでしょう？ あなたのブラウザは、だれとしてログインするでしょう？ そして、それを防ぐには、**行き（/login）と帰り（/callback）が同じブラウザか**を、どうやって確かめればいいでしょう？ 第3回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | `docker compose ps` で `db` と `keycloak` が `running` か。ターミナル2に `Starting development server at http://127.0.0.1:8000/` が出ているか（出ていなければ Ctrl+C で止めて起動し直す） |
| **Q2. 何て言ってる？** | `?oauth=failed` になったら、ターミナル2の `Keycloak に断られた: …` の行。`Missing form parameter: grant_type`・`Invalid client credentials`・`Incorrect redirect_uri` なら穴①（🔬 の表で探す）。`Code not valid` なら、使用済みか60秒より古い code（もう一度「Keycloak でログイン」から）。500 なら、ターミナル2の最後の `Error` の行（`KeyError: 'username'` なら穴②の `active` の確かめ忘れ）。テストなら `uv run pytest tests/test_oauth.py` の `E` の行 |
| **Q3. 呼んだら返事は来る？** | Network タブの (4) に `Set-Cookie: sessionid` があるか（無ければ穴②）。Fetch/XHR の `me` が 401 なら、Request Headers に `Cookie` があるか（無ければ、穴③の住所（URL））。ターミナル2に `→ Keycloak へ POST /token` が無ければ、callback まで届いていない（第1回の 🩺） |
