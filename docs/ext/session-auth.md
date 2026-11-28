# MX: session-auth — セッション認証

**前提**: `basic-auth`（`/api/auth/me-basic` ができている）。✅ 済み
**新しく必要なもの**: なし（Django 標準の `django.contrib.sessions` と、Ninja の `django_auth` を使う）
**ステップ**: 3つ

| ステップ | 問い |
| --- | --- |
| session-auth-1 | 合言葉を見せるのは最初の1回だけにして、あとは窓口に覚えておいてもらうには？ |
| session-auth-2 | ログアウトすると、何が消える？ JWT とどうちがう？ |
| session-auth-3 | Cookie はブラウザが勝手に送る。ほかのサイトから悪用されたら？（CSRF） |

---

## session-auth-1: 窓口に覚えておいてもらう

**❓ この回の問い**: basic-auth-2 で、Basic 認証は毎回合言葉を送るので、ばれやすく、毎回重い（約95 ms）と分かった。
→ **合言葉を見せるのは最初の1回だけにして、2回目からは窓口に「さっきの人だ」と覚えておいてもらうには？**

**作るもの**: (1) ログインすると Cookie を渡す API（`POST /api/auth/session/login`） (2) その Cookie だけで、自分のプロフィールが返る API（`GET /api/auth/me-session`）
**重要度**: 🔴 毎日使う — ブラウザで使う Web アプリのログインは、ほとんどこの形。Django の管理画面もこれで動いている
**前ステップとの接続**: `/me`（JWT）・`/me-basic`（Basic）の横に、セッション版を足す。どれも残す

> 🧒 **かみくだくと**: **セッション認証**は、最初の1回だけ合言葉を見せる入り方。窓口は「この人はログイン済み」という**控え**を台帳（`django_session`）に書き、本人には**控えの番号**だけを渡す。2回目からは番号を見せるだけでよい。

### 準備（毎回）

basic-auth と同じ（Docker Desktop → `docker compose up -d` → `uv run python manage.py runserver`）。試す人は `basic-taro` を使う。

### 🔁 前回の思い出し

2-6 のおわりに、セッション認証と JWT を表で比べた。セッション認証では、サーバーは「だれがログイン中か」をどこに覚えていた？（「分からない」でよい）

<details><summary>答え</summary>

`django_session` という台帳（テーブル）に1行書いて覚える。本人には Cookie の `sessionid` を渡す。JWT は、サーバーは何も覚えない（行は増えない）。
今日は、この表のとおりになるかを自分の手で確かめます。

</details>

### 🧭 全体の中のいま

```
curl → 【ミドルウェア（Cookie を見て本人を入れる）】→ 案内表 → Ninja → 【認証係 django_auth】→ ビュー → ORM → 【MySQL django_session】
```

basic-auth では、ミドルウェアは `request.user` に名無しさんを入れていました。今日は、**ミドルウェアが Cookie を見て、本人を入れる**ようになります。

🖼️ `docs/visual/django-inside.html` で「session-auth-1」を押す。「▶ Cookie ありで呼ぶ」を流して、どこで本人が分かるかを見る。

### 🗺️ 今日の地図

```
① ログインの窓口を作る      accounts/api.py   合言葉が合えば auth.login() → 控えを書き、番号を渡す
② セッション版の窓口を作る  accounts/api.py   auth=django_auth を付ける
③ 番号の行き来を見る        コマンドだけ       Set-Cookie → Cookie → django_session の1行
```

### 🛠️ 先に自分で決める

2回目から「さっきの人だ」と分かってもらうには、何を渡す？ 1つ選んで、理由を一言。

- **A**: 本人に、署名付きの身分証を持たせる。窓口は何も覚えない
- **B**: 窓口が控えを持つ。本人には控えの番号だけ渡す
- **C**: やっぱり毎回、合言葉を見せる

<details><summary>考え方</summary>

**A は JWT**（2-6 で作った）、**C は Basic**（前回まで）。今日作るのは **B のセッション認証**です。

A と B のちがいは「**覚えているのはだれか**」です。A は本人が持ち歩く。B は窓口が覚えている。この1つのちがいが、次の session-auth-2（ログアウト）で大きな差になります。

</details>

### session-auth-1-0. このステップの初出

**Django / Ninja**: `auth.login()`（控えを書いて番号を渡す） / `django_auth`（Ninja のセッション認証の係）
**道具**: `curl -c`（Cookie をしまう）・`curl -b`（Cookie を送る）

---

### チャンク①: ログインの窓口を作る（`accounts/api.py`）

> ⚠️ 書いている途中で保存すると、runserver が途中の状態を読んで止まることがあります。止まったら、直して保存し直す。それでも動かなければ、runserver を起動し直す。

**🤔 先に考える**: JWT の `login`（2-6）は、合言葉が合ったら身分証を作って返した。セッション版は、合言葉が合ったら何をすればよい？
A: 身分証を作って返す　B: 窓口が控えを書いて、番号を渡す　（🛠️ を思い出す。「分からない」でよい）

<details><summary>答え</summary>

**B**。Django では、`auth.login(request, user)` の1行がそれをやります。控えを `django_session` に書き、番号を Cookie にして返事に付けます。

</details>

**🎯 書くもの**: JWT の `login` 関数とほぼ同じ窓口 `session_login` を、`get_my_profile_basic` のすぐ下に足す。合言葉を照らし合わせる3行は同じ。最後だけちがう: 身分証を作る代わりに `auth.login(request, user)` を呼び、`user` を返す。

**✍️ 自分で書く**（穴うめ。上の3行は、JWT の `login` 関数からそのまま写してよい）

ファイルの一番上、`from django.contrib.auth import authenticate` のすぐ上に1行（basic-auth-1 の `auth.py` と同じ1行）:

```python
from django.contrib import ___
```

`get_my_profile_basic` のすぐ下（`@router.patch("/me"` の上）に:

```python
@router.post("/session/login", response={200: UserOut, 401: ErrorOut})
def session_login(request: HttpRequest, payload: LoginIn):
    user = authenticate(request, username=payload.username, password=payload.password)
    if user is None:
        return Status(401, {"detail": "ユーザー名かパスワードが違います"})
    auth.___(request, ___)
    return ___
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| 1つ目 | `accounts/auth.py` の1行目 |
| 2つ目・3つ目 | 🤔 の答え（`auth.login(request, user)`） |
| 4つ目 | 返すのは、ログインした人（`response` の `200: UserOut` が、id と username を返す形） |

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
+from django.contrib import auth
 from django.contrib.auth import authenticate
 from django.db import transaction
 from django.http import HttpRequest
```

```diff
 def get_my_profile_basic(request: HttpRequest):
     return get_object_or_404(Profile, user_id=request.user.id)


+@router.post("/session/login", response={200: UserOut, 401: ErrorOut})
+def session_login(request: HttpRequest, payload: LoginIn):
+    user = authenticate(request, username=payload.username, password=payload.password)
+    if user is None:
+        return Status(401, {"detail": "ユーザー名かパスワードが違います"})
+    auth.login(request, user)
+    return user
+
+
 @router.patch("/me", response=ProfileOut, auth=JWTAuth())
 def update_my_profile(request: HttpRequest, payload: ProfileIn):
```

</details>

> 🐍 **Python注**: このファイルには、JWT 用の関数 `login` がもうある。`from django.contrib.auth import login` と書くと、名前がぶつかって下の関数に上書きされる。だから `auth.login` と、箱の名前を付けて呼ぶ。

**▶️ 確かめる**: 正しい合言葉と、まちがった合言葉で1回ずつ。

```bash
B=localhost:8000/api/auth
curl -s -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -w ' %{http_code}\n'
curl -s -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "x"}' -w ' %{http_code}\n'
```

```
{"id": 2, "username": "basic-taro"} 200
{"detail": "ユーザー名かパスワードが違います"} 401
```

✅ 検証済み: Python 3.14.3 / Django 5.2.17 / django-ninja 1.7.1（DB は SQLite で確認。`id` の数字は、ちがってよい）

2行目の `ユ...` は、日本語の「ユーザー名かパスワードが違います」を、文字の番号で書いたものです。こわれてはいません。

**🔎 答えの見つけ方**: ログインで何が起きたかは、runserver のターミナルの SQL を見る。`INSERT INTO django_session` が出ていれば、控えが書かれた。

**🔬 1行ずつ分解**（新しく出た行だけ。ほかは 2-6 の `login` と同じ）

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `from django.contrib import auth` | 認証の部品の箱 | `auth.login` を呼ぶために、箱ごと読む | 消すと、ログインを呼ぶたびに 500（`NameError: name 'auth' is not defined`） |
| `auth.login(request, user)` | `django.contrib.auth.login()` | 控えを `django_session` に書き、番号（`sessionid`）を返事の Cookie に付ける | 消すと、200 は返るが番号が届かない（③の 🧪） |
| `return user` | 戻り値 | ログインした人を返す。`UserOut` の形（id・username）になる | — |

**📖 しくみ**
- **何をしているか**: 合言葉が合ったら、窓口が「この人はログイン済み」と控えを書いた
- **なぜ必要か**: 控えがあれば、2回目からは合言葉を見なくても、番号を見るだけで本人と分かる
- **どういう原理で動くか**: `auth.login()` が呼ばれる → Django が新しい番号（ランダムな32文字）を作る → `django_session` に「番号・中身（だれか）・期限」の1行を書く → 返事に `Set-Cookie: sessionid=番号` を付ける

> 📇 **`login()`** — 正式名称: **`django.contrib.auth.login(request, user)`**
> かみくだくと: 「この人をログイン済みにして」と Django に頼む命令。控えを書いて、番号を渡す。
> 似た言葉との違い: `authenticate()` = 合言葉が合うか確かめるだけ（何も覚えない）。`login()` = 確かめたあとで、覚えてもらう。
> この教材では: `session_login` の中。JWT の `login` 関数（窓口の名前）とは別物

---

### チャンク②: セッション版の窓口を作る（`accounts/api.py`）

**🤔 先に考える**: basic-auth-1 では、ミドルウェアが `request.user` に名無しさんを入れていたので、係が本人を書き込む必要があった。セッション版の係も、本人を書き込む必要がある？
A: ある　B: ない　（理由を一言。「分からない」でよい）

<details><summary>答え</summary>

**B（ない）**。名無しさんになったのは「Cookie（セッション）が無いから」でした（basic-auth-1 の ② の 📖）。今回は Cookie があるので、**ミドルウェアが最初から本人を入れてくれます**。Ninja の係 `django_auth` は、それを確かめるだけです。

</details>

**🎯 書くもの**: `/me-basic` とそっくりな窓口 `/me-session` を、`session_login` のすぐ下に足す。ちがうのは2つだけ: 住所が `/me-session`、係が `django_auth`（`()` は付けない。もう作ってある係だから）。係は `ninja.security` から読み込む。

**✍️ 自分で書く**（`/me` の形の窓口は3回目なので、日本語だけで書く。止まったらヒントを開ける）

<details><summary>ヒント1: 使う部品の名前</summary>

- 読み込み: `from ninja.security import django_auth`（`from ninja_jwt.authentication import JWTAuth` のすぐ上）
- 窓口: `/me-basic` の3行を写して、住所・関数名・`auth=` を変える。関数名は `get_my_profile_session`

</details>

<details><summary>ヒント2: 骨組み</summary>

```python
@router.get("/me-session", response=ProfileOut, auth=___)
def get_my_profile_session(request: HttpRequest):
    return get_object_or_404(Profile, user_id=request.user.id)
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from ninja import Field, Router, Schema, Status  # Field を追加
+from ninja.security import django_auth
 from ninja_jwt.authentication import JWTAuth  # 追加
 from ninja_jwt.exceptions import TokenError
```

```diff
     auth.login(request, user)
     return user


+@router.get("/me-session", response=ProfileOut, auth=django_auth)
+def get_my_profile_session(request: HttpRequest):
+    return get_object_or_404(Profile, user_id=request.user.id)
+
+
 @router.patch("/me", response=ProfileOut, auth=JWTAuth())
```

</details>

**▶️ 確かめる**: Cookie を付けずに呼ぶ。

```bash
curl -s $B/me-session -w ' %{http_code}\n'
```

```
{"detail": "Unauthorized"} 401
```

✅ 検証済み

番号（Cookie）を見せていないので、401 です。番号を付けて呼ぶのは ③ でやります。

**🔎 答えの見つけ方**: `django_auth` の中身は `.venv/lib/python3.14/site-packages/ninja/security/session.py` の `class SessionAuth`。`request.user.is_authenticated` を見ているだけの、とても短い係です。

**🔬 1行ずつ分解**（新しく出た部品だけ）

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `from ninja.security import django_auth` | Ninja のセッション認証の係 | もう作ってある係（`SessionAuth()`）を読む | 消すと、起動の時点で `NameError` |
| `auth=django_auth` | 認証クラス（authentication class） | この窓口に、セッションの係を付ける。`BasicAuth()` とちがい `()` は付けない（もう作ってある実物だから） | 消すと、だれでも呼べてしまう |

**📖 しくみ**
- **何をしているか**: Cookie の番号で本人と分かったら通す窓口を作った
- **なぜ係のコードを書かなくてよいか**: 番号から本人を探す仕事は、Django のミドルウェアがもうやっている。係は「本人が分かったか」を見るだけ
- **どういう原理で動くか**: リクエストが来る → `SessionMiddleware` が Cookie の `sessionid` を読む → `AuthenticationMiddleware` が、その番号の控えから本人を探して `request.user` に入れる → Ninja が `django_auth` を呼ぶ → 係は `request.user.is_authenticated`（ログイン済みか）を見る → 本人なら通す、名無しさんなら 401

> 📇 **`django_auth`** — 正式名称: **`ninja.security.django_auth`**（`SessionAuth` クラスの実物）
> かみくだくと: 「ミドルウェアが本人を見つけてくれたか」を確かめるだけの係。
> 似た言葉との違い: `BasicAuth()` = 自分で合言葉を照らし合わせる係。`JWTAuth()` = 身分証の署名を確かめる係。`django_auth` = 照らし合わせはミドルウェアに任せる係。
> この教材では: `/api/auth/me-session` の `auth=`

---

### チャンク③: 番号の行き来を見る（コマンドだけ）

**🤔 先に考える**: ログインの返事に付いてくる番号（Cookie）を、curl にしまっておいて、次の呼び出しで見せる。`/me-session` の返事は何になる？ 1回にかかる時間は、Basic 版（約95 ms）と比べてどう？
（「分からない」でよい。答えは ▶️ で）

**🎯 書くもの**: (1) `-i` で、ログインの返事の見出し（ヘッダー）を見る (2) `-c` で番号をファイルにしまってログイン (3) `-b` でその番号を見せて `/me-session` を呼ぶ (4) 台帳の控えをのぞく

**🔬 1行ずつ分解**（初めて出る道具なので、打つ前に読む）

| 部品 | 読み方（正式名称） | 意味 |
| --- | --- | --- |
| `curl -i` | curl の `--include` | 返事の見出し（ヘッダー）も一緒に見せる |
| `curl -c ファイル` | curl の `--cookie-jar` | 返事で受け取った Cookie を、ファイルにしまう |
| `curl -b ファイル` | curl の `--cookie` | ファイルにしまった Cookie を、リクエストに付けて送る |

**✍️ 自分で書く**（1回目なので、見ながら手で打つ）

```bash
curl -s -i -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}'
```

`Set-Cookie` の行だけを見ます（長いので一部を省略）。

```
Set-Cookie:  csrftoken=agqE4dun...; expires=...; Max-Age=31449600; Path=/; SameSite=Lax
Set-Cookie:  sessionid=rltakyh7efdt1cjlh2dbbfkaw016cyhe; expires=Sat, 12 Dec 2026 01:48:49 GMT; HttpOnly; Max-Age=1209600; Path=/; SameSite=Lax
```

`sessionid=` の後ろが**控えの番号**です。`csrftoken` は session-auth-3 で使います。今は気にしなくてよい。

次に、番号をファイルにしまってログインし、その番号で呼びます。

```bash
C=/tmp/session-taro.txt
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -w ' %{http_code}\n'
curl -s -b $C $B/me-session -w ' %{http_code}\n'
curl -s -b $C $B/me-session -w ' %{http_code}\n'
```

**▶️ 確かめる**

```
{"id": 2, "username": "basic-taro"} 200
{"user_id": 2, "bio": ""} 200
{"user_id": 2, "bio": ""} 200
```

runserver のターミナル:

```
POST /api/auth/session/login -> 200 (95.5 ms)
GET /api/auth/me-session -> 200 (1.3 ms)
GET /api/auth/me-session -> 200 (1.2 ms)
```

✅ 検証済み（DB は SQLite で確認。数字はちがってよい。**差の大きさ**を見る）

**合言葉を送ったのはログインの1回だけ**です。2回目からは番号だけで入れて、しかも Basic 版の約100分の1の時間でした。

最後に、台帳の控えをのぞきます。

```bash
uv run python manage.py shell -c "
from django.contrib.sessions.models import Session
for s in Session.objects.all(): print(s.session_key[:8], s.get_decoded())"
```

```
pezs9lvc {'_auth_user_id': '2', '_auth_user_backend': 'django.contrib.auth.backends.ModelBackend', '_auth_user_hash': '78f3fbfb...'}
rltakyh7 {'_auth_user_id': '2', '_auth_user_backend': 'django.contrib.auth.backends.ModelBackend', '_auth_user_hash': '78f3fbfb...'}
```

✅ 検証済み（最初の行に `20 objects imported automatically` などが出てもよい）

ログインを2回したので、控えも2行あります。`_auth_user_id: '2'` が「この番号は 2 番の人」という中身です。

**🔎 答えの見つけ方**: 「どんな Cookie を送ったか」は `curl -v` の `> Cookie:` の行。「サーバーが何を覚えているか」は、上の `Session.objects.all()`。

**📖 しくみ**
- **何をしているか**: 番号を受け取り、しまい、見せた。サーバーの台帳には、番号ごとの控えが残っている
- **なぜ速いか**: 2回目からは、合言葉のハッシュ（100万回の計算）をしない。SQL を3本引くだけ（控え → 本人 → プロフィール）
- **どういう原理で動くか**: ログインの返事の `Set-Cookie` で、番号が届く → ブラウザ（今回は `-c` のファイル）がしまう → 次から同じサイトへのリクエストに `Cookie: sessionid=番号` が付く → サーバーは番号で `django_session` を引き、`_auth_user_id` から本人を探す

> 📇 **Cookie** — 正式名称: **HTTP Cookie**（`Set-Cookie` ヘッダーで渡し、`Cookie` ヘッダーで返ってくる）
> かみくだくと: サーバーが「次から、これを付けてきて」と渡す小さなメモ。ブラウザがしまっておき、同じサイトに行くたびに**自動で**付けて送る。
> 似た言葉との違い: `Authorization` ヘッダー = 送る側が毎回、自分で付ける。Cookie = 一度もらえば、ブラウザが勝手に付ける。
> この教材では: `sessionid`（控えの番号）と `csrftoken`（session-auth-3 で使う）

**🧪 壊してみる**: ① の `auth.login(request, user)` の1行を消して保存する。ログインは何番が返る？ そのあと `/me-session` は？ 予想してから打つ。

```bash
C2=/tmp/session-taro2.txt
curl -s -i -c $C2 -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}'
curl -s -b $C2 $B/me-session -w ' %{http_code}\n'
```

```
HTTP/1.1 200 OK
...
{"id": 2, "username": "basic-taro"}
{"detail": "Unauthorized"} 401
```

✅ 検証済み

**読み方**: ログインは 200 なのに、`Set-Cookie: sessionid=` の行がありません。合言葉は合っていた（`authenticate()` は通った）のに、控えを書いていないので番号が届かない。だから次は 401 です（① の分解表の `auth.login` の行）。**確かめたら、`auth.login(request, user)` を戻す。**

---

### session-auth-1-9. 終わり

**✏️ 自分で地図を描く**（箱の数だけ）。3つの箱に「何を・なぜ」を一言ずつ書く。

```
① ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
② ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
③ ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
```

<details><summary>答え合わせ</summary>

```
① ログインの窓口       何を: 合言葉が合えば auth.login() で控えを書く   なぜ: 2回目から合言葉を見ないため
② セッション版の窓口   何を: auth=django_auth を付ける                  なぜ: 本人探しはミドルウェアがやるので、確かめるだけでよい
③ 番号の行き来を見た   何を: Set-Cookie → Cookie → django_session        なぜ: 窓口が覚えていることを、目で確かめるため
```

</details>

**📝 ひとこと**: 「〜だと思っていたけど、実は〜」を1行。`docs/notes.md` に貯める。
（例: 「ログインは合言葉を確かめることだと思っていたけど、実は確かめたあとに『覚えてもらう』のが本体だった」）

**✅ できるようになったこと**
- [ ] `authenticate()` と `login()` のちがいを説明できる
- [ ] Set-Cookie で番号が届き、次から Cookie で送られる流れを説明できる
- [ ] セッション認証が Basic より速い理由を言える（合言葉の計算はログインの1回だけ）

**⏭️ 次の問い**: 窓口は控えを持っている。では、**ログアウトしたら控えはどうなる？** JWT はログアウトしても、渡した身分証が5分間使えた。セッションは？

---
🩺 詰まったら: Q1 動いてる？ / Q2 何て言ってる？ / Q3 呼んだら返事は来る？ のどれから聞く？
❓ 分からない言葉があれば `?: <言葉>` と送ってください。そこだけ説明して、`docs/_glossary.md` に追記します。
▶ **次**: `MX: session-auth 2` — ログアウトすると、何が消える？

---

## session-auth-2: ログアウトすると、何が消える？

**❓ この回の問い**: session-auth-1 で、窓口は控え（`django_session` の1行）を持ち、本人には番号だけを渡した。
→ **ログアウトしたら、控えはどうなる？ 番号を盗まれていたら？ JWT とはどうちがう？**

**作るもの**: ログアウトの API（`POST /api/auth/session/logout`）
**重要度**: 🔴 毎日使う — 「ログアウト」「ほかの端末からログアウト」「合言葉を変えたら全部ログアウト」は、どのサービスにもある
**前ステップとの接続**: session-auth-1 の `session_login` と `/me-session` の横に1つ足す

> 🧒 **かみくだくと**: **ログアウト**は、窓口が控えを**破って捨てる**こと。番号を持っていても、照らし合わせる控えが無いので、もう入れない。

### 準備（毎回）

session-auth-1 と同じ。

### 🔁 前回の思い出し

session-auth-1 で、`/me-session` を呼ぶたびに、サーバーは最初にどの台帳を引いていた？（「分からない」でよい）

<details><summary>答え</summary>

`django_session`。番号で控えを探し、中の `_auth_user_id` から本人を見つけていました。
**毎回、台帳を引いている**。これが今日の答えの種になります。

</details>

### 🧭 全体の中のいま

```
curl → 【ミドルウェア（控えを引く）】→ 案内表 → Ninja → ビュー（auth.logout）→ ORM → 【MySQL django_session（1行消える）】
```

🖼️ `docs/visual/django-inside.html` で「session-auth-2」を押す。「▶ 古い番号で呼ぶ」を流して、どこで止まるかを見る。

### 🗺️ 今日の地図

```
① ログアウトの窓口を作る   accounts/api.py   auth.logout() → 控えを消す
② 古い番号で呼んでみる     コマンドだけ       ログアウト前にコピーした番号 → 401
③ 合言葉を変えてみる       コマンドだけ       セッションは 401、JWT は 200 のまま
```

### 🛠️ 先に自分で決める

だれかがあなたの番号（`sessionid`）をこっそりコピーしていた。あなたがログアウトしたあと、その人がコピーした番号で呼んだら？

- **A**: 入れる（番号は本物だから）
- **B**: 入れない
- **C**: 5分だけ入れる

<details><summary>考え方</summary>

番号そのものには何も書いていない（ただのランダムな32文字）。本物かどうかは、**窓口の控えと照らし合わせて**初めて分かります。控えを捨てれば、どの番号もただの文字です。だから **B**。

**C は JWT** です。身分証そのものに署名と期限が書いてあるので、窓口は控えを持っていません。捨てる控えが無いので、期限（5分）まで使えてしまいます。② と ③ で、両方を確かめます。

</details>

### session-auth-2-0. このステップの初出

**Django**: `auth.logout()`（控えを消す）
**Ninja**: `response={204: None}`（「中身なしで成功」と返す）

---

### チャンク①: ログアウトの窓口を作る（`accounts/api.py`）

**🤔 先に考える**: ログアウトの窓口に、`auth=django_auth`（ログイン済みの人だけ通す係）は付ける？ 付けない？
（「付ける」と思った人は、その予想を覚えておく。🧪 で確かめます）

<details><summary>答え</summary>

**今回は付けない**。付けると、今の段階では 403 で止まります（🧪 で見ます）。理由は session-auth-3 の話です。
付けなくても困りません。`auth.logout()` は、ログインしていない人に呼んでも何もせず終わるだけです。

</details>

**🎯 書くもの**: `get_my_profile_session` のすぐ下に、ログアウトの窓口 `session_logout` を足す。住所は `/session/logout`（POST）。中身は2行: `auth.logout(request)` を呼び、`Status(204, None)`（中身なしで成功）を返す。`response` は `{204: None}`。

**✍️ 自分で書く**（窓口の形は4回目、`auth.login` の兄弟なので、日本語だけで書く。止まったらヒントを開ける）

<details><summary>ヒント1: 使う部品の名前</summary>

- 飾り: `@router.post("/session/logout", response={204: None})`
- 関数名: `session_logout`。引数は `request: HttpRequest` だけ（送られてくる中身が無い）
- 中身: `auth.logout(request)` → `return Status(204, None)`。`Status` は 401 のときに使ったもの

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 def get_my_profile_session(request: HttpRequest):
     return get_object_or_404(Profile, user_id=request.user.id)


+@router.post("/session/logout", response={204: None})
+def session_logout(request: HttpRequest):
+    auth.logout(request)
+    return Status(204, None)
+
+
 @router.patch("/me", response=ProfileOut, auth=JWTAuth())
 def update_my_profile(request: HttpRequest, payload: ProfileIn):
```

</details>

**▶️ 確かめる**: ログイン → 呼べる → ログアウト → もう呼べない。

```bash
B=localhost:8000/api/auth
C=/tmp/session-taro.txt
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -w ' %{http_code}\n'
curl -s -b $C $B/me-session -w ' %{http_code}\n'
curl -s -i -b $C -c $C -X POST $B/session/logout
curl -s -b $C $B/me-session -w ' %{http_code}\n'
```

```
{"id": 2, "username": "basic-taro"} 200
{"user_id": 2, "bio": ""} 200
HTTP/1.1 204 No Content
...
Set-Cookie:  sessionid=""; expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; Path=/; SameSite=Lax
...
{"detail": "Unauthorized"} 401
```

✅ 検証済み: Python 3.14.3 / Django 5.2.17 / django-ninja 1.7.1（DB は SQLite で確認）

ログアウトの返事は `Set-Cookie: sessionid=""` で、期限が **1970年**（とっくに過ぎた日）です。「その番号は捨ててね」というお願いです。`-c $C` を付けたので、curl はファイルから `sessionid` を消しました。

**🔎 答えの見つけ方**: runserver のターミナルの SQL に `DELETE FROM "django_session"` が出ていれば、控えが消えた。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `response={204: None}` | 204 No Content | 「うまくいった。返す中身は無い」 | `{200: ...}` にすると、何か中身を返す形を決める必要がある |
| `auth.logout(request)` | `django.contrib.auth.logout()` | 控えを `django_session` から消し、`request.user` を名無しさんに戻し、返事で Cookie を捨てさせる | 消すと、204 は返るが控えが残り、番号がまだ使える |
| `return Status(204, None)` | 戻り値 | 204 と「中身なし」を返す | — |

**📖 しくみ**
- **何をしているか**: 窓口が控えを捨て、本人にも「番号を捨てて」と頼んだ
- **なぜ2つやるか**: 本人の番号を消すだけでは、コピーされた番号が残る。**本当に効くのは控えを消すほう**（② で確かめる）
- **どういう原理で動くか**: `auth.logout()` → セッションの `flush()` → `DELETE FROM django_session`（その番号の1行）→ 返事に、期限切れの `Set-Cookie: sessionid=""`

> 📇 **`logout()`** — 正式名称: **`django.contrib.auth.logout(request)`**
> かみくだくと: 「この人をログアウトさせて」と頼む命令。控えを消し、番号を捨てさせる。
> 似た言葉との違い: `login()` = 控えを書く。`logout()` = 控えを消す。
> この教材では: `session_logout` の中

---

### チャンク②: 古い番号で呼んでみる（コマンドだけ）

**🤔 先に考える**: ログアウトの**前に**、番号のファイルをコピーしておく（盗まれた番号のつもり）。ログアウトのあと、コピーで呼んだら？（🛠️ の予想と同じでよい）

**🎯 書くもの**: (1) ログイン (2) 番号のファイルを `cp` でコピー (3) ログアウト (4) コピーで `/me-session` (5) 控えの数を数える

**✍️ 自分で書く**（`cp` 以外は ① と同じ形なので、穴うめ）

```bash
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -w ' %{http_code}\n'
cp $C /tmp/session-stolen.txt
curl -s -b $C -c $C -X POST $B/session/___ -w ' %{http_code}\n'
curl -s -b /tmp/session-___.txt $B/me-session -w ' %{http_code}\n'
uv run python manage.py shell -c "
from django.contrib.sessions.models import Session; print(Session.objects.count())"
```

<details><summary>答え</summary>

`logout` と `stolen`。

</details>

**▶️ 確かめる**

```
{"id": 2, "username": "basic-taro"} 200
 204
{"detail": "Unauthorized"} 401
0
```

✅ 検証済み（最後の数は、ちがってよい。session-auth-1 の控えが残っていれば、その分だけ多い。**ログアウトの前より1つ減った**ことを見る）

コピーした番号は、文字としては本物と同じです。それでも 401。**照らし合わせる控えが、もう無い**からです。

**🔎 答えの見つけ方**: 「番号は残っているのに入れない」ときは、番号ではなく**台帳**を見る（`Session.objects.count()` や、SQL の `django_session`）。

**📖 しくみ**
- **何をしているか**: 盗まれた番号でも、ログアウトすれば使えなくなることを確かめた
- **なぜそうなるか**: セッション認証では、「本物かどうか」を決めるのは**窓口の控え**。番号はただの引き出しの番号
- **JWT とのちがい**: JWT の身分証は、それだけで本物と分かる（署名つき）。窓口は控えを持たないので、**捨てる控えが無い**。渡した身分証は期限まで止められない

---

### チャンク③: 合言葉を変えてみる（コマンドだけ）

**🤔 先に考える**: basic-auth-2 で、合言葉を変えても、前にもらった JWT の身分証は 200 のままだった。セッションの番号は、合言葉を変えたらどうなる？
A: 200 のまま　B: 401 になる　（「分からない」でよい）

**🎯 書くもの**: (1) セッションでログイン、JWT でもログイン (2) 両方で呼ぶ (3) shell で合言葉を変える (4) もう一度両方で呼ぶ (5) 合言葉を戻す

**✍️ 自分で書く**（2-6 で使った `ACCESS=$(...)` と、shell の形を写す）

```bash
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -o /dev/null
ACCESS=$(curl -s -X POST $B/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' \
  | uv run python -c "import json, sys; print(json.load(sys.stdin)['access'])")
curl -s -b $C $B/me-session -w ' %{http_code}\n'
curl -s $B/me -H "Authorization: Bearer $ACCESS" -w ' %{http_code}\n'

uv run python manage.py shell -c "
from accounts.models import User
u = User.objects.get(username='basic-taro'); u.set_password('newpass999'); u.save()"

curl -s -b $C $B/me-session -w ' %{http_code}\n'
curl -s $B/me -H "Authorization: Bearer $ACCESS" -w ' %{http_code}\n'
```

**▶️ 確かめる**

```
{"user_id": 2, "bio": ""} 200
{"user_id": 2, "bio": ""} 200
{"detail": "Unauthorized"} 401
{"user_id": 2, "bio": ""} 200
```

✅ 検証済み（JWT の行は、ログインから5分以内に打つこと。5分過ぎると、期限切れで 401 になる）

合言葉を変えたら、**セッションは 401、JWT は 200 のまま**。

**確かめたら、合言葉を戻す**（ほかの回で `pass12345` を使うため）:

```bash
uv run python manage.py shell -c "
from accounts.models import User
u = User.objects.get(username='basic-taro'); u.set_password('pass12345'); u.save()"
```

**🔎 答えの見つけ方**: session-auth-1 でのぞいた控えの中身に、`_auth_user_hash` があった。これが答えの場所です。

**📖 しくみ**
- **何をしているか**: 合言葉を変えると、それまでのセッションが全部使えなくなることを確かめた
- **なぜ必要か**: 「合言葉が漏れたかも」と思って変えたのに、盗まれた番号で入られ続けたら意味がない
- **どういう原理で動くか**: ログインのとき、控えに `_auth_user_hash`（合言葉のハッシュから作った**しるし**）を書いておく → 毎回、ミドルウェアが「控えのしるし」と「今の合言葉から作ったしるし」を比べる → 合言葉が変わるとしるしが合わない → 名無しさん扱い → 401
- **JWT は**: 身分証には合言葉のしるしが入っていない。だから署名と期限が正しければ通ってしまう（basic-auth-2 で見たとおり）

**🧪 壊してみる**: ① の 🤔 で「付ける」と思った人へ。ログアウトの飾りに `auth=django_auth` を足して保存する。

```python
@router.post("/session/logout", response={204: None}, auth=django_auth)
```

ログインしてからログアウトを呼ぶ。204 になる？ 予想してから打つ。

```bash
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -o /dev/null
curl -s -b $C -c $C -X POST $B/session/logout -w ' %{http_code}\n'
curl -s -b $C $B/me-session -w ' %{http_code}\n'
```

```
{"detail": "CSRF check Failed"} 403
{"user_id": 2, "bio": ""} 200
```

runserver のターミナル:

```
Forbidden (CSRF token missing.): /api/auth/session/logout
POST /api/auth/session/logout -> 403 (3.4 ms)
```

✅ 検証済み

**読み方**: ログイン済みなのに 403。しかも、ログアウトできていない（次の呼び出しが 200）。`CSRF token missing`（CSRF の札が無い）と言っています。
`django_auth` は、GET では何も言わなかったのに、POST では「札を見せて」と言ってきました。なぜ POST だけ？ これが次の回の問いです。**確かめたら、`auth=django_auth` を消して戻す。**

---

### session-auth-2-9. 終わり

**✏️ 自分で地図を描く**（箱の数だけ）

```
① ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
② ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
③ ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
```

<details><summary>答え合わせ</summary>

```
① ログアウトの窓口   何を: auth.logout() で控えを消す          なぜ: 番号を使えなくするため
② 古い番号で呼んだ   何を: コピーした番号 → 401                なぜ: 本物かどうかは控えで決まると確かめるため
③ 合言葉を変えた     何を: セッションは 401、JWT は 200 のまま  なぜ: 控えの _auth_user_hash が合わなくなるため
```

</details>

**📝 ひとこと**: 「〜だと思っていたけど、実は〜」を1行。`docs/notes.md` に貯める。
（例: 「ログアウトは本人の番号を消すことだと思っていたけど、実は窓口の控えを消すのが本体だった」）

**✅ できるようになったこと**
- [ ] ログアウトで何が消えるかを言える（`django_session` の1行）
- [ ] 盗まれた番号でも、ログアウトすれば使えなくなる理由を言える
- [ ] 「すぐ止められる」セッションと「期限まで止められない」JWT のちがいを、「控えを持つのはだれか」で説明できる

**⏭️ 次の問い**: `django_auth` を付けた POST は、ログイン済みでも 403（`CSRF token missing`）になった。Cookie はブラウザが**勝手に**付けて送る。では、**ほかのサイトがあなたのブラウザに、こっそり POST させたら？**

---
🩺 詰まったら: Q1 動いてる？ / Q2 何て言ってる？ / Q3 呼んだら返事は来る？ のどれから聞く？
❓ 分からない言葉があれば `?: <言葉>` と送ってください。そこだけ説明して、`docs/_glossary.md` に追記します。
▶ **次**: `MX: session-auth 3` — ほかのサイトから、こっそり POST させられたら？（CSRF）

---

## session-auth-3: ほかのサイトから、こっそり POST させられたら？（CSRF）

**❓ この回の問い**: session-auth-2 の 🧪 で、ログアウトに `auth=django_auth` を付けたら、ログイン済みなのに 403（`CSRF token missing`）になった。GET では何も言われなかったのに。
→ **Cookie はブラウザが勝手に付けて送る。ほかのサイトが、あなたのブラウザにこっそり POST させたら？ どう見分ける？**

**作るもの**: (1) 札（CSRF トークン）を見せないと通らないログアウト (2) 札をもらう API（`GET /api/auth/session/csrf`）と、札が無いと通らないログイン
**重要度**: 🔴 毎日使う — Cookie でログインする Web アプリなら、必ず要る守り。Django のフォームの `{% csrf_token %}` も、この札
**前ステップとの接続**: session-auth-2 の 🧪 で付けた `auth=django_auth` を、今回は本当に付ける

> 🧒 **かみくだくと**: **CSRF**（シーエスアールエフ）は、ほかのサイトが、あなたのブラウザを使って勝手に送信させる攻撃。ブラウザは Cookie を**勝手に**付けるので、サーバーからは本人が送ったように見える。
> 守り方は、**Cookie とは別に、本人しか知らない札をもう1枚見せてもらう**こと。

### 準備（毎回）

session-auth-1 と同じ。

### 🔁 前回の思い出し

第1部の 6-5 で、`csrf_exempt` を付けて CSRF の検査を外した。そのとき「本番では」に何と書いてあった？（「分からない」でよい）

<details><summary>答え</summary>

「**Cookie でログインする API なら外さない**」。第1部は、だれでも書ける API なので、外しても失うものが無かった。
今は Cookie でログインする API を作った。だから、今日はこの守りを**付ける**側に回ります。

</details>

### 🧭 全体の中のいま

```
curl → 【ミドルウェア（CsrfViewMiddleware）】→ 案内表 → Ninja → 【認証係 django_auth（POST なら札も見る）】→ ビュー → ORM → MySQL
```

🖼️ `docs/visual/django-inside.html` で「session-auth-3」を押す。「▶ ほかのサイトから POST させられる」を流して、どこで止まるかを見る。

### 🗺️ 今日の地図

```
① ログアウトに札を求める     accounts/api.py   auth=django_auth → 札なし 403、札あり 204
② 攻撃をまねしてみる         コマンドだけ       札なし・よそのサイト・ちがう札 → どれも 403
③ ログインにも札を求める     accounts/api.py   札をもらう API + @decorate_view(csrf_protect)
```

### 🛠️ 先に自分で決める

悪いサイト（`evil.example`）は、あなたのブラウザに `localhost:8000` へ POST させられる。ブラウザは Cookie を付けて送る。でも、悪いサイトにも**できないこと**がある。どれ？

- **A**: POST を送らせること
- **B**: あなたのブラウザにある `localhost:8000` の Cookie の**中身を読む**こと
- **C**: Cookie を付けさせること

<details><summary>考え方</summary>

**B**。ブラウザは、ほかのサイトの Cookie の中身を読ませません。A と C は、できてしまいます（だから攻撃になる）。

そこで Django は、Cookie の `csrftoken`（札）の**中身を**、ヘッダー `X-CSRFToken` に**写して**送ってもらいます。中身を読めるのは本人のページだけなので、写せるのも本人だけ。「Cookie の札」と「写した札」が合えば、本人のページから来たと分かります。

</details>

### session-auth-3-0. このステップの初出

**HTTP**: `X-CSRFToken`（写した札） / `Origin`（どのサイトから来たか）
**Django / Ninja**: `decorate_view`（Ninja の窓口に、Django の飾りを付ける）と、その中で使う `csrf_protect`・`ensure_csrf_cookie`

---

### チャンク①: ログアウトに札を求める（`accounts/api.py`）

**🤔 先に考える**: session-auth-2 の 🧪 で 403 になった。札を写して送れば、204 になるはず。札（`csrftoken`）は、どこにある？（session-auth-1 の `Set-Cookie` を思い出す）

<details><summary>答え</summary>

ログインの返事の `Set-Cookie: csrftoken=...`。curl の `-c` で、ファイルにしまってあります。

</details>

**🎯 書くもの**: `session_logout` の飾りに `auth=django_auth` を足す（session-auth-2 の 🧪 と同じ1か所）。今度は戻さない。

**✍️ 自分で書く**（1か所だけなので、日本語だけで書く）

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
-@router.post("/session/logout", response={204: None})
+@router.post("/session/logout", response={204: None}, auth=django_auth)
 def session_logout(request: HttpRequest):
     auth.logout(request)
```

</details>

**▶️ 確かめる**: 札なしと、札ありで1回ずつ。

```bash
B=localhost:8000/api/auth
C=/tmp/session-taro.txt
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -o /dev/null
grep csrftoken $C
T=$(grep csrftoken $C | cut -f7)
curl -s -b $C -X POST $B/session/logout -w ' %{http_code}\n'
curl -s -b $C -c $C -X POST $B/session/logout -H "X-CSRFToken: $T" -w ' %{http_code}\n'
curl -s -b $C $B/me-session -w ' %{http_code}\n'
```

```
localhost	FALSE	/	FALSE	1827287480	csrftoken	VpBwdo7wz2kOJxEqSMtkkk0bEb6UgQLL
{"detail": "CSRF check Failed"} 403
 204
{"detail": "Unauthorized"} 401
```

✅ 検証済み: Python 3.14.3 / Django 5.2.17 / django-ninja 1.7.1（DB は SQLite で確認。札の文字は、ちがってよい）

ファイルの1行は、タブで区切られた7つの欄です。7つ目が札の中身。`cut -f7` で、それだけを取り出しました。

**🔎 答えの見つけ方**: 403 の理由は、runserver のターミナルの `Forbidden (...)` の行に、英語で1文書いてある。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `auth=django_auth`（POST に付けたとき） | `SessionAuth(csrf=True)` | ログイン済みかを見たうえで、POST などでは**札も見る** | 外すと、札なしでも通る（だれでもログアウトさせられる） |
| `T=$(grep csrftoken $C \| cut -f7)` | シェルの変数 | ファイルから札の中身を取り出して、`T` に入れる | — |
| `-H "X-CSRFToken: $T"` | CSRF トークンのヘッダー | Cookie の札を**写して**送る | 外すと 403 `CSRF token missing` |

**📖 しくみ**
- **何をしているか**: Cookie で入る窓口の POST に、「Cookie の札」と「写した札」の2枚を求めた
- **なぜ GET では言われなかったか**: GET は「見るだけ」の約束。見るだけなら、勝手に送られても何も変わらない。変える操作（POST・PATCH・DELETE）だけを守る
- **どういう原理で動くか**: `django_auth` が `CsrfViewMiddleware` に検査を頼む → POST なら、`Cookie: csrftoken=...` と `X-CSRFToken: ...` を比べる → 合えば通す、無い・合わないなら 403

> 📇 **`X-CSRFToken`** — 正式名称: **CSRF トークンのヘッダー**（Django の設定 `CSRF_HEADER_NAME` の初期値）
> かみくだくと: Cookie の札の中身を、本人のページが写して送る欄。ほかのサイトは中身を読めないので、写せない。
> 似た言葉との違い: `Cookie: csrftoken=` = ブラウザが勝手に付ける札。`X-CSRFToken` = 本人が自分で写して付ける札。
> この教材では: `session_logout` と `session_login` を呼ぶとき

---

### チャンク②: 攻撃をまねしてみる（コマンドだけ）

**🤔 先に考える**: 悪いサイトが送らせる POST は、ふつう次のどれか。どれも 403 になる？
(1) Cookie だけ付いて、写した札が無い　(2) `Origin: http://evil.example`（悪いサイトから来た）が付いている　(3) 当てずっぽうの札
（「分からない」でよい）

**🎯 書くもの**: 3つの攻撃を curl でまねて、runserver の `Forbidden (...)` の理由を読む

**✍️ 自分で書く**（① の形を写して、ヘッダーだけ変える。穴うめ）

```bash
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -o /dev/null
T=$(grep csrftoken $C | cut -f7)
curl -s -b $C -X POST $B/session/logout -w ' %{http_code}\n'
curl -s -b $C -X POST $B/session/logout -H "X-CSRFToken: $T" \
  -H '___: http://evil.example' -w ' %{http_code}\n'
curl -s -b $C -X POST $B/session/logout \
  -H "X-CSRFToken: xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" -w ' %{http_code}\n'
```

<details><summary>答え</summary>

`Origin`。

</details>

**▶️ 確かめる**

```
{"detail": "CSRF check Failed"} 403
{"detail": "CSRF check Failed"} 403
{"detail": "CSRF check Failed"} 403
```

runserver のターミナル:

```
Forbidden (CSRF token missing.): /api/auth/session/logout
Forbidden (Origin checking failed - http://evil.example does not match any trusted origins.): /api/auth/session/logout
Forbidden (CSRF token from the 'X-Csrftoken' HTTP header incorrect.): /api/auth/session/logout
```

✅ 検証済み

返事は3つとも同じですが、**止めた理由がちがいます**。(1) 写した札が無い　(2) 悪いサイトから来た　(3) 札が合わない。2つ目では、正しい札を付けても止まりました。札とは別に、**どこから来たか**も見ているからです。

**🔎 答えの見つけ方**: 返事（403）は3つとも同じ。止めた理由は、サーバーのログ（`Forbidden (...)`）で見る。

**📖 しくみ**
- **何をしているか**: ほかのサイトから送らせた POST を、2つの見張りで止めることを確かめた
- **見張り1（Origin）**: ブラウザは、ほかのサイトのページから送る POST に「どのサイトから送ったか」（`Origin`）を付ける。ページ側は書き換えられない。Django は、自分のサイトと合わなければ止める
- **見張り2（札）**: 悪いサイトは Cookie の中身を読めないので、`X-CSRFToken` に正しい札を写せない
- **JWT は CSRF の心配が少ない**: JWT の身分証は `Authorization` ヘッダーに本人が付ける。ブラウザは**勝手に付けない**。だから、ほかのサイトから送らせても身分証は付かない（2-6 の表の「CSRF 対策が要る / 要らない」の理由）

> 📇 **`Origin`** — 正式名称: **Origin ヘッダー**
> かみくだくと: 「このリクエストは、どのサイトのページから送ったか」をブラウザが書く欄。ページ側は書き換えられない。
> 似た言葉との違い: `Referer` = どのページから来たか（URL まるごと。送られないこともある）。`Origin` = どのサイトか（`http://evil.example` まで）。
> この教材では: ② で、悪いサイトのまねに使った

---

### チャンク③: ログインにも札を求める（`accounts/api.py`）

**🤔 先に考える**: `session_login` には `auth=` が無い（ログイン前なので付けられない）。だから札の検査もかかっていない。悪いサイトが、**悪い人のユーザー名と合言葉で**あなたのブラウザをログインさせたら、何が困る？
（「分からない」でよい）

<details><summary>答え</summary>

あなたは、気づかないうちに**悪い人のアカウント**で使うことになります。そこにプロフィールや住所を書けば、悪い人がそれを読めます。これを**ログイン CSRF** と言います。
だからログインにも札を求めます。でも、ログイン前の人は札をまだ持っていません。そこで、**札をもらう窓口**も作ります。

</details>

**🎯 書くもの**:
1. 札をもらう窓口 `session_csrf`（`GET /session/csrf`）。中身は `Status(204, None)` だけ。`@decorate_view(ensure_csrf_cookie)` を付ける（札を Cookie で必ず渡す飾り）
2. `session_login` に `@decorate_view(csrf_protect)` を付ける（札を確かめる飾り）
3. 読み込みを2行: `decorate_view` は `ninja.decorators` から、`csrf_protect` と `ensure_csrf_cookie` は `django.views.decorators.csrf` から

**✍️ 自分で書く**（穴うめ。飾りは `@router.post(...)` の**すぐ下**に書く）

読み込み（`from django.shortcuts import ...` の下と、`from ninja import ...` の下に1行ずつ）:

```python
from django.views.decorators.csrf import ___, ___
from ninja.decorators import ___
```

`session_login` のすぐ上と、その飾り:

```python
@router.get("/session/csrf", response={204: None})
@decorate_view(___)
def session_csrf(request: HttpRequest):
    return Status(204, None)


@router.post("/session/login", response={200: UserOut, 401: ErrorOut})
@decorate_view(___)
def session_login(request: HttpRequest, payload: LoginIn):
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| 読み込み | 🎯 の 3 |
| `session_csrf` の飾り | 札を**渡す**ほう（ensure = 必ず用意する） |
| `session_login` の飾り | 札を**確かめる**ほう（protect = 守る） |

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from django.http import HttpRequest
 from django.shortcuts import get_object_or_404  # 追加
+from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
 from ninja import Field, Router, Schema, Status  # Field を追加
+from ninja.decorators import decorate_view
 from ninja.security import django_auth
 from ninja_jwt.authentication import JWTAuth  # 追加
```

```diff
     return get_object_or_404(Profile, user_id=request.user.id)


+@router.get("/session/csrf", response={204: None})
+@decorate_view(ensure_csrf_cookie)
+def session_csrf(request: HttpRequest):
+    return Status(204, None)
+
+
 @router.post("/session/login", response={200: UserOut, 401: ErrorOut})
+@decorate_view(csrf_protect)
 def session_login(request: HttpRequest, payload: LoginIn):
     user = authenticate(request, username=payload.username, password=payload.password)
```

</details>

> 🐍 **Python注**: `csrf_protect` は、第1部の `csrf_exempt`（検査を外す）の反対で、検査を**かける**飾り。Ninja の窓口は、最初から `csrf_exempt` 扱いになっている。だから `decorate_view` で、窓口の中にもう一度かけ直す。

**▶️ 確かめる**: 札なしでログイン → 札をもらう → 札ありでログイン → ログアウト。

```bash
/bin/rm -f $C
curl -s -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -d '{"username": "basic-taro", "password": "pass12345"}' -o /dev/null -w '%{http_code}\n'
curl -s -i -c $C $B/session/csrf | grep -iE '^HTTP|set-cookie'
T=$(grep csrftoken $C | cut -f7)
curl -s -b $C -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -H "X-CSRFToken: $T" -d '{"username": "basic-taro", "password": "pass12345"}' -w ' %{http_code}\n'
curl -s -b $C -X POST $B/session/logout -H "X-CSRFToken: $T" -w ' %{http_code}\n'
T=$(grep csrftoken $C | cut -f7)
curl -s -b $C -c $C -X POST $B/session/logout -H "X-CSRFToken: $T" -w ' %{http_code}\n'
```

```
403
HTTP/1.1 204 No Content
Set-Cookie:  csrftoken=rqNftLf8bPImTLvq4ilvDL6lO8Y5N0kt; expires=Sat, 27 Nov 2027 03:51:56 GMT; Max-Age=31449600; Path=/; SameSite=Lax
{"id": 2, "username": "basic-taro"} 200
{"detail": "CSRF check Failed"} 403
 204
```

runserver のターミナル（最初の行だけ）:

```
Forbidden (CSRF cookie not set.): /api/auth/session/login
```

✅ 検証済み

**読み方**:
- 1行目: 札なしのログインは 403。返事は JSON ではなく、Django の **HTML の 403 ページ**です（`csrf_protect` は Django の飾りなので、Django の形で断る）。長いので `-o /dev/null` で番号だけにしました
- 4行目: ログインの前にもらった札で、ログアウトしたら 403。**ログインすると、札が新しくなる**からです（`auth.login()` が札を取りかえる）。ファイルから札を読み直して（`T=$(...)` をもう一度）、5行目で 204

**🔎 答えの見つけ方**: 「札が古い？」と思ったら、`grep csrftoken $C` をログインの前とあとで見比べる。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `decorate_view(...)` | `ninja.decorators.decorate_view` | Ninja の窓口に、Django の飾りを付ける | 外すと、中の飾りが効かない |
| `ensure_csrf_cookie` | `django.views.decorators.csrf.ensure_csrf_cookie` | 返事に必ず `Set-Cookie: csrftoken=` を付ける | 外すと札が届かず、ログインが 403（🧪） |
| `csrf_protect` | `django.views.decorators.csrf.csrf_protect` | 札を確かめる。合わなければ 403 | 外すと、ログイン CSRF を防げない |

**📖 しくみ**
- **何をしているか**: ログイン前の人に札を渡し、ログインでも札を確かめた
- **なぜ必要か**: ログインには `auth=` が付けられないので、`django_auth` の検査がかからない。自分でかける
- **どういう原理で動くか**: `GET /session/csrf` → `ensure_csrf_cookie` が札を作って Cookie で渡す → ログインの POST で、`csrf_protect` が Cookie の札と `X-CSRFToken` を比べる → 合えばビューへ → `auth.login()` が控えを書き、札を新しいものに取りかえる（盗まれた札を使い回させないため）

> 📇 **`decorate_view`** — 正式名称: **`ninja.decorators.decorate_view`**
> かみくだくと: Django 用の飾り（`csrf_protect` など）を、Ninja の窓口に付けるための台。
> 似た言葉との違い: `@csrf_exempt`（第1部）= Django のビューにそのまま付けた。Ninja の窓口には `@decorate_view(飾り)` の形で付ける。
> この教材では: `session_csrf` と `session_login` の飾り

**🧪 壊してみる**: `session_csrf` の `@decorate_view(ensure_csrf_cookie)` の1行を消して保存する。札はもらえる？ ログインは？ 予想してから打つ。

```bash
/bin/rm -f $C
curl -s -i -c $C $B/session/csrf | grep -iE '^HTTP|set-cookie'
T=$(grep csrftoken $C | cut -f7); echo "T=[$T]"
curl -s -b $C -c $C -X POST $B/session/login -H 'Content-Type: application/json' \
  -H "X-CSRFToken: $T" -d '{"username": "basic-taro", "password": "pass12345"}' -o /dev/null -w '%{http_code}\n'
```

```
HTTP/1.1 204 No Content
T=[]
403
```

runserver のターミナル: `Forbidden (CSRF cookie not set.): /api/auth/session/login`

✅ 検証済み

**読み方**: 204 は返るのに、`Set-Cookie` の行がありません。窓口は空っぽで、札を渡す仕事は**飾りのほう**がしていた、ということです。**確かめたら、1行を戻す。**

---

### session-auth-3-9. 終わり

**✏️ 自分で地図を描く**（箱の数だけ）

```
① ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
② ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
③ ＿＿＿＿＿＿＿＿＿＿＿＿　何を: ＿＿＿＿＿＿＿＿＿＿　なぜ: ＿＿＿＿＿＿＿＿＿＿
```

<details><summary>答え合わせ</summary>

```
① ログアウトに札を求めた   何を: auth=django_auth、X-CSRFToken で写して送る   なぜ: Cookie は勝手に付くので、もう1枚が要る
② 攻撃をまねた             何を: 札なし・よそのサイト・ちがう札 → 403         なぜ: 2つの見張り（Origin と札）を確かめるため
③ ログインにも札を求めた   何を: 札をもらう窓口 + csrf_protect                 なぜ: ログイン CSRF を防ぐため
```

</details>

**📝 ひとこと**: 「〜だと思っていたけど、実は〜」を1行。`docs/notes.md` に貯める。
（例: 「Cookie は便利なだけだと思っていたけど、実は勝手に付くことが CSRF の原因だった」）

**✅ できるようになったこと**
- [ ] CSRF がなぜ起きるかを、「Cookie は勝手に付く」で説明できる
- [ ] 札（`csrftoken`）を `X-CSRFToken` に写すと、なぜ見分けられるかを言える
- [ ] JWT（`Authorization` ヘッダー）で CSRF の心配が少ない理由を言える

### session-auth のまとめ: 3つの入り方を並べる

| | Basic | セッション | JWT |
| --- | --- | --- | --- |
| 毎回送るもの | 合言葉 | 番号（Cookie） | 身分証（`Authorization`） |
| 覚えているのは | だれも覚えない | **窓口**（`django_session`） | **本人**（身分証に書いてある） |
| 1回の重さ | 約95 ms | 約1 ms | 約1 ms |
| すぐ止められる？ | 合言葉を変えれば | ✅ ログアウト・合言葉変更 | ❌ 期限まで使える |
| CSRF の心配 | 少ない | **ある**（札で守る） | 少ない |

**⏭️ 次の問い**: ここまでの3つは、どれも**このアプリに合言葉を渡して**ログインした。では、「GitHub でログイン」のように、**このアプリに合言葉を渡さずに**入るには？

---
🩺 詰まったら: Q1 動いてる？ / Q2 何て言ってる？ / Q3 呼んだら返事は来る？ のどれから聞く？
❓ 分からない言葉があれば `?: <言葉>` と送ってください。そこだけ説明して、`docs/_glossary.md` に追記します。
▶ **次**: `MX: oauth 1` — 合言葉を渡さずに、「許可」だけ渡す（OAuth 2.0）
