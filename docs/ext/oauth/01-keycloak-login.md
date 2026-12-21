# oauth 第1回（基礎）: 「Keycloak でログイン」を押すと、引換券（code）を持って戻ってくる

**重要度**: 🔴 毎日使う。「Google でログイン」「GitHub でログイン」「会社のアカウントでログイン」は、ぜんぶこの回の流れの上にあります。会社のシステムでも、ログイン専門のサーバーを1つ置き、ほかのアプリはそこに任せる形がふつうです。
**前提**:
- 本編 2-6: JWT のログイン（`/api/auth/login` に名前と合言葉（パスワード）を送り、身分証（アクセストークン）をもらう）
- MX basic-auth・session-auth: 合言葉を毎回送る / Cookie で入場券を持たせる
- 第4部: React の画面（`frontend/`）
**この回で新しく学ぶこと**:
- **OAuth の3人の登場人物**: 利用者・このアプリ・ログイン専門の窓口（認可サーバー。Keycloak）
- **リダイレクト**で、ブラウザを窓口（認可サーバー）へ送り、窓口から戻してもらう
- **redirect_uri の登録**: 窓口は、登録された戻り先（リダイレクト URI）にしかブラウザを戻さない
**書く量**: 3か所、合わせて7行ほど（`accounts/oauth.py` 3行、`Login.tsx` 3行、`keycloak/realm.json` 1行）。

この回は **基礎の回**です（全7回の計画は [README.md](README.md)）。アプリにはまだ「ログイン」までは組み込まず、**行って、合言葉を打って、引換券（認可コード）を持って戻ってくる**ところまでを、画面と開発者ツールで見ます。次の第2回（応用）で、その引換券を使って本当にログインします。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

本編 2-6 の JWT のログインでは、ブラウザはどこに、何を送りましたか？ そして、合言葉（パスワード）を受け取ったのはだれでしたか？（「分からない」でかまいません）

<details><summary>答え</summary>

ブラウザ（React）は、`/api/auth/login` に `{"username": …, "password": …}` を送りました。合言葉を受け取って確かめたのは、**このアプリ（Django）自身**です。Basic 認証も、セッション認証も同じでした。

今日のログインでは、**このアプリは合言葉を一度も受け取りません**。それを、③ で自分の目で確かめます。

</details>

---

## 🎯 このあと作るもの（全7回のゴール）

全7回が終わると、ログインのページの「Keycloak でログイン」を押すだけで、次のようになります。

```mermaid
flowchart LR
    A["ログインのページ<br/>「Keycloak でログイン」を押す"] --> B["Keycloak の画面<br/>kc-hanako / 合言葉"] --> C["アプリに戻る<br/>「kc-hanako でログイン中」"]
    C --> D["ログアウトすると<br/>Keycloak からも出る"]
```

今日（第1回）は、この **A → B → C の矢印**を作ります。ただし、C ではまだログインせず、「引換券（認可コード）が届きました」と出すだけです。

---

## ❓ 先に5つの問いに答える（当てずっぽうで）

OAuth（オーオース）は、この回で初めて出る「仕組みごと新しい技術」です。始める前に、次の5つに**当てずっぽうで**一言ずつ答えて、メモしておいてください。回の終わりに、同じ5つにもう一度答えて比べます。

1. **とは何か**: OAuth を一言で言うと？（A. 合言葉（パスワード）を暗号にする方法 / B. 合言葉をアプリに渡さずに、許可だけを渡す方法）
2. **なぜ必要か**: 「GitHub でログイン」を押したアプリに、GitHub の合言葉を直接打ったら、何が困る？
3. **どんな仕組みか**: ブラウザは、何回くらい行ったり来たりすると思う？（1回 / 2〜3回 / 5回くらい）
4. **何が良いか**: このアプリにとって、楽になることは？
5. **何が悪いか**: 困ることは何かありそう？

---

## ① 今日できるようになること

**ログインのページの「Keycloak でログイン」を押すと、Keycloak の画面に移り、そこで合言葉（パスワード）を打つと、アプリのログインのページに戻ってきて「引換券（認可コード。code）が届きました」と出ます。**

```mermaid
flowchart LR
    A["今<br/>ログインは<br/>名前と合言葉を<br/>このアプリに打つだけ"] -->|この回のあと| B["「Keycloak でログイン」<br/>→ Keycloak で合言葉<br/>→ 引換券を持って戻る"]
```

**OAuth とは**（一言で）: **OAuth 2.0**（オーオース）— 合言葉は**ログイン専門の窓口（認可サーバー）**にだけ見せて、アプリには「この人は確かめた」という**引換券**だけを渡す、という約束ごと（標準の規格）です。

```mermaid
flowchart LR
    U["利用者（kc-hanako）<br/>リソースオーナー"]
    A["このアプリ（Django）<br/>クライアント"]
    K["Keycloak<br/>認可サーバー"]
    U -- "① 「Keycloak でログイン」を押す" --> A
    A -- "② 「この人を確かめて」とブラウザを送る" --> K
    U -- "③ 合言葉は、ここにだけ打つ" --> K
    K -- "④ 引換券（code）を持たせて、ブラウザを戻す" --> A
```

| OAuth の言葉 | 今日の中で、だれのこと | かみくだくと |
| --- | --- | --- |
| **リソースオーナー**（resource owner） | kc-hanako（ブラウザの前の人） | 許可を出す本人 |
| **クライアント**（client） | このアプリ（Django。Keycloak での名前は `django-app`） | 許可をもらって使うアプリ |
| **認可サーバー**（authorization server） | Keycloak | 合言葉を確かめて、許可を出す窓口 |

**今のままだと何が困るか**:

- 今のログインは、どれも**このアプリが合言葉を受け取ります**。アプリが増えるたびに、利用者は合言葉をアプリの数だけ作り、アプリは合言葉を安全にしまう責任を負います。
- 会社に10個のシステムがあれば、10個の合言葉と、10個のログインの画面と、10個の「合言葉を忘れた」があります。辞めた人を止めるときも、10か所で止めなければなりません。

**実務では、こんな場面で役立ちます。**

- 「Google でログイン」「GitHub でログイン」を付ける（利用者は新しい合言葉を作らずに済む）
- 会社のシステムを、ログイン専門のサーバー（Keycloak・Okta・Entra ID など）にまとめる。辞めた人は1か所で止められる
- 自分のアプリが、利用者の代わりに、ほかのサービス（Google カレンダーなど）を使う許可をもらう

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。図の `(1)`〜`(5)` は、③ で Network タブに出る行の番号です。

```mermaid
flowchart LR
    subgraph Browser["ブラウザ"]
        R["React（localhost:5173）<br/>Login.tsx<br/>✍️ 穴②: リンク"]
    end
    P["vite の proxy<br/>/api → 8000<br/>（見本で用意）"]
    subgraph Django["Django（8000）"]
        L["/api/auth/oauth/login<br/>accounts/oauth.py<br/>✍️ 穴①: 渡す3つ"]
        C["/api/auth/oauth/callback<br/>（見本で用意）"]
    end
    subgraph KC["Keycloak（localhost:8080）"]
        K["ログインの画面"]
        J["keycloak/realm.json<br/>✍️ 穴③: 戻り先の登録"]
    end
    R -- "(1) リンクを押す" --> P --> L
    L -. "(1) 302: Keycloak へ行って" .-> K
    K -- "(3) 合言葉 → 302: 戻って" --> P --> C
    C -. "(4) 302: /login へ" .-> R
```

> 💡 **vite の proxy**（見本で用意済み）: 画面（5173）で `/api/…` を開くと、vite が Django（8000）に取り次ぎます。ブラウザから見ると、画面も API も **同じ住所（URL。localhost:5173）**になります。第2回で、ログインの Cookie を画面と API で共有するために、この形にしておきます。

---

## 🛠️ 準備（毎回）

この回から、Keycloak のコンテナが増えます。ターミナルは3つです。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d`（MySQL と **Keycloak** が起動する） |
| 2 | リポジトリ直下 | `uv run python manage.py runserver` |
| 3 | `frontend/` | `npm run dev` |

Keycloak は、起動に20秒ほどかかります。http://localhost:8080 を開いて、Keycloak の画面が出れば準備できています（管理画面のユーザー名とパスワードは `admin` / `admin`。手元の練習用です）。

> 💡 `keycloak/realm.json` を書き換えたときは、`docker compose up -d --force-recreate keycloak` で Keycloak を作り直します。Keycloak は、**起動したときに一度だけ** realm.json を読むからです。作り直すと、Keycloak の中の記録（ログイン中の人など）は消えます。

ブラウザで http://localhost:5173/login を開きます（**localhost** で開きます。`127.0.0.1` だと、戻ってきたときに別の住所（URL）になります）。

---

## ② 完成見本を触る

穴のある3つのファイルを、見本（タグ `oauth-01-sample`）の中身に一時的に入れ替え、Keycloak を作り直します。

```sh
# リポジトリ直下で
git restore --source=oauth-01-sample -- accounts/oauth.py frontend/src/pages/Login.tsx keycloak/realm.json
docker compose up -d --force-recreate keycloak
```

20秒ほど待ってから、画面で確かめます。

1. http://localhost:5173/login の下に「または **Keycloak でログイン**」が出ている
2. 押すと、アドレス欄が `localhost:8080/realms/roadmap/…` に変わり、**Keycloak の画面**（Sign in to your account）が出る
3. `kc-hanako` / `kcpass123` で Sign In
4. アドレス欄が `localhost:5173/login?oauth=received` に戻り、「**Keycloak から引換券（認可コード。code）が届きました。まだログインはしていません**」と出る

テストも動かします。

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py
```

→ **2 passed**。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

**🤔 先に考える**: 「Keycloak でログイン」を押してから、「引換券（認可コード）が届きました」と出るまでに、ブラウザは何回リクエストを送ると思いますか？ そして、**合言葉（パスワード。`kcpass123`）が載るリクエストは、どこ行き**だと思いますか？ **A. localhost:5173（このアプリ）** / **B. localhost:8080（Keycloak）**

<details><summary>答え</summary>

リクエストは **5回**です。合言葉が載るのは、**B の Keycloak 行き**の1回だけです。このアプリ（5173・8000）行きのリクエストには、合言葉は一度も載りません。下の手順で数えて確かめます。

</details>

### 見る手順

1. http://localhost:5173/login を開き、F12 → **Network** タブを開く
2. Network タブの上の **Preserve log**（ログを保持）に✓を入れる。ページが移るたびに記録が消えないようにするため
3. 一度ログアウトした状態にするため、Keycloak を作り直す（`docker compose up -d --force-recreate keycloak`、20秒待つ）。作り直さないと、Keycloak が kc-hanako を覚えていて、合言葉（パスワード）の画面が出ずに戻ってきます（これが第7回で学ぶ SSO です）
4. 「Keycloak でログイン」を押し、kc-hanako で Sign In する
5. Network タブの一番上の **Doc**（文書）を押して、ページの移動だけに絞る

次の5行が並びます（Name の列と Status の列。右の方は省略しています）。

| # | Status | どこへ（行をクリック → Headers → General の Request URL） | 何が起きたか |
| --- | --- | --- | --- |
| (1) | 302 | `localhost:5173/api/auth/oauth/login` | Django が「Keycloak へ行って」と返す |
| (2) | 200 | `localhost:8080/realms/roadmap/protocol/openid-connect/auth?response_type=code&client_id=django-app&redirect_uri=…` | Keycloak のログインの画面 |
| (3) | 302 | `localhost:8080/realms/roadmap/login-actions/authenticate?…`（POST） | **合言葉を Keycloak に送る**。Keycloak が「アプリへ戻って」と返す |
| (4) | 302 | `localhost:5173/api/auth/oauth/callback?session_state=…&iss=…&code=…` | Django が code を受け取り、「/login へ」と返す |
| (5) | 200 | `localhost:5173/login?oauth=received` | 画面が「引換券（認可コード）が届きました」と出す |

それぞれ、次を見ます。

- **(1)** の Headers → Response Headers の `Location`: (2) の住所（URL）がそのまま書いてある。ブラウザは、`Location` を見て、自分で (2) へ移動する（これが**リダイレクト**）
- **(3)** の **Payload** タブ: `username: kc-hanako` と `password: kcpass123` が見える。**行き先は localhost:8080**。合言葉が見えるのは、5行のうちこの1行だけ
- **(3)** の Response Headers の `Location`: (4) の住所。最後に `code=…` が付いている。これが**引換券**
- **(4)** の Request URL: `code=` のあとの長い文字列。ターミナル2（runserver）にも、`GET /api/auth/oauth/callback?…&code=…` の行が出ている

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as ブラウザ
    participant D as このアプリ（5173 → Django）
    participant K as Keycloak（8080）
    B->>D: (1) GET /api/auth/oauth/login
    D-->>B: 302 Location: Keycloak の /auth?response_type=code&client_id=…&redirect_uri=…
    B->>K: (2) GET /auth?…（Location のとおりに移動）
    K-->>B: 200 ログインの画面
    B->>K: (3) POST 名前と合言葉（ここにだけ合言葉が載る）
    K-->>B: 302 Location: redirect_uri?code=…（登録された戻り先か確かめてから）
    B->>D: (4) GET /api/auth/oauth/callback?code=…
    D-->>B: 302 Location: /login?oauth=received
    B->>D: (5) GET /login?oauth=received
    D-->>B: 200 「引換券が届きました」
```

> 📇 **リダイレクト** — 正式名称: **HTTP リダイレクト（302 Found と `Location` ヘッダー）**
> かみくだくと: サーバーが「ここではなく、**あちらへ行ってください**」と、行き先を書いた札（`Location`）を返すことです。ブラウザは札を見て、**自分で**その住所（URL）へ移動します。
> この教材では: OAuth は、このリダイレクトでブラウザを「アプリ → Keycloak → アプリ」と行き来させます。アプリと Keycloak は、ここでは**直接話していません**。ブラウザが、伝言を運んでいます。
> 根拠: https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Status/302

> 📇 **認可コード** — 正式名称: **authorization code**（`code`。この教材では「引換券」と呼ぶ）
> かみくだくと: 「この人は確かめた」という、**1回だけ使える、短い時間で切れる引換券**です。これ自体は身分証（アクセストークン）ではありません。第2回で、このアプリが Keycloak に直接持って行き、身分証と引き換えます。
> 似たものとの違い: JWT の身分証（access）は、それだけで API を呼べました。code は、それだけでは何も呼べません。ブラウザ（アドレス欄や履歴）を通るので、通っても困らないように、引換券にしてあります。
> 根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-1.3.1

見終わったら、3つのファイルを穴の状態に戻し、Keycloak も作り直します。

```sh
# リポジトリ直下で
git restore -- accounts/oauth.py frontend/src/pages/Login.tsx keycloak/realm.json
docker compose up -d --force-recreate keycloak
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。

まず、穴の状態でテストを動かしてみます。

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py
```

```
E       AssertionError: assert {} == {'response_ty...th/callback']}
FAILED tests/test_oauth.py::test_login_redirects_to_keycloak_authorize_endpoint - AssertionError: …
1 failed, 1 passed
```

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① accounts/oauth.py<br/>Keycloak に渡す3つ"] --> B["穴② Login.tsx<br/>「Keycloak でログイン」のリンク"] --> C["穴③ keycloak/realm.json<br/>戻り先を登録する"]
```

---

### チャンク①: 穴① — Keycloak に渡す3つ（`accounts/oauth.py`）

穴の状態の `accounts/oauth.py` は、こうなっています（上の方の住所（URL）の3つの定数は、見本で用意してあります）。

```python
@router.get("/login")
def oauth_login(request: HttpRequest) -> HttpResponseRedirect:
    """ブラウザを、Keycloak のログイン画面へ送る（認可リクエスト）。"""
    params: dict[str, str] = {
        # ✍️ oauth 第1回 穴①: ここを書く（3行。Keycloak に渡す3つ）
    }
    return HttpResponseRedirect(f"{KEYCLOAK_URL}/auth?{urlencode(params)}")
```

**🤔 先に考える**: Keycloak の窓口（エンドポイント）は、ブラウザが突然やってきても、だれの頼みなのか分かりません。ブラウザを送るときに、アドレスの `?` のあとに、何を書いて伝えればいいでしょう？ 思いつくものを2つ挙げてください。

<details><summary>答え</summary>

最低限、次の3つです。

1. **何がほしいか**: 「終わったら、引換券（認可コード。code）をください」（`response_type=code`）
2. **だれが頼んでいるか**: このアプリの名前（`client_id=django-app`）
3. **終わったら、どこへ戻すか**: 戻り先（リダイレクト URI）の住所（`redirect_uri=…/callback`）

合言葉（パスワード）は書きません。合言葉は、利用者が Keycloak の画面で打ちます。

</details>

OAuth の認可リクエストは、この回で**初めて**出てきます。なので、**完成したものを見て、手で打ちます**（コピペはしないでください）。打つ前に、下の 🔬 の分解表を読みます。

**🎯 書くもの**: `# ✍️ oauth 第1回 穴①` のコメント行の代わりに、次の3行。

**🔬 1行ずつ分解**（打つ前に読む）

```python
        "response_type": "code",  # 「終わったら、引換券（code）をください」
        "client_id": CLIENT_ID,  # 頼んでいるのは、どのアプリか
        "redirect_uri": REDIRECT_URI,  # 終わったら、ブラウザをどこへ戻すか
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `"response_type": "code"` | レスポンスタイプ | 「引換券（認可コード）の方式でお願いします」 | 無いと、Keycloak はログインの画面を出さずに、戻り先へ `?error=invalid_request` を付けて戻す。今の callback は `code` が無いので **422** になる |
| `"client_id": CLIENT_ID` | クライアント ID | このアプリの、Keycloak での名前（`django-app`） | 違う名前にすると、`Client not found`（知らないアプリ） |
| `"redirect_uri": REDIRECT_URI` | リダイレクト URI | 終わったあとの戻り先。Keycloak は、**登録された住所と同じ**ときだけ戻す（穴③） | 登録と1文字でも違うと、`Invalid parameter: redirect_uri` |
| `urlencode(params)`（見本で用意） | URL エンコード | 辞書を `response_type=code&client_id=…` の形にする。`:` や `/` は `%3A` `%2F` に置き換える | ― |
| `HttpResponseRedirect(…)`（見本で用意） | 302 で返す | ③ の (1) の `Location` を作る | ― |

**✍️ 自分で書く**: 上の3行を、分解表を見ながら手で打ちます。コメントは、自分の言葉にしてかまいません。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     """ブラウザを、Keycloak のログイン画面へ送る（認可リクエスト）。"""
     params: dict[str, str] = {
-        # ✍️ oauth 第1回 穴①: ここを書く（3行。Keycloak に渡す3つ）
+        "response_type": "code",  # 「終わったら、引換券（code）をください」
+        "client_id": CLIENT_ID,  # 頼んでいるのは、どのアプリか
+        "redirect_uri": REDIRECT_URI,  # 終わったら、ブラウザをどこへ戻すか
     }
     return HttpResponseRedirect(f"{KEYCLOAK_URL}/auth?{urlencode(params)}")
```

</details>

**▶️ 確かめる**: `uv run pytest tests/test_oauth.py` を動かします。

```
2 passed
```

ブラウザでも、http://localhost:5173/api/auth/oauth/login を**アドレス欄に直接**打って開いてみてください。Keycloak の画面に移れば、穴①はできています（ただし、まだ画面にリンクが無いので、直接打っています。そして、穴③がまだなので、Keycloak は「**We are sorry... Invalid parameter: redirect_uri**」と断ります。それで正しい状態です）。

**🔎 答えの見つけ方**: 窓口に渡すものの名前（`response_type` など）は、OAuth の規格（RFC 6749）の「4.1.1. Authorization Request」に一覧があります。Keycloak の窓口の住所は、http://localhost:8080/realms/roadmap/.well-known/openid-configuration を開くと、`authorization_endpoint` に書いてあります。根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-4.1.1

**📖 しくみ**

- **何をしているか**: Keycloak の窓口の住所に、`?response_type=code&client_id=…&redirect_uri=…` を付けて、「そこへ行って」とブラウザに返しています。
- **なぜ必要か**: このアプリは、合言葉を確かめません。確かめるのは Keycloak です。だから、利用者（のブラウザ）を Keycloak へ送り、「だれのために・何を出して・どこへ戻すか」を伝える必要があります。
- **どういう原理で動くか**: Django は 302 と `Location` を返すだけです。ブラウザが `Location` を読んで、自分で Keycloak へ移動します。Keycloak は、届いたアドレスの `?` のあとを読み、`client_id` が登録済みか、`redirect_uri` がそのアプリの登録と同じかを確かめてから、ログインの画面を出します。

---

### チャンク②: 穴② — 「Keycloak でログイン」のリンク（`frontend/src/pages/Login.tsx`）

穴の状態の `Login.tsx` の下の方は、こうなっています。

```tsx
                <button type="submit">ログイン</button>
            </form>
            {/* ✍️ oauth 第1回 穴②: ここに「Keycloak でログイン」のリンクを書く（3行） */}
        </main>
```

**🤔 先に考える**: 今までの画面は、ボタンを押すと `fetch(…)` で API を呼び、返ってきた JSON を画面に出していました。「Keycloak でログイン」も `fetch("/api/auth/oauth/login")` で呼べばいいでしょうか？ **A. fetch で呼ぶ** / **B. ふつうのリンク（`<a href>`）で、ページごと移動する**

<details><summary>答え</summary>

**B** です。OAuth では、**ブラウザそのものが** Keycloak の画面へ移動して、利用者が Keycloak の画面で合言葉（パスワード）を打つ必要があります。`fetch` は、画面を移動せずに裏で返事を受け取るだけなので、Keycloak の画面が利用者に見えません（しかも、別の住所（URL）の Keycloak の返事は、CORS で読めません）。だから、ふつうのリンクで**ページごと**移動します。

</details>

`<a href>` は、第4部で `Link`（react-router）の形で書きました。今回は、ほかの住所へページごと移るので、react-router の `Link` ではなく、ふつうの `<a>` を使います。**穴うめ**で書きます。

**🎯 書くもの**: `{/* ✍️ oauth 第1回 穴② … */}` の1行の代わりに、「または Keycloak でログイン」という段落を書き、「Keycloak でログイン」の部分を、`/api/auth/oauth/login` へのリンクにします。

**✍️ 自分で書く**（穴うめ）: `___` を埋めます。

```tsx
            <p>
                または <a href="___">___</a>
            </p>
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `href="___"` | 穴①の窓口（エンドポイント）の住所。`accounts/oauth.py` の `@router.get("/login")` と、`config/api.py` の `api.add_router("/auth/oauth", …)` と、頭の `/api` をつなげる |
| `>___<` | 画面に出す文字（「Keycloak でログイン」） |

<details><summary>ヒント1: 住所のつなげ方</summary>

`/api` ＋ `/auth/oauth` ＋ `/login`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
                 <button type="submit">ログイン</button>
             </form>
-            {/* ✍️ oauth 第1回 穴②: ここに「Keycloak でログイン」のリンクを書く（3行） */}
+            <p>
+                または <a href="/api/auth/oauth/login">Keycloak でログイン</a>
+            </p>
         </main>
```

</details>

**▶️ 確かめる**: http://localhost:5173/login に「または **Keycloak でログイン**」が出ます。押すと、Keycloak の住所に移り、「**We are sorry... Invalid parameter: redirect_uri**」と出ます。

**まだ失敗します。** でも、ここまで来れば、(1) と (2) のリクエストは正しく出ています。Network タブで、(2) の Status が **400** になっているのを確かめてください。Keycloak が「その戻り先（リダイレクト URI）は、登録されていない」と断っています。これを穴③で直します。

**🔎 答えの見つけ方**: Keycloak が断った理由は、ターミナル1で `docker compose logs keycloak --tail 5` を打つと、最後の行に `error="invalid_redirect_uri"` と出ています。画面の文より、ログの方が理由がはっきり書いてあります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `<a href="/api/auth/oauth/login">` | アンカー（リンク） | 押すと、ブラウザが**ページごと**その住所へ移動する | `fetch` にすると、Keycloak の画面が利用者に見えない |
| `/api/…` で始まる住所 | 同じ住所の中のパス | `http://localhost:5173` を省いた書き方。vite の proxy が Django へ取り次ぐ | `http://127.0.0.1:8000/api/…` と書くと、第2回で Cookie が画面と API で分かれてしまう |

**📖 しくみ**

- **何をしているか**: ログインのページに、Django の `/api/auth/oauth/login` へのふつうのリンクを置いています。
- **なぜ必要か**: OAuth は、利用者が**自分の目で Keycloak の画面を見て**、そこで合言葉を打つ仕組みです。ブラウザそのものを Keycloak へ移す必要があるので、`fetch` ではなくページの移動にします。
- **どういう原理で動くか**: リンクを押すと、ブラウザは `localhost:5173/api/auth/oauth/login` を開きます。vite の proxy がそれを Django に取り次ぎ、Django が 302 で Keycloak の住所を返します。ブラウザはその住所へ移動します（③ の (1)(2)）。

---

### チャンク③: 穴③ — 戻り先を登録する（`keycloak/realm.json`）

`keycloak/realm.json` は、Keycloak に「このアプリ（`django-app`）と、利用者（`kc-hanako`）がいる」と教える設定ファイルです（中身は前の oauth-1 と同じ）。穴の状態では、戻り先（リダイレクト URI）の一覧が空です。

```json
            "redirectUris": []
```

JSON にはコメントが書けないので、`✍️` の印はありません。この `[]` が穴③です。

**🤔 先に考える**: Keycloak は、なぜ「登録された戻り先」にしかブラウザを戻さないのでしょう？ もし、`redirect_uri` に**どんな住所（URL）でも**書けたら、何が起きるでしょう？（ヒント: 戻り先には、引換券（認可コード。code）が付きます）

<details><summary>答え</summary>

悪い人が、`redirect_uri=https://悪い人のサイト/…` にしたリンクを作って、利用者に押させることができてしまいます。利用者がいつもどおり Keycloak で合言葉（パスワード）を打つと、Keycloak は**悪い人のサイトに**引換券を付けて戻してしまいます。引換券が盗まれます。

だから、認可サーバーは、アプリを登録するときに戻り先も登録させ、**登録と完全に同じ住所**にしか戻しません。

</details>

`redirectUris` は初めてですが、書くのは住所1つです。**日本語の説明（🎯）とヒントだけ**を見て書きます。

**🎯 書くもの**: `"redirectUris": []` の `[]` の中に、`accounts/oauth.py` の `REDIRECT_URI` と**まったく同じ住所**を、文字列で1つ書く。書いたら、Keycloak を作り直す。

```sh
# リポジトリ直下で
docker compose up -d --force-recreate keycloak
```

<details><summary>ヒント1: どこを見るか</summary>

`accounts/oauth.py` の上の方の `REDIRECT_URI = "…"` の `"…"` の部分。`http://` から最後の `/callback` まで、1文字も変えずに。

</details>

<details><summary>答え合わせ（差分）</summary>

```diff
-            "redirectUris": []
+            "redirectUris": ["http://localhost:5173/api/auth/oauth/callback"]
```

</details>

**▶️ 確かめる**: 20秒ほど待ってから、http://localhost:5173/login の「Keycloak でログイン」を押します。Keycloak の画面で `kc-hanako` / `kcpass123` → Sign In → 「**引換券（code）が届きました**」と出れば完成です。

**🔎 答えの見つけ方**: 書いたのに `Invalid parameter: redirect_uri` のままなら、(a) Keycloak を作り直したか（作り直さないと realm.json は読まれない）、(b) 住所が1文字も違わないか（`localhost` と `127.0.0.1`、末尾の `/` の有無も「違う住所」）を見ます。Keycloak の管理画面（http://localhost:8080 → `admin` / `admin` → 左上で realm を **roadmap** に切り替え → Clients → django-app → **Valid redirect URIs**）で、読み込まれた値を確かめられます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `"clientId": "django-app"`（用意済み） | クライアント ID | このアプリの、Keycloak での名前。穴①の `client_id` と同じ | ― |
| `"redirectUris": ["…/callback"]` | 有効なリダイレクト URI | このアプリに戻してよい住所の一覧 | 空だと、どこにも戻せないので `Invalid parameter: redirect_uri` |
| `"users": [ … kc-hanako … ]`（用意済み） | 利用者 | 練習用の利用者と合言葉。合言葉は **Keycloak だけ**が持つ。Django の DB には無い | ― |

**📖 しくみ**

- **何をしているか**: Keycloak に、「`django-app` のための戻り先は、この住所だけ」と登録しています。
- **なぜ必要か**: 戻り先には引換券が付きます。登録していない住所にも戻せたら、引換券を、悪い人のサイトへ送らせることができてしまいます。
- **どういう原理で動くか**: Keycloak は、(2) で届いた `redirect_uri` を、`django-app` の登録（`redirectUris`）と比べます。同じならログインの画面を出し、合言葉が正しければ、その住所に `code` を付けて 302 で戻します（③ の (3)）。違えば、ログインの画面を出す前に断ります。

---

### 🧪 壊してみる（ログイン専門の窓口が止まったら）

OAuth は、ログインを Keycloak に任せる仕組みです。では、Keycloak が止まったら、どうなるでしょう？

```sh
# リポジトリ直下で
docker compose stop keycloak
```

**予想**: 「Keycloak でログイン」を押すと、どうなると思いますか？ **A. 今までどおりログインできる** / **B. 画面にエラーが出る** / **C. ブラウザが Keycloak につながらない**

<details><summary>結果</summary>

**C** です。(1) の 302 までは Django が返せますが、(2) でブラウザが `localhost:8080` につながらず、「このサイトにアクセスできません」「localhost で接続が拒否されました」と出ます。

一方で、上の「ユーザー名・パスワード」のログイン（JWT。このアプリが自分でパスワードを確かめる）は、Keycloak が止まっていても**使えます**。

**ログインを1か所に任せると、その1か所が止まったとき、そこに任せたアプリは全部ログインできなくなります。** だから実務では、ログイン専門のサーバーは、何台も並べて止まらないようにしたり、Google や Okta のような、止まりにくいサービスに任せたりします。

</details>

確かめたら、`docker compose up -d keycloak` で戻してください（20秒ほどかかります）。

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、自分で書いたもので、② と同じ動きになることを確かめます。

1. http://localhost:5173/login に「または Keycloak でログイン」が出る
2. 押すと Keycloak の画面 → kc-hanako で Sign In → 「引換券（認可コード。code）が届きました」
3. ③ と同じく、Network タブ（Preserve log・Doc）で5行を数え、**合言葉（パスワード）が載るのは (3) の localhost:8080 行きだけ**であることを確かめる
4. テストと型チェック

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py     # → 2 passed
uv run ruff check . && uv run mypy .
cd frontend && npx tsc -b && npm run lint
```

5. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff oauth-01-sample -- accounts/oauth.py frontend/src/pages/Login.tsx keycloak/realm.json
```

---

## 🔍 ほかのログインと比べる（5つの問いの 4. 何が良いか）

本編で作った3つのログインと、今日の OAuth を並べます。

| 観点 | Basic 認証 | セッション | JWT | **OAuth（今日）** |
| --- | --- | --- | --- | --- |
| 合言葉（パスワード）を受け取るのは | このアプリ（毎回） | このアプリ（ログインのとき） | このアプリ（ログインのとき） | **Keycloak だけ** |
| このアプリが合言葉をしまう責任 | ある | ある | ある | **ない** |
| アプリが10個あったら、合言葉は | 10個 | 10個 | 10個 | **1個**（Keycloak の分だけ） |
| 辞めた人を止めるのは | 10か所 | 10か所 | 10か所 | **1か所** |
| 部品の数 | 少ない | 少ない | 少ない | **多い**（Keycloak が増える） |
| ログインの窓口（認可サーバー）が止まったら | ― | ― | ― | **ログインできない**（🧪） |

---

## ❓ もう一度、5つの問いに答える

回の始めにメモした答えを見ずに、もう一度、5つに**自分の言葉で**2〜4行ずつ答えてください。書けたら、始めの答えと比べ、「答えられるようになったこと」を下の ✅ に書きます。書いたものを送ってくれれば、足りないところ・ずれているところを返します。**答えられない問いが残ったら、第2回へ進む前に、その問いだけを補います**（§0.6.6）。

1. OAuth とは何か
2. なぜ必要か
3. どんな仕組みか（だれが・いつ・何を送るか）
4. 何が良いか
5. 何が悪いか

<details><summary>🧾 5つの問いのまとめ（第1回の時点。自分で書いてから開く）</summary>

1. **とは何か**: 合言葉（パスワード）はログイン専門の窓口（認可サーバー。今日は Keycloak）にだけ見せ、アプリ（クライアント）には、1回だけ使える引換券（認可コード）を渡す約束ごと（OAuth 2.0）。
2. **なぜ必要か**: アプリごとに合言葉を作り、しまい、止めるのは、利用者にもアプリにも重い。合言葉を1か所に集めれば、アプリは合言葉を持たずに済み、止めるのも1か所で済む。
3. **どんな仕組みか**: アプリが 302 でブラウザを窓口（認可サーバー）へ送る（`response_type`・`client_id`・`redirect_uri` を付けて）→ 利用者が窓口で合言葉を打つ → 窓口が、登録された戻り先（リダイレクト URI）にだけ、`code` を付けて 302 でブラウザを戻す。アプリと窓口は直接話さず、ブラウザが伝言を運ぶ。第2回で、アプリが窓口に直接 `code` を持って行く。
4. **何が良いか**: このアプリは合言葉を一度も受け取らない（Network タブの (3) だけ）。アプリが増えても、合言葉と止める場所は1つ。
5. **何が悪いか**: 部品が増え、流れが長い（5回の行き来）。窓口が止まると、任せたアプリは全部ログインできない（🧪）。戻り先の登録など、設定を1つ間違えるとつながらない（穴③）。

</details>

---

## ✏️ 自分で地図を描く

一部を `＿＿＿` にした地図です。各 `＿＿＿` に一言ずつ書き込みます。

```
ブラウザ ──(1) リンクを押す──▶ Django /oauth/login
          ◀──(1) 302 Location: Keycloak の /auth?＿＿＿=code&client_id=＿＿＿&redirect_uri=＿＿＿
ブラウザ ──(2)──▶ Keycloak のログインの画面
ブラウザ ──(3) 名前と ＿＿＿ ──▶ Keycloak（この1回だけ）
          ◀──(3) 302 Location: ＿＿＿?code=＿＿＿（Keycloak は ＿＿＿ と同じか確かめてから戻す）
ブラウザ ──(4)──▶ Django /oauth/callback（code を受け取る。第2回で ＿＿＿ に引き換える）
```

<details><summary>答え合わせ</summary>

1. `response_type` / `django-app` / `http://localhost:5173/api/auth/oauth/callback`
2. 合言葉（パスワード。password）
3. 戻り先（リダイレクト URI。redirect_uri）/ 引換券（認可コード）/ 登録された `redirectUris`
4. 身分証（アクセストークン）

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: 「Google でログイン」は、アプリが Google に合言葉（パスワード）を送っているのだと思っていたけど、実は、アプリは合言葉を一度も見ていなかった。

## ✅ できるようになったこと

- [ ] OAuth の3人の登場人物（利用者・クライアント・認可サーバー）を、今日の画面の中で指させる
- [ ] 「Keycloak でログイン」を押してから戻るまでの5回のリクエストを数え、合言葉（パスワード）がどこにだけ送られるかを説明できる
- [ ] 戻り先（リダイレクト URI。redirect_uri）を登録しておかなければならない理由を、「引換券（認可コード）が盗まれる」場面で説明できる

## ⏭️ 次の問い（第2回）

今日、ブラウザは引換券（認可コード。`code`）を持って戻ってきました。でも、画面は「まだログインはしていません」のままです。`code` は、それだけでは「だれか」も分からず、API も呼べません。

→ **このアプリは、引換券をどこへ持って行けば、「この人は kc-hanako」と分かる身分証（アクセストークン）に引き換えられるでしょう？ そのとき、引換券を拾っただけの悪い人が引き換えられないようにするには、何を一緒に見せればいいでしょう？** 第2回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | `docker compose ps` で `db` と `keycloak` が `running` か。http://localhost:8080 が開くか（起動に20秒かかる）。ターミナル2・3が止まっていないか |
| **Q2. 何て言ってる？** | Keycloak の画面の文（`Invalid parameter: redirect_uri` なら穴③か、Keycloak の作り直し忘れ。`Client not found` なら穴①の `client_id`）と、`docker compose logs keycloak --tail 5` の `error="…"`。テストなら `uv run pytest tests/test_oauth.py` の `E` の行 |
| **Q3. 呼んだら返事は来る？** | Network タブ（Preserve log・Doc）の5行。(1) が 404 なら、`frontend/vite.config.ts` に proxy があるか（無ければ、`/api` が Django に届かず、vite が 404 を返す）。(4) が 422 なら、戻ってきた住所（URL）に `code=` が無く `error=` が付いている（Keycloak が断った理由が `error_description=` に書いてある）。(1) が 500 ならターミナル2の最後の行。合言葉（パスワード）を聞かれずに戻ってきたら、Keycloak が前のログインを覚えている（作り直すと消える） |
