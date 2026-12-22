# oauth 第3回（応用）: 他人のログインの続き（code）を押し付けられても、ログインしない

**重要度**: 🔴 毎日使う。OAuth のライブラリ（Authlib・django-allauth など）は、どれも裏でこの回の `state` を作って比べています。ライブラリが `mismatching_state` や `State mismatch` と怒ったとき、何が合っていないのかが分かるようになります。
**前提**:
- oauth 第2回: callback で code を身分証（アクセストークン）に引き換え、Django のセッションでログインさせる
**この回で新しく学ぶこと**:
- **state（ステート）**: 行きに渡した番号札が、帰りに同じブラウザへ戻ってきたかを確かめる
**書く量**: 3か所、合わせて8行ほど（`accounts/oauth.py` 3行と3行、`Login.tsx` 3〜5行）。

この回は **応用の回**です（全7回の計画は [README.md](README.md)）。今回は、**コードより先に図で流れを見ます**。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第2回で、お店（Django）が「この人は kc-hanako だ」と知ったのは、どの歩ででしたか？ 次の3つから選んでください（「分からない」でかまいません）。

- **A.** ブラウザが `?code=…` を持って戻ってきたとき
- **B.** 身分証（アクセストークン）を役所（Keycloak）に見せて、「だれの？」と聞いたとき
- **C.** `auth.login` を呼んだとき

<details><summary>答え</summary>

**B** です。code（引換券。認可コード）には名前が書いてありません。お店は code を裏口で身分証に引き換え、その身分証を役所に見せて（トークンイントロスペクション）、初めて「kc-hanako」と知ります。C の `auth.login` は、知った名前でセッションを作る歩です。

</details>

---

## 🖼️ 先に図で流れを見る

まず、流れを1歩ずつ進められる図のページを開きます。

```sh
# リポジトリ直下で（cmux の中なら、横にブラウザの枠が開く）
cmux browser open "file://$PWD/docs/ext/oauth/03-state-flow.html"
# cmux の外なら
open docs/ext/oauth/03-state-flow.html
```

上の4つのボタンを、次の順に見ます。各場面で「次へ ▶」（または `→` キー）を押して、1歩ずつ進めます。

| 順 | ボタン | 見るところ |
| --- | --- | --- |
| 1 | ① 全体の流れ | 第1回〜第3回のログインの全部。**青い線**（ブラウザが通る道）と**オレンジの太い線**（裏口。サーバーどうし）の違い。下の「お店の持ち物・控え」が、いつ書かれて、いつ消えるか |
| 2 | ② 攻撃：state なし | 悪い人（kc-taro）が、**自分の**ログインの続きを、あなたに開かせる。あなたのブラウザが kc-taro になってしまう |
| 3 | ③ 守り：state あり | 同じ攻撃が、どの歩で止まるか |
| 4 | ④ callback の分かれ道 | callback が、戻ってきたブラウザをどの順で疑うか |

① は、第2回のあとに話した「あなた・お店・役所」の図と同じものです。番号札（state）の歩だけが増えています。

---

## ① 今日できるようになること

**悪い人が、自分のログインの続き（code 付きの callback の住所（URL））をあなたに開かせても、あなたのブラウザはログインしません。画面に「このブラウザで始めたログインではないため、ログインしませんでした」と出ます。** ふつうに「Keycloak でログイン」を押したときは、今までどおりログインできます。

**今のままだと何が困るか**: 図の ② のとおり、あなたのブラウザが**悪い人のアカウント**でログインしてしまいます。あなたが気づかずに、届け先の住所やカードの情報を登録すると、それは悪い人のアカウントに入ります。悪い人は、あとで自分のアカウントでログインして、それを見られます。これを **ログイン CSRF**（login CSRF）と呼びます。

**実務では、こんな場面で役立ちます。**

- 「Google でログイン」から戻ったときに、ライブラリが `mismatching_state`（state が合わない）と怒ることがあります。よくある原因は、「ログインを始めたのと**別の住所**（`localhost` と `127.0.0.1` など）に戻ってきて、セッションの Cookie が届いていない」ことです。今日の仕組みが分かれば、原因をすぐに疑えます
- OAuth を自分で書くとき（ライブラリを使わないとき）、`state` を忘れると、セキュリティの診断でかならず指摘されます

---

## 🧪 まず攻撃されてみる

今のコード（穴の状態。第2回と同じ動き）で、図の ② を本当に起こします。

**準備**: Keycloak を作り直して、悪い人役の `kc-taro`（`keycloak/realm.json` に足しました）を読み込みます。

```sh
# リポジトリ直下で
docker compose up -d --force-recreate keycloak
```

20秒ほど待ってから、**悪い人の役**をするスクリプトを動かします。悪い人が自分のパソコンでやること（kc-taro でログインし、戻り先の住所を開かずに手に入れる）を、ブラウザの代わりにやります。

```sh
# リポジトリ直下で
uv run python scripts/oauth_attacker_link.py
```

```
悪い人（kc-taro）の callback の住所です。60秒以内に、あなたのブラウザで開いてください:

http://localhost:5173/api/auth/oauth/callback?session_state=…&iss=…&code=…
```

出てきた住所をコピーして、**60秒以内に**、あなたのブラウザのアドレス欄に貼って開きます（引換券は60秒で切れます）。

→ 画面に「**kc-taro でログイン中（Keycloak）**」と出ます。あなたは kc-taro のパスワードを知らないのに、kc-taro としてログインしました。

✅ 検証済み: Keycloak 26.4 / Django 5.x（第2回のコードで、あなた役のブラウザの `/me` が `{"username": "kc-taro"}` を返した）

---

## 🛠️ 先に自分で決める

お店（Django）は、戻ってきたブラウザが「**自分でログインを始めたブラウザか**」を確かめたい。どうしますか？

- **A.** callback で、リクエストの `Referer`（どこのページから来たか）が Keycloak かを確かめる
- **B.** 行き（`/login`）で、推測できない番号札を作ってブラウザのセッションに控え、役所に預ける。帰り（`/callback`）で、戻ってきた番号札と控えを比べる
- **C.** 引換券（code）の期限を、60秒から5秒に縮める

どれにするか、理由を一言で決めてください。

<details><summary>この回で選んだもの（決めてから開く）</summary>

この回は **B** にします。これが OAuth の規格の `state` です（RFC 6749 10.12）。

- **A** は、攻撃を防げません。悪い人の住所は、本物の Keycloak を通って作られたものです。それに、あなたが開いたとき `Referer` はメールやチャットのページになり、ふつうのログインでも Referer を送らないブラウザがあります
- **C** は、攻撃しにくくなるだけです。悪い人は、自分のページにリンクを埋め込んで、あなたが開いた瞬間に新しい code を作ればよいのです
- **B** は、番号札の控えが**ブラウザごと**（セッションごと）にあることを使います。悪い人の番号札は、悪い人のセッションにだけ控えられます。あなたのセッションには無いので、比べれば分かります

</details>

---

## ② 完成見本を触る

穴のある2つのファイルを、見本（タグ `oauth-03-sample`）の中身に一時的に入れ替えます。

```sh
# リポジトリ直下で
git restore --source=oauth-03-sample -- accounts/oauth.py frontend/src/pages/Login.tsx
```

1. もう一度 `uv run python scripts/oauth_attacker_link.py` → 出た住所を、60秒以内にあなたのブラウザで開く
   → 「**このブラウザで始めたログインではないため、ログインしませんでした**」
2. http://localhost:5173/login の「Keycloak でログイン」を押す（kc-hanako。パスワードを聞かれたら `kcpass123`）
   → 「**kc-hanako でログイン中（Keycloak）**」。ふつうのログインは今までどおり
3. テスト

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py
```

→ **9 passed**。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。

---

## ③ 裏のやり取りを見る

**🤔 先に考える**: 番号札（state）を比べるのは、お店（Django）の中です。攻撃を止めたとき、runserver の画面（ターミナル2）に `→ Keycloak へ POST /token` は出ると思いますか？ **A. 出る** / **B. 出ない**

<details><summary>答え</summary>

**B** です。番号札を比べるのは、code を役所に持って行く**前**です。合わなければ、そこで止まるので、裏口（`/token`）へは行きません。悪い人の code は、一度も使われません。図のページの ④ の一番上の箱です。

</details>

### 見る手順

1. F12 → **Network** タブ → **Preserve log** に✓（第1回と同じ）
2. 「Keycloak でログイン」を押して、kc-hanako でログインする
3. **Doc** で絞り込み、(1) と (4) の行を見る

| # | どこを見る | 見えるもの |
| --- | --- | --- |
| (1) | `…/oauth/login` の行 → Headers → Response Headers の `Location` | Keycloak への住所の最後に `&state=…`（22文字ほどの英数字） |
| (4) | `…/oauth/callback?…` の行 → Headers → Request URL | `state=…`。**(1) と同じ文字** |
| (4) | 同じ行 → Request Headers の `Cookie` | `sessionid=…`。お店はこの番号で、控えのあるセッションを開く |

もう1回「Keycloak でログイン」を押すと、`state` は**別の文字**になります。毎回、新しく作っているからです。

次に、攻撃のときを見ます。ターミナル2で Enter を何回か押して空行を作ってから、`scripts/oauth_attacker_link.py` の住所をあなたのブラウザで開きます。ターミナル2に出るのは、次の1行だけです（`→ Keycloak へ POST /token` が出ない）。

```
"GET /api/auth/oauth/callback?state=…&session_state=…&iss=…&code=… HTTP/1.1" 302 0
```

### 見たものを図にすると

```mermaid
sequenceDiagram
    participant B as あなたのブラウザ
    participant D as お店（Django）
    participant K as 役所（Keycloak）
    B->>D: (1) GET /api/auth/oauth/login
    Note over D: 穴① 番号札 state=A7f3… を作り<br/>あなたのセッションに控える
    D-->>B: 302 Location: …/auth?…&state=A7f3… ＋ Set-Cookie: sessionid
    B->>K: (2)(3) ログイン画面・パスワード
    K-->>B: 302 Location: …/callback?state=A7f3…&code=X（state はそのまま返る）
    B->>D: (4) GET /callback?code=X&state=A7f3…（Cookie: sessionid）
    Note over D: 穴② 控え A7f3… と比べる → 同じ。控えを消す
    rect rgb(255, 245, 220)
    D->>K: (5)(6) 裏口: 引き換え・照会（第2回）
    end
    D-->>B: 302 /login?oauth=loggedin
```

攻撃のときは、(4) の `state` が悪い人の番号札（あなたのセッションには控えが無い）なので、穴②で止まり、(5)(6) は起きません。図のページの ③ で、同じ流れを1歩ずつ見られます。

> 📇 **state**（ステート） — 正式名称: **state parameter**（OAuth 2.0。RFC 6749 4.1.1・10.12）
> かみくだくと: 行き（認可リクエスト）に付けて役所に預け、帰り（callback）にそのまま返してもらう**番号札**です。役所は中身を見ません。お店だけが「この番号札は、このブラウザに渡したものか」を、セッションの控えと比べて確かめます。
> 大事な決まり: 推測できないこと（乱数）。ブラウザ（セッション）ごとに違うこと。1回使ったら捨てること。
> 根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-10.12

> 📇 **ログイン CSRF** — 正式名称: **login cross-site request forgery**（CSRF。クロスサイトリクエストフォージェリ）
> かみくだくと: 悪い人が、あなたのブラウザに、**悪い人のアカウント**でログインさせる攻撃です。ふつうの CSRF は「あなたとして、勝手に何かさせる」。ログイン CSRF は逆で「あなたを、悪い人にしてしまう」。
> 根拠: https://datatracker.ietf.org/doc/html/rfc6749#section-10.12

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- accounts/oauth.py frontend/src/pages/Login.tsx
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴の状態でテストを動かすと、9つ全部が失敗します（`KeyError: 'state'`。行きの住所に state が無いため）。

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py     # → 9 failed
```

> 💡 書いている途中で保存すると、runserver が途中の状態を読み込んで止まることがあります。止まったら、直して保存し直します。それでも動かなければ、runserver を起動し直します。

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① accounts/oauth.py<br/>行き: 番号札を作り、控え、役所に預ける"] --> B["穴② accounts/oauth.py<br/>帰り: 控えと比べ、違えば止める"] --> C["穴③ Login.tsx<br/>止めたことを画面で知らせる"]
```

---

### チャンク①: 穴① — 行きに番号札を作って控え、役所に預ける（`accounts/oauth.py`）

穴の状態の `oauth_login` は、こうなっています。

```python
@router.get("/login")
def oauth_login(request: HttpRequest) -> HttpResponseRedirect:
    """ブラウザを、Keycloak のログイン画面へ送る（認可リクエスト）。"""
    # 行きの番号（state）。推測できない乱数を作り、このブラウザのセッションに控えておく
    # ✍️ oauth 第3回 穴①: ここを書く（2行。番号を作り、セッションに控える）
    params: dict[str, str] = {
        "response_type": "code",  # 「終わったら、引換券（code）をください」
        "client_id": CLIENT_ID,  # 頼んでいるのは、どのアプリか
        "redirect_uri": REDIRECT_URI,  # 終わったら、ブラウザをどこへ戻すか
        # ✍️ oauth 第3回 穴①のつづき: ここを書く（1行。番号を Keycloak へ渡す）
    }
```

**🤔 先に考える**: 番号札は、どこに控えますか？ **A. お店の変数（`STATE = …` のように、ファイルの一番上に1つ）** / **B. このブラウザのセッション（`request.session`）**

<details><summary>答え</summary>

**B** です。A だと、お店全体で番号札が1つしかありません。悪い人が `/login` を開いた直後に、あなたが悪い人の住所を開くと、番号札が一致してしまいます。セッションに控えれば、**ブラウザごとに**別の控えになります。

</details>

乱数を作る `secrets` と、セッション（`request.session`）は、ここで初めて書きます。1回目なので、**手で打ちます**（コピーしない）。打つ前に、下の 🔬 を読みます。

**🔬 1行ずつ分解**（打つ前に読む）

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `secrets.token_urlsafe(16)` | シークレッツ・トークン URL セーフ | 推測できない乱数を16バイト作り、URL に入れてよい文字（22文字ほど）にする | `random` を使うと、続きの数を推測されることがある。規格は「推測できないこと」を求めている |
| `request.session["oauth_state"] = state` | セッション（session） | このブラウザ用の控え帳のページに、番号札を書く。Django が、返事に `Set-Cookie: sessionid` を付ける | 無いと、帰りに比べる相手が無い |
| `"state": state,` | ステート | 役所への住所に `&state=…` を付ける。役所は、帰りにそのまま返す | 無いと、帰りに state が戻ってこない（🧪 で試す） |
| `import secrets  # noqa: F401 …`（見本で用意） | ― | Python に最初から入っている乱数の道具。穴の状態では使っていないので、ruff に怒られないための `noqa` の印が付いている | 穴①を書いたら、`# noqa: …` から後ろを消す |

**🎯 書くもの**: 2か所に3行。

```python
    # 行きの番号（state）。推測できない乱数を作り、このブラウザのセッションに控えておく
    state = secrets.token_urlsafe(16)
    request.session["oauth_state"] = state
    params: dict[str, str] = {
        …
        "redirect_uri": REDIRECT_URI,  # 終わったら、ブラウザをどこへ戻すか
        "state": state,  # 「戻すとき、この番号もそのまま付けて返して」
    }
```

✅ 検証済み: 見本（`oauth-03-sample`）と同じ行

**✍️ 自分で書く**: 上の3行を、`✍️` のコメント行の代わりに手で打ちます。ファイルの上の `import secrets` の行の `# noqa: …` から後ろも消します。

**▶️ 確かめる**: `uv run pytest tests/test_oauth.py` → **4 failed, 5 passed**。残りの4つは、穴②の「違えば止める」です。画面では、Network タブの (1) の `Location` に `&state=…` が付きます。

**🔎 答えの見つけ方**: state が付いたかは、Network タブの (1) の `Location`。セッションに控えたかは、(1) の Response Headers に `Set-Cookie: sessionid` があるか。

**📖 しくみ**

- **何をしているか**: ログインを始めるたびに、推測できない番号札を作り、このブラウザのセッションに控えます。同じ番号札を、役所への住所に付けて預けます。
- **なぜ必要か**: 帰り（callback）で「このブラウザが自分で始めたログインか」を確かめるには、行きに何かを控えておくしかありません。役所に預けるのは、役所が帰りにそのまま返してくれるからです。
- **どういう原理で動くか**: `request.session` に書くと、Django のセッションの仕組み（ミドルウェア）が、返事を返すときに DB のセッションの表へ保存し、まだ Cookie が無ければ `Set-Cookie: sessionid` を付けます。ログイン前のブラウザにもセッションは作れます。帰りに同じブラウザから `sessionid` が届けば、同じ控えを開けます。

---

### チャンク②: 穴② — 帰りに控えと比べ、違えば止める（`accounts/oauth.py`）

穴の状態の `oauth_callback` の始めは、こうなっています。帰りの番号札は、引数の `state` に入ってきます（見本で用意。付いていなければ空の文字 `""`）。

```python
@router.get("/callback")
def oauth_callback(request: HttpRequest, code: str, state: str = "") -> HttpResponseRedirect:
    """Keycloak から戻ってきたブラウザを受け取り、code を身分証に引き換えて、ログインさせる。"""
    # (4') 帰りの番号が、このブラウザの行きの番号と同じか。違えば、ほかの人が始めたログイン
    # ✍️ oauth 第3回 穴②: ここを書く（3行。控えを取り出して消し、帰りの番号と違えば止める）

    try:
```

**🤔 先に考える**: 控えを比べたあと、控えはどうしますか？ **A. 残しておく（次も使える）** / **B. 消す（1回きり）**

<details><summary>答え</summary>

**B** です。残しておくと、同じ番号札の住所を何度でも通せてしまいます。規格も、番号札は1回きりにするよう求めています。`pop` は「取り出して、消す」を1回でやります。

</details>

セッションは、穴①で書きました。2回目なので、**穴うめ**で書きます。

**🎯 書くもの**: `# ✍️ oauth 第3回 穴②` の行の代わりに、次の3行。`___` を埋めます。

```python
    expected = request.session.___("oauth_state", None)  # 控えは1回使ったら消す
    if state != ___:
        return HttpResponseRedirect("/login?oauth=___")
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `request.session.___(…)` | 上の 🤔 の答え。辞書から「取り出して、消す」メソッド。控えが無ければ、2つ目の引数（`None`）を返す |
| `if state != ___:` | すぐ上の行で取り出した控え |
| `oauth=___` | 穴③で画面が見る印。`tests/test_oauth.py` の `assert res["Location"] == …` にある |

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     # (4') 帰りの番号が、このブラウザの行きの番号と同じか。違えば、ほかの人が始めたログイン
-    # ✍️ oauth 第3回 穴②: ここを書く（3行。控えを取り出して消し、帰りの番号と違えば止める）
+    expected = request.session.pop("oauth_state", None)  # 控えは1回使ったら消す
+    if state != expected:
+        return HttpResponseRedirect("/login?oauth=state_mismatch")

     try:
```

</details>

**▶️ 確かめる**: `uv run pytest tests/test_oauth.py` → **9 passed**。画面では、悪い人の住所を開くと `?oauth=state_mismatch` に戻されます（知らせは、まだ出ません。穴③）。

**🔎 答えの見つけ方**: 止まった場所は、ターミナル2で分かります。`→ Keycloak へ POST /token` が**出ていなければ**穴②で止まった。出ていれば穴②より後ろ（第2回の 🩺）。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `request.session.pop("oauth_state", None)` | ポップ | 控えを取り出して、セッションから消す。無ければ `None` | `get` にすると控えが残り、同じ住所を2回通せる（テスト `test_state_can_be_used_only_once` が落ちる） |
| `if state != expected:` | ― | 帰りの番号札と控えが違えば | 控えが無い（`None`）ときも、`state` は文字なので「違う」になる |
| `return HttpResponseRedirect("/login?oauth=state_mismatch")` | ― | code を使わずに、ログインのページへ戻す | try の後ろに置くと、悪い人の code を引き換えてから止めることになる |

**📖 しくみ**

- **何をしているか**: 戻ってきたブラウザのセッションから控えを取り出して消し、帰りの番号札と比べます。違えば、code に手を付けずに戻します。
- **なぜ必要か**: 悪い人の住所に付いている番号札は、**悪い人のセッション**に控えられたものです。あなたのセッションの控えとは合いません。ここで比べなければ、第2回と同じく、あなたのブラウザが悪い人としてログインします。
- **どういう原理で動くか**: ブラウザが callback を開くと、`sessionid` の Cookie も一緒に届きます。Django は、その番号の控え帳のページを開いて `request.session` にします。悪い人のブラウザで始めたログインの控えは、悪い人の `sessionid` のページにあり、あなたの Cookie からは開けません。

---

### チャンク③: 穴③ — 止めたことを画面で知らせる（`frontend/src/pages/Login.tsx`）

穴の状態の `Login.tsx` の画面の部分は、こうなっています。

```tsx
            {searchParams.get("oauth") === "failed" && (
                <p>Keycloak でのログインに失敗しました</p>
            )}
            {/* ✍️ oauth 第3回 穴③: ここに、?oauth=state_mismatch のときの知らせを書く（3〜5行） */}
```

**🤔 先に考える**: 「state が合わない」と「Keycloak に断られた（failed）」を、画面で分けて知らせるのはなぜでしょう？ **A. 原因が違うので、利用者がやることも違う** / **B. 分けなくてよい**

<details><summary>答え</summary>

**A** です。state が合わないのは「このブラウザで始めていない」ログインです。利用者は「リンクを開いただけなのに？」と気づけます。自分で始めたのに出るなら、`localhost` と `127.0.0.1` を混ぜているなど、別の原因を疑えます。

</details>

すぐ上の `failed` の知らせと同じ形なので、**日本語の説明とヒントだけ**で書きます。

**🎯 書くもの**: `✍️` の行の代わりに、アドレス欄の `oauth` が `state_mismatch` のときだけ、「このブラウザで始めたログインではないため、ログインしませんでした」と `<p>` で出す（3〜5行。prettier が改行の位置を整えます）。

<details><summary>ヒント1: 形</summary>

すぐ上の `{searchParams.get("oauth") === "failed" && ( … )}` の3行を写し、`"failed"` と文を変えます。

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
                 <p>Keycloak でのログインに失敗しました</p>
             )}
-            {/* ✍️ oauth 第3回 穴③: ここに、?oauth=state_mismatch のときの知らせを書く（3〜5行） */}
+            {/* 行きと帰りの番号（state）が合わない = このブラウザが始めたログインではない */}
+            {searchParams.get("oauth") === "state_mismatch" && (
+                <p>
+                    このブラウザで始めたログインではないため、ログインしませんでした
+                </p>
+            )}
             <form onSubmit={handleSubmit}>
```

</details>

**▶️ 確かめる**: 悪い人の住所を開く → 「**このブラウザで始めたログインではないため、ログインしませんでした**」。

**🔎 答えの見つけ方**: 知らせが出ないときは、アドレス欄が `/login?oauth=state_mismatch` になっているか（なっていなければ穴②）。なっているなら、`"state_mismatch"` の綴り。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `searchParams.get("oauth") === "state_mismatch"` | ― | アドレス欄の `?oauth=` の値が `state_mismatch` か | 綴りが穴②と違うと、知らせが出ない |
| `&& ( <p>…</p> )` | 論理積（条件つきの表示） | 左が本当のときだけ、右を画面に出す | ― |

**📖 しくみ**

- **何をしているか**: callback が付けた印（`?oauth=state_mismatch`）を見て、知らせを出します。
- **なぜ必要か**: 止めたことが画面に出ないと、利用者は「ログインが壊れている」と思います。
- **どういう原理で動くか**: callback の 302 でブラウザが `/login?oauth=state_mismatch` を開くと、React の `useSearchParams` がアドレス欄を読み、条件が本当の `<p>` だけを描きます。

---

### 🧪 壊してみる（番号札を役所に預け忘れる）

穴①のつづき（`"state": state,`）の行だけを、`#` でコメントにして保存します。そして、ふつうに「Keycloak でログイン」を押して、kc-hanako でログインします。

**予想**: どうなると思いますか？ **A. ふつうにログインできる** / **B. 自分で始めたのに「このブラウザで始めたログインではない」と出る** / **C. Keycloak がエラーを出す**

<details><summary>結果</summary>

**B** です。Network タブで見ると、こうなっています。

```
行き (1) Location: …/auth?response_type=code&client_id=django-app&redirect_uri=…   ← state が無い
帰り (4) …/callback?session_state=…&iss=…&code=…                                    ← state も無い
→ /login?oauth=state_mismatch
```

控えはセッションにあるのに、役所に預けていないので、帰りに番号札が戻ってきません。`state` は空の文字（`""`）になり、控えと合わないので止まります。**役所は、預かったものしか返しません**。🔬 の表の「無いと、帰りに state が戻ってこない」です。

✅ 検証済み: Keycloak 26.4（state を送らないと、帰りの住所に state が付かず、`?oauth=state_mismatch` に戻された）

確かめたら、`#` を消して元に戻します。

</details>

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、自分で書いたもので、② と同じ動きになることを確かめます。

1. 「Keycloak でログイン」→ kc-hanako → 「**kc-hanako でログイン中（Keycloak）**」
2. `uv run python scripts/oauth_attacker_link.py` の住所を、60秒以内に開く → 「**このブラウザで始めたログインではないため、ログインしませんでした**」。ターミナル2に `→ Keycloak へ POST /token` が出ていない
3. テストと型チェック

```sh
# リポジトリ直下で
uv run pytest tests/test_oauth.py     # → 9 passed
uv run ruff check . && uv run mypy .
cd frontend && npx tsc -b && npm run lint
```

4. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff oauth-03-sample -- accounts/oauth.py frontend/src/pages/Login.tsx
```

---

## 🔍 第2回の図のどこに、何が増えたか

| 歩 | 第2回 | **第3回** |
| --- | --- | --- |
| (1) `/login` | 役所へ送り出すだけ | 番号札を作ってセッションに控え、役所に預ける（穴①） |
| (2)(3) Keycloak | ― | 番号札を預かり、帰りにそのまま返す（役所は中身を見ない） |
| (4) `/callback` | すぐ code を引き換えに行く | **先に**控えと比べる。違えば code に手を付けない（穴②） |

> ⚠️ **まだ残っている危ないところ**
> - **code そのものを盗まれたら**: 今の守りは、アプリの合言葉（クライアントシークレット）だけです。合言葉を持てない画面だけのアプリ（スマホのアプリ・React だけのアプリ）では、code を盗まれると引き換えられてしまいます → **第4回**（PKCE）
> - **`username` で User を結びつけている** → **第6回**（`sub` で結びつける）

---

## ✏️ 自分で地図を描く

今回は、**箱の数だけ**示した地図です。各 `＿＿＿` に「何を・なぜ」を一言ずつ書き込みます。図のページの ③ を見ながらでかまいません。

```
(1) /login        : ＿＿＿＿＿＿＿＿＿＿＿＿（なぜ: ＿＿＿＿＿＿＿＿）
(2)(3) Keycloak   : ＿＿＿＿＿＿＿＿＿＿＿＿
(4) /callback     : ＿＿＿＿＿＿＿＿＿＿＿＿（なぜ先に: ＿＿＿＿＿＿＿＿）
攻撃のとき (4) で : ＿＿＿＿＿＿＿＿＿＿＿＿（なぜ合わない: ＿＿＿＿＿＿＿＿）
```

<details><summary>答え合わせ</summary>

1. 番号札（state）を作ってセッションに控え、役所に預ける（なぜ: 帰りに比べる相手を残すため）
2. 番号札を預かり、帰りの住所にそのまま付けて返す
3. 控えを取り出して消し、帰りの番号札と比べる（なぜ先に: 悪い人の code に手を付けないため）
4. 番号札が合わず止まる（なぜ合わない: 悪い人の番号札は、悪い人のセッションに控えられていて、あなたのセッションには無いから）

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: 悪い人がするのは「あなたのアカウントを乗っ取る」ことだと思っていたけど、実は「あなたを悪い人のアカウントでログインさせる」攻撃もあった。

## ✅ できるようになったこと

- [ ] ログイン CSRF で、だれが、だれの code を、だれのブラウザに開かせるのかを、図の ② で説明できる
- [ ] state を「セッション」に控える理由（ブラウザごとに別の控えになる）を説明できる
- [ ] state を役所に預け忘れたら、自分のログインも止まることを予想できる

## ⏭️ 次の問い（第4回）

今日の守りは「**ほかの人が始めたログインの続き**を、あなたに開かせる」攻撃を止めました。

では、逆の場面はどうでしょう。**あなたが**始めたログインの帰り（`…/callback?code=あなたの code&state=…`）を、だれかが途中で**盗み見た**とします（ブラウザの履歴・アドレス欄をのぞく・悪い拡張機能など）。今のお店は、アプリの合言葉（クライアントシークレット）を持っているので、盗んだ人は code を引き換えられません。でも、**合言葉を安全に持てないアプリ**（React だけで動く画面・スマホのアプリ）だったら、どうやって「code を引き換えに来たのは、ログインを始めた本人か」を確かめればいいでしょう？ 第4回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | `docker compose ps` で `db` と `keycloak` が `running` か。スクリプトが `Keycloak のログイン画面が読めなかった` と言うなら、Keycloak を作り直してから20秒待つ |
| **Q2. 何て言ってる？** | 自分のログインでも `?oauth=state_mismatch` になるなら: (a) Network タブの (1) の `Location` に `state=` があるか（無ければ穴①のつづき）(b) (4) の Request Headers に `Cookie: sessionid` があるか（無ければ、`localhost` と `127.0.0.1` を混ぜていないか）。`?oauth=failed` なら、ターミナル2の `Keycloak に断られた: …`（`Code not valid` なら、60秒たったか使用済み） |
| **Q3. 呼んだら返事は来る？** | 悪い人の住所を開いて `kc-taro でログイン中` と出るなら、穴②が無いか、`try` より後ろにある。テストなら `uv run pytest tests/test_oauth.py` の `E` の行 |

❓ 分からない言葉があれば `?: <言葉>` と送ってください。そこだけ説明して、`docs/_glossary.md` に追記します。
