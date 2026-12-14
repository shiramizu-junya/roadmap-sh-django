# 第3回: URL ではないものを入れると、400 で理由が画面に出る

**重要度**: 🔴 毎日使う — 「届いた値を確かめて、ダメなら理由を付けて断る」は、会員登録のメールアドレス、注文の個数、予約の日付など、**利用者から値を受け取るすべての機能**で出てくる形だからです。
**前提**: 第2回（登録済みの URL なら 200、新しければ 201 で返す）。
**この回で新しく学ぶこと**: **「値を確かめて、ダメなら 400 と理由を返す」という断り方**（Django の `URLValidator` と、Ninja の `HttpError`）。画面の方は、第2回の「番号を見て出し分ける」の続きです。
**書く量**: 3か所、合わせて11行（import の3行を含む）。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第2回で、画面は「新しく作ったのか、登録済みだったのか」を、Django の返事の**どこ**を見て見分けていましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

**返事の番号（ステータスコード）**です。本文は 201 でも 200 でも同じ形なので、`res.status` を `status` に覚えて、`status === 201` で出す文を分けました。

今回は、もう1つ番号が増えます。**400**（「あなたが送ってきたものがダメです」）です。画面は今回も、番号（正確には「成功の番号かどうか」）を見て、出すものを分けます。

</details>

---

## ① 今日できるようになること

**入力欄に `abc` のような URL ではないものを入れて「短くする」を押すと、保存されずに、赤い枠で「何がダメだったか」が出る**ようになります。ちゃんとした URL なら、これまでどおり短縮コードが出ます。

```mermaid
flowchart LR
    A["abc を入れる"] -->|「短くする」| B["赤い枠<br/>url には http:// か https:// で<br/>始まる URL を入れてください"]
    C["https://example.com/l03/a を入れる"] -->|「短くする」| D["新しく作りました<br/>短縮コード: xY7pQa"]
```

**今のままだと何が困るか**: 今のアプリに `abc` を入れて押してみてください。**「新しく作りました」と出て、`abc` に短縮コードが付いてしまいます。** `abc` はどこのページも指していないので、この短縮コードを人に送っても、どこにも行けません。もっと困るのは `javascript:alert(1)` のような文字列です。これは「開いた人のブラウザでプログラムを動かせ」という命令の形をしています。将来、短縮コードを開くと元の URL に飛ぶ機能を作ったとき、こういうものを通してしまうと、**開いた人のブラウザで他人の書いたプログラムが動く**入り口になります。

**実務では、こんな場面で役立ちます。**

- 会員登録で、`@` の無いメールアドレスを「形が違います」と断る
- 注文画面で、個数に `-3` や `abc` が入ってきたら断る
- 予約で、過去の日付や存在しない日付（2月30日）を断る

どれも「**保存する前に、値が正しい形かを確かめる。ダメなら、何がダメかを伝えて断る**」という同じ形です。

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。Django の窓口の**いちばん最初**に「確かめる」を足し、ダメなら**探す・作るに進まずに** 400 で返します。画面には、断られた理由を出します。

```mermaid
flowchart LR
    subgraph ブラウザ["ブラウザ（localhost:5174）"]
        R["React の画面<br/>frontend/src/App.tsx<br/>✍️ 穴③: 成功か失敗かで<br/>結果と理由を出し分ける"]
    end
    subgraph Django["Django（localhost:8001）"]
        N["Ninja の窓口 POST /shorten<br/>shortener/api.py<br/>✍️ 穴②: 確かめて、ダメなら 400"]
        V["url_validator<br/>✍️ 穴①: 確かめる道具を作る"]
        F["探す・作る<br/>（第1回・第2回）"]
    end
    DB[("MySQL<br/>表 shortener_shorturl")]
    R -- "POST {url}" --> N
    N -- "(a) 確かめて" --> V
    N -- "(b) 通ったときだけ" --> F
    F --> DB
    N -- "201 / 200 / 400" --> R
```

> 図の `(a)` `(b)` は、③ で見る順番です。ダメな URL のときは `(b)` に進まないので、**SQL が1つも出ません**。

---

## 🛠️ 準備（毎回）

第2回と同じです。ターミナルを3つ使います。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` |

ブラウザで http://localhost:5174 を開きます。

---

## ② 完成見本を触る

穴のある2つのファイルを、見本（タグ `l03-sample`）の中身に一時的に入れ替えます。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l03-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

ブラウザで、次の4つを確かめてください。

1. `abc` を入れて「短くする」を押す → **赤い枠で「url には http:// か https:// で始まる URL を入れてください」** が出る
2. 入力欄を**空のまま**押す → 1 と同じ赤い枠が出る
3. `javascript:alert(1)` を入れて押す → 1 と同じ赤い枠が出る
4. `https://example.com/l03/a` を入れて押す → **赤い枠が消えて**、「新しく作りました」と短縮コードが出る

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

今回も、**ブラウザの Network タブ**と、**runserver のターミナル（SQL）**の2か所を見比べます。

**🤔 先に考える**: `abc` を送ったとき、Django はデータベースに SQL を送ると思いますか？ **A. 送らない** / **B. `SELECT`（登録済みか探す）だけ送る** / **C. `SELECT` と `INSERT` を送る**。理由も一言どうぞ。

<details><summary>答え</summary>

**A. 送らない** です。窓口のいちばん最初で確かめて、ダメならその場で 400 を返すので、探す（`SELECT`）にも作る（`INSERT`）にも進みません。下で実際に見ます。

</details>

### 見る手順

1. Chrome の開発者ツール（`Cmd + Option + I`）で **Network** タブを開き、🚫（Clear）で一覧を空にします。
2. ターミナル2で `Enter` を数回押して、空行を入れておきます。
3. `abc` を入れて「短くする」を押します。
4. `https://example.com/l03/b` を入れて「短くする」を押します。

**Network タブ**には、`shorten` が4行（`OPTIONS` と `POST` が2組）出ます。`POST` の行だけ比べます。

| 何回目 | 送ったもの | Status | Response（`POST` の行をクリック → Response タブ） |
| --- | --- | --- | --- |
| 1回目 | `abc` | **`400`**（赤字） | `{"detail": "url には http:// か https:// で始まる URL を入れてください"}` |
| 2回目 | `…/l03/b` | `201` | `{"id": …, "url": "…/l03/b", "shortCode": "…", …}` |

400 の Response は、`id` や `shortCode` の5つの項目ではなく、**`detail` という1つの項目だけ**です。成功と失敗で、本文の形がまったく違います。

> Response タブで、日本語が `には…` のような記号の列に見えることがあります。これは日本語を「文字の番号」で書いたもので、中身は同じです。**Preview** タブに切り替えると日本語で読めます。

**ターミナル2**（runserver）には、こう出ます（長いので途中を `…` にしています）。

```
1回目（abc）:
Bad Request: /shorten
"POST /shorten HTTP/1.1" 400 …

2回目（…/l03/b）:
(0.001) SELECT … FROM `shortener_shorturl` WHERE `shortener_shorturl`.`url` = 'https://example.com/l03/b' … LIMIT 1; …
(0.002) INSERT INTO `shortener_shorturl` (`url`, `short_code`, `created_at`, `updated_at`) VALUES ('https://example.com/l03/b', …);
"POST /shorten HTTP/1.1" 201 …
```

1回目は **SQL が1つも無く、いきなり 400** です。🤔 の答えのとおりです。`Bad Request: /shorten` は、Django が「4xx を返した」ことを知らせる行です（エラーで止まったわけではありません）。

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as ブラウザ（React の画面）
    participant D as Django（Ninja の窓口）
    participant DB as MySQL
    B->>D: POST /shorten {"url": "…"}
    Note over D: url_validator で確かめる（穴①・穴②）
    alt URL の形ではない（abc）
        D-->>B: 400 {"detail": "url には http:// か…"}（穴②）
        Note over B: 赤い枠で detail を出す（穴③）
    else URL の形をしている（…/l03/b）
        D->>DB: SELECT（第2回）
        D->>DB: INSERT（第1回）
        D-->>B: 201 {"shortCode": "…", …}
        Note over B: 赤い枠を消して、結果を出す（穴③）
    end
```

> 📇 **ステータスコード 400** — 正式名称: **400 Bad Request**（HTTP のステータスコード）
> かみくだくと: 「**あなたが送ってきたもの**がダメなので、受け付けられません」という返事の番号です。
> 似た言葉との違い: 4xx（400・404・422 など）は「送った側の問題」、5xx（500 など）は「受けた側（サーバー）の問題」です。`abc` を送ったのは利用者なので 4xx。第1回の穴が空のときに出た 500 は、Django の中が壊れていたので 5xx でした。
> この教材では: URL の形をしていないものは 400 で断り、本文は `{"detail": "<日本語の理由>"}` にする（`docs/requirements.md` の「失敗したとき」）。根拠: https://developer.mozilla.org/ja/docs/Web/HTTP/Status/400

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。今回も、**前の穴を埋めて動かすと、次の穴が必要な理由を画面が教えてくれる**ように作ってあります。

> ℹ️ 穴の状態では、Zed が `App.tsx` の `error` と `setError` に「使われていない」という波線を出します。穴③を書くと消えるので、気にせず進めてください。

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① 道具を作る<br/>URLValidator で<br/>url_validator を作る"] --> B["穴② 窓口の入口<br/>確かめて、ダメなら<br/>HttpError で 400"] --> C["穴③ 画面<br/>成功なら結果、<br/>失敗なら理由を出す"]
```

---

### チャンク①: 穴① — 確かめる道具を作る（`shortener/api.py` の上の方）

**🤔 先に考える**: 「この文字列は URL の形をしているか」を確かめる処理を、自分で一から書くとしたら、何を調べますか？ 思いつくものを2つ挙げてください（例: 「`http` で始まるか」）。

<details><summary>答え（の一部）</summary>

`http://` か `https://` で始まるか、`://` の後ろにドメイン（`example.com`）があるか、ドメインに `.` があるか（`localhost` だけは例外）、空白や改行が混ざっていないか、長すぎないか（2048文字まで）、日本語のドメイン（`例え.jp`）はどうするか……。**考え出すときりがありません。** そこで、自分では書かずに、Django に入っている確かめる道具 `URLValidator` を使います。Django はこの道具を、フォームの URL 欄（`URLField`）でも使っています。

</details>

ここで使う道具は、この回で**初めて**出てきます。なので、**完成した2行を見て、手で打ちます**（コピペはしないでください）。打つ前に、下の 🔬 の分解表を読みます。

**🎯 書くもの**: `shortener/api.py` の2か所です。

1. ファイルのいちばん上の `# ✍️ 第3回 穴①: ここに import を1行` の代わりに、`URLValidator` を読み込む1行
2. `# ✍️ 第3回 穴①: ここを書く（1行）` の代わりに、「`http` と `https` だけを通す」`URLValidator` を作って、`url_validator` という名前を付ける1行

**🔬 1行ずつ分解**（打つ前に読む）

```python
from django.core.validators import URLValidator
```

```python
url_validator = URLValidator(schemes=["http", "https"])
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `django.core.validators` | バリデーター集（validators モジュール） | Django に入っている「確かめる道具」の置き場所。メールアドレス用の `EmailValidator` などもここにある | ― |
| `URLValidator` | ユーアールエル・バリデーター（`URLValidator`） | 「URL の形をしているか」を確かめる道具の**設計図**（クラス） | ― |
| `URLValidator(…)` | インスタンスを作る | 設計図から、実際に使える道具を1つ作る | ― |
| `schemes=["http", "https"]` | スキーム（scheme） | 「`://` の前に来てよいもの」の一覧。ここでは `http` と `https` だけ | 書かないと `ftp` と `ftps` も通る（🧪 で試します）。要件で「`http` / `https` 以外は 400」と決めてある |
| `url_validator =` | 代入 | 作った道具に名前を付けて、ファイルのどこからでも使えるようにする | ― |

> 📇 **バリデーション** — 正式名称: **validation**（検証・入力チェック）
> かみくだくと: 「届いた値が、決めた形になっているか」を確かめることです。確かめる道具を**バリデーター**（validator）と呼びます。
> 似た言葉との違い: 「バリデーション」は形が正しいかを確かめるだけで、値を書き換えません。前後の空白を取る・小文字にそろえる、のように値を整えることは「正規化（normalization）」と呼び、別のことです。この教材では、要件で「送られた `url` は書き換えずにそのまま保存する」と決めてあるので、確かめるだけで、整えることはしません。
> Django の道具の使い方: バリデーターは、**値を渡して呼ぶ**と働きます。正しければ何も返さず（`None`）、ダメなら `ValidationError` というエラーを起こします。
> 根拠: https://docs.djangoproject.com/ja/5.2/ref/validators/#urlvalidator

**✍️ 自分で書く**: 上の2行を、分解表を見ながら手で打ちます。`# ✍️ 第3回 穴①` のコメント行は消してください（`穴②` の import のコメントは残します）。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from datetime import datetime
 
-# ✍️ 第3回 穴①: ここに import を1行（URLValidator）
+from django.core.validators import URLValidator
 # ✍️ 第3回 穴②: ここに import を2行（ValidationError と HttpError）
 from ninja import NinjaAPI, Schema, Status
```

```diff
 # 「http か https で始まる、URL の形をした文字列か」を確かめる道具（要件で決めたもの）
-# ✍️ 第3回 穴①: ここを書く（1行）
+url_validator = URLValidator(schemes=["http", "https"])
```

</details>

**▶️ 確かめる**: この道具はまだどこからも呼んでいないので、画面は何も変わりません。そこで、**道具だけを取り出して、直接いろいろな文字列を渡してみます**。

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell
```

`>>>` が出たら、1行ずつ打ちます。

```python
>>> from shortener.api import url_validator
>>> url_validator("https://example.com")
>>> url_validator("abc")
```

- `https://example.com` のときは、**何も出ずに**次の `>>>` が出ます（正しいので、何も返さない）。
- `abc` のときは、エラーが出ます。最後の行はこうです。

```
django.core.exceptions.ValidationError: ['URLを正しく入力してください。']
```

続けて、`""`（空）、`"javascript:alert(1)"`、`"http://localhost:8000"` も試してください。**どれがエラーになり、どれが何も出ないか**を予想してから打つと、身につきます。終わったら `exit()` で抜けます。

<details><summary>結果</summary>

| 渡したもの | 結果 | 理由 |
| --- | --- | --- |
| `""` | `ValidationError` | 空なので、`://` もドメインも無い |
| `"javascript:alert(1)"` | `ValidationError` | `://` の前が `javascript` で、`schemes` の一覧（`http`・`https`）に無い |
| `"http://localhost:8000"` | 何も出ない（通る） | `localhost` は、`.` が無くても通す特別扱いになっている（要件の「`http://localhost:8000` は通る」と同じ） |

</details>

**🔎 答えの見つけ方**: 「この道具は、何を通して何を断るのか」を知りたいときは、今のように **`manage.py shell` で直接呼んでみる**のがいちばん早くて確かです。ドキュメントを読むより先に、10個くらい試すと、道具の性格が分かります。

**📖 しくみ**

- **何をしているか**: 「`http` か `https` で始まる URL の形か」を確かめる道具を1つ作り、`url_validator` という名前でファイルの上の方に置いています。まだ作っただけで、使うのは穴②です。
- **なぜ必要か**: URL の正しい形は、決まりごと（`://` の位置、ドメインの書き方、ポート番号、日本語のドメイン、使えない文字……）がとても多く、自分で書くと必ずどこかで漏れます。Django の `URLValidator` は、たくさんの人が使って直してきた道具なので、自分で書くより安全です。要件でも「`URLValidator(schemes=["http", "https"])` で判定する」と決めてあります。
- **どういう原理で動くか**: `URLValidator` を呼ぶと、中では順番に、(1) 文字列かどうか・2048文字以下か、(2) 改行やタブが混ざっていないか、(3) `://` の前の部分が `schemes` の一覧にあるか、(4) 全体が「URL の形」を表す**正規表現**（文字の並び方のルールを書いたもの）に合うか、を調べます。どこかで合わなければ、その場で `ValidationError` を起こして止まります。最後まで合えば、何もせずに終わります（`None`）。道具は、ファイルが読み込まれたとき（runserver の起動時や保存時）に1回だけ作られ、あとは何度でも使い回せます。

---

### チャンク②: 穴② — 確かめて、ダメなら 400 で断る（`shortener/api.py` の `shorten`）

**🤔 先に考える**: チャンク①で、`url_validator("abc")` は `ValidationError` というエラーを起こしました。もし `shorten` の中で、このエラーを**そのまま放っておいたら**、ブラウザには何番が返ると思いますか？ **A. 400** / **B. 500**

<details><summary>答え</summary>

**B. 500** です。Django は、関数の中で受け止められなかったエラーを「サーバーの中が壊れた」とみなして、500 を返します（第1回の穴が空のときと同じ）。でも今回悪いのは、`abc` を送ってきた側です。なので、エラーを**受け止めて**（`try` / `except`）、「送ってきたものがダメです」という **400** に**言い換えて**返します。

</details>

**🎯 書くもの**: `shortener/api.py` の2か所です。

1. ファイルの上の `# ✍️ 第3回 穴②: ここに import を2行` の代わりに、次の2行（そのまま打ちます）

```python
from django.core.exceptions import ValidationError
```

```python
from ninja.errors import HttpError
```

2. `shorten` 関数の中、`# ✍️ 第3回 穴②: ここを書く（4行）` の代わりに、次の4行。登録済みかを探す行（`existing = …`）より**上**です
   1. `url_validator` に、届いた `payload.url` を渡して確かめる（`try` の中で）
   2. `ValidationError` が起きたら
   3. 番号 400 と、日本語の理由を付けて断る

**✍️ 自分で書く**（穴うめ）: `try` / `except` は Python の基本の形です。`___` を埋めます。

```python
    try:
        url_validator(___)
    except ___:
        raise HttpError(___, "url には http:// か https:// で始まる URL を入れてください") from None
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `url_validator(___)` | 届いた本文の `url`（第2回で `.filter(url=…)` に渡したもの） |
| `except ___:` | チャンク①の ▶️ で、`abc` のときに出たエラーの名前 |
| `HttpError(___,` | 断るときの番号（③ の Network タブ） |

理由の文（`"url には …"`）は、要件で「何がダメだったのかが利用者に分かる日本語」と決めてあれば自由です。自分の言葉に変えてもかまいません。

<details><summary>ヒント1: 使う部品の名前</summary>

`payload.url`、`ValidationError`、`400`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from django.core.validators import URLValidator
-# ✍️ 第3回 穴②: ここに import を2行（ValidationError と HttpError）
+from django.core.exceptions import ValidationError
+from ninja.errors import HttpError
 from ninja import NinjaAPI, Schema, Status
```

import の並び順は、保存すると ruff が直すことがあります（見本では `django.core.exceptions` → `django.core.validators` → `ninja` → `ninja.errors` の順）。順番が違っても動きは同じです。

```diff
 def shorten(request, payload: ShortenIn):
     # URL の形をしていなければ、保存せずに、400 と日本語の理由を返す
-    # ✍️ 第3回 穴②: ここを書く（4行）
+    try:
+        url_validator(payload.url)
+    except ValidationError:
+        raise HttpError(400, "url には http:// か https:// で始まる URL を入れてください") from None
 
     # すでに同じ URL が登録されていたら、新しく作らずに、その行を 200 で返す
```

</details>

**▶️ 確かめる**: 保存して、画面で `abc` を入れて「短くする」を押します。

- **Network タブ**: `POST` が **400** になり、Response は `{"detail": "url には …"}` です。Django の側はできあがりです。
- **ターミナル2**: SQL が出ずに、`Bad Request: /shorten` と `"POST /shorten HTTP/1.1" 400` だけが出ます。
- **画面**: ……**「登録済みの URL です（前と同じコード）」と出て、短縮コードが空っぽ**です。

**画面がうそをついています。** Django はちゃんと断ったのに、画面は「登録済み」と言っています。なぜでしょう？ 次の穴③で直します。

<details><summary>なぜ「登録済み」と出るのか（先に知りたい人だけ）</summary>

今の `App.tsx` は、返事が成功でも失敗でも、本文をそのまま `result` に入れています。400 の本文 `{"detail": "…"}` が `result` に入るので、`result` は空ではなくなり、結果の枠が出ます。番号は 400 で 201 ではないので「登録済み」の方の文が選ばれ、`result.shortCode` は無いので空っぽになります。

</details>

テストも動かしてみましょう。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

→ **11 passed** と出れば、Django の側はできあがりです（第3回で足したテスト7つも通ります）。

**🔎 答えの見つけ方**: `from None` を書き忘れると、Zed に ruff の波線（`B904`）が出ます。「`except` の中で別のエラーを起こすなら、元のエラーとの関係を `from …` で書きなさい」という注意です。エラーの名前（`B904`）で検索すると、ruff のドキュメントに理由が書いてあります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `try:` | トライ（try 文） | 「この中でエラーが起きるかもしれない。起きたら下の `except` で受け止める」 | 無いと、`ValidationError` がそのまま外に出て 500 になる（🤔 の答え） |
| `url_validator(payload.url)` | 呼び出し | 届いた `url` を、チャンク①の道具で確かめる。正しければ何も起きずに次へ進む | ― |
| `except ValidationError:` | エクセプト（except 節） | `ValidationError` が起きたときだけ、下の行を実行する | 別の名前にすると受け止められず、500 になる |
| `raise HttpError(400, "…")` | 例外を起こす（`HttpError`） | 「番号 400、理由はこれ」という断りのエラーを起こす。Ninja が受け止めて、`{"detail": "…"}` の本文で返す | ― |
| `from None` | 例外の連鎖を切る | 「元の `ValidationError` は、もう見せなくていい」という印 | 無くても動くが、ruff の `B904` が注意を出す |

> 📇 **`HttpError`** — 正式名称: **`ninja.errors.HttpError`**（Django Ninja の例外）
> かみくだくと: 「この番号と、この理由で断って」と Ninja に頼むためのエラーです。
> 似た言葉との違い: `return Status(400, …)` でも 400 は返せますが、その場合は `response=` に 400 の形を登録する必要があります（第2回の `ConfigError` を思い出してください）。`HttpError` は、Ninja が最初から持っている「エラーの返し方」で返すので、登録は要りません。本文はいつも `{"detail": "<理由>"}` の形になり、要件の「エラーの本文は `{"detail": "..."}`」にそのまま合います。
> 根拠: https://django-ninja.dev/guides/errors/

**📖 しくみ**

- **何をしているか**: 窓口に届いた `url` を、探す・作るより**先に**確かめています。ダメなら、そこで `HttpError` を起こして関数を終わらせ、400 と日本語の理由を返します。正しければ、`try` を抜けて、第2回までに書いた「探す → 無ければ作る」へ進みます。
- **なぜ必要か**: 確かめずに保存すると、`abc` や `javascript:…` に短縮コードが付いてしまいます（① の「困ること」）。また、断るときに 500 のままだと、利用者には「サーバーが壊れた」としか伝わらず、**自分の入力を直せば通る**ことが分かりません。400 と理由を返すと、利用者は何を直せばいいかが分かります。
- **どういう原理で動くか**: Python の `raise` は、エラーを起こして関数をその場で止め、呼んだ側へエラーを渡していきます。`shorten` を呼んだのは Ninja なので、`HttpError` は Ninja に届きます。Ninja は「`HttpError` が来たら、その番号と、`{"detail": 理由}` という本文で返す」という受け止め方（例外ハンドラー）を最初から持っているので、それに従って 400 の返事を作ります。`ValidationError` のような、Ninja が受け止め方を知らないエラーが届くと、Django が 500 を返します。だから、`except` で `ValidationError` を受け止めて、Ninja が分かる `HttpError` に**言い換える**必要があります。

---

### チャンク③: 穴③ — 成功なら結果を、失敗なら理由を出す（`frontend/src/App.tsx`）

ここは React の書き方で、第2回の穴③の続きです。なので、**日本語の説明（🎯）だけを見て書きます**。分からなくなったら、ヒント1 → ヒント2 → 答え の順に開けてください。

**🤔 先に考える**: 画面が「成功か、断られたか」を見分けるには、どうすればいいですか？ 第2回では `status === 201` で見分けました。今回は 201・200（成功）と 400（失敗）を見分けたいです。**A. `status === 400` で調べる** / **B. 「成功の番号（200〜299）かどうか」で調べる**

<details><summary>答え</summary>

**B** の方が、この先も壊れにくいです。A だと、次の回以降に 500 などほかの失敗の番号が増えたとき、そのたびに書き足す必要があります。`fetch` の返事には、「番号が 200〜299 なら `true`」という **`res.ok`** が最初から付いているので、これを使います。

</details>

**🎯 書くもの**: 2か所に書きます。

- **穴③-1**（`handleSubmit` の中、`setStatus(res.status);` の下）: `setResult(await res.json());` の1行を消して、代わりに3行
  1. 返事の本文を JSON として読んで、`body` という名前を付ける
  2. `res.ok` なら `result` に `body` を、そうでなければ `null` を入れる
  3. `res.ok` なら `error` に `null` を、そうでなければ `body.detail` を入れる
  - 入れ物（`const [error, setError] = useState<string | null>(null)`）は、もう用意してあります
  - 見た目のための CSS（`.error`、赤い枠）も、`index.css` に用意してあります
- **穴③-2**（`<form>` の閉じタグ `</form>` と、`{result && (` の間）: `error` が空でなければ、`<p className="error">` の中に `error` を出す

どちらも、`✍️ 第3回 穴③` のコメントの代わりに書いてください（コメントは消します）。

<details><summary>ヒント1: 使う部品の名前</summary>

- 穴③-1: `const`、`await res.json()`、`res.ok`、三項演算子 `条件 ? A : B`、`setResult`、`setError`
- 穴③-2: `&&`（第1回の `{result && (…)}` と同じ形）

</details>

<details><summary>ヒント2: 骨組み</summary>

```tsx
        const body = ___;
        setResult(___ ? body : ___);
        setError(___ ? ___ : body.detail);
```

```tsx
            {___ && <p className="error">{___}</p>}
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
         });
         setStatus(res.status);
-        // ✍️ 第3回 穴③-1: 本文を読み、res.ok で result と error を分けて入れる（この下の1行を消して3行）
-        setResult(await res.json());
+        const body = await res.json();
+        setResult(res.ok ? body : null); // うまくいったら結果を、断られたら空にする
+        setError(res.ok ? null : body.detail); // 断られたら理由を、うまくいったら空にする
     }
```

```diff
             </form>
 
-            {/* ✍️ 第3回 穴③-2: error があれば、<p className="error"> で出す（1行） */}
+            {error && <p className="error">{error}</p>}
 
             {result && (
```

</details>

**▶️ 確かめる**: 保存して、画面で確かめます。

- `abc` で押す → **赤い枠で理由**が出て、結果の枠は出ない
- 続けて、まだ使っていない URL（例: `https://example.com/l03/c`）で押す → **赤い枠が消えて**、「新しく作りました」と短縮コード
- Zed の、`error` と `setError` の波線が消えている

型チェックも動かしておきます。

```sh
# projects/url-shortening-service/frontend/ で
npx tsc -b
```

→ 何も出なければ OK です。

**🔎 答えの見つけ方**: 赤い枠が出ないときは、Network タブの `POST` の **Status** が 400 になっているかを先に見ます。400 なのに出ないなら画面（穴③）、400 になっていないなら Django（穴②）の問題です。**どちら側の問題かを、番号で切り分けてから**コードを見ると早いです。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `const body = await res.json()` | 本文を読む（`Response.json()`） | 返事の本文を JSON として読み、`body` と名前を付ける。成功なら5つの項目、失敗なら `detail` だけ | `res.json()` は1回しか読めないので、名前を付けて2回使う |
| `res.ok` | オーケー（`Response.ok`） | 番号が 200〜299 なら `true`、それ以外（400・500 など）なら `false` | ― |
| `setResult(res.ok ? body : null)` | 三項演算子 | 成功なら結果を入れ、失敗なら空にする | 空にしないと、前の成功の結果が残ったまま赤い枠も出る |
| `setError(res.ok ? null : body.detail)` | 三項演算子 | 失敗なら理由を入れ、成功なら空にする | 空にしないと、成功したあとも前の赤い枠が残る |
| `{error && <p …>{error}</p>}` | 論理積で出し分け（`&&`） | `error` が空（`null`）なら何も出さず、あれば `<p>` を出す | ― |
| `className="error"` | クラス名 | `index.css` の `.error`（赤い枠）を当てる | 無いと、ただの黒い文字で出る |

> 📇 **`res.ok`** — 正式名称: **`Response.ok`**（Fetch API）
> かみくだくと: 「返事の番号は成功の仲間（200〜299）だった？」に、`true` か `false` で答えてくれるものです。
> 似た言葉との違い: `res.status` = 番号そのもの（201・200・400）。`res.ok` = 成功かどうかだけ。**`fetch` は、400 や 500 が返ってきてもエラーにはなりません**（返事が届いた時点で「通信は成功」とみなす）。なので、`res.ok` を自分で見ないと、失敗の本文を成功の結果として扱ってしまいます（穴②の ▶️ で見た「画面のうそ」）。
> 根拠: https://developer.mozilla.org/ja/docs/Web/API/Response/ok

**📖 しくみ**

- **何をしているか**: 返事の本文を一度だけ読み、成功の番号なら `result` に、失敗の番号なら `error` に入れ分けています。もう片方は必ず空（`null`）にして、画面に両方が同時に出ないようにしています。
- **なぜ必要か**: `fetch` は、400 が返ってきても「返事が届いた」ので、エラーにならずに先へ進みます。番号を見て分けないと、`{"detail": …}` を短縮 URL の結果だと思って表示してしまいます。利用者に「何がダメで、どう直せばいいか」を見せるには、失敗の本文から `detail` を取り出して、成功とは別の場所に出す必要があります。
- **どういう原理で動くか**: 「短くする」を押すと `handleSubmit` が動き、`fetch` が POST して返事を待ちます。返事が届くと、`res.ok` には番号から計算された `true` か `false` が入っています。`setResult` と `setError` が呼ばれると、React は state が変わったことに気づいて `App` を呼び直し（再レンダー）、新しい `error` と `result` で JSX を作り直します。`{error && …}` は、`error` が `null` なら何も出さず、文字が入っていれば `<p className="error">` を出します。`{result && …}` も同じしくみです。

---

### 🧪 壊してみる（チャンク①の道具で）

`shortener/api.py` の穴①の1行を、次のように `schemes=` を消して保存します。

```python
url_validator = URLValidator()
```

**予想**: `ftp://example.com/file` を入れて「短くする」を押すと、どうなると思いますか？ **A. 400 で赤い枠** / **B. 201 で「新しく作りました」**

<details><summary>結果</summary>

**B. 201** になり、`ftp://example.com/file` に短縮コードが付いてしまいます。`URLValidator` は、`schemes` を渡さないと、`http`・`https`・`ftp`・`ftps` の4つを通すのが既定（何も指定しないときの決まり）だからです。

テストも動かしてみてください（`uv run pytest`）。`test_URLの形でないものを送ると400で理由が返り保存されない[ftp://example.com/file]` が落ちます。**要件で決めたこと（「`http` / `https` 以外は 400」）を、テストが守ってくれている**ことが分かります。

なお、`javascript:alert(1)` は `schemes=` が無くても 400 のままです。既定の4つにも入っていないからです。

</details>

確かめたら、`URLValidator(schemes=["http", "https"])` に**戻して保存**してください。`ftp://example.com/file` の行が残ってしまったら、次のコマンドで消せます。

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell -c "from shortener.models import ShortURL; print(ShortURL.objects.filter(url__startswith='ftp://').delete())"
```

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、② で見本を触ったときと同じことを、自分で書いたコードで確かめます。

1. `abc` で押す → **赤い枠で理由**
2. 空のまま押す → **赤い枠で理由**
3. `javascript:alert(1)` で押す → **赤い枠で理由**
4. まだ使っていない URL で押す → **赤い枠が消えて**、「新しく作りました」と短縮コード
5. ターミナル2で、1〜3 のときは **SQL が出ずに 400 だけ**が出ている
6. テストと型チェックを動かす

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 11 passed
cd frontend && npx tsc -b   # → 何も出なければ OK
```

7. 見本と見比べる → 違いが**コメントと import の順番だけ**なら完成です

```sh
# リポジトリ直下で
git diff l03-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

---

## ✏️ 自分で地図を描く

今回も、**箱の数だけ**を決めた地図です。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
ブラウザ ──POST /shorten {"url": "abc"}──▶ Django の shorten
                                            │
                              ＿＿＿（穴①②: 何で確かめる？）
                                ├─ ダメ ──▶ ＿＿＿ を起こす ──▶ ＿＿＿ 番と {"detail": …}
                                └─ 通った ─▶ 探す（第2回）→ 作る（第1回）→ 201 / 200
ブラウザ ◀── 番号と本文 ──── Django
   └─ ＿＿＿（穴③: 何を見て、結果と理由を出し分ける？）
```

<details><summary>答え合わせ</summary>

1. `url_validator`（`URLValidator(schemes=["http", "https"])`）。ダメなら `ValidationError` が起きるので、`try` / `except` で受け止める
2. `HttpError`
3. `400`
4. `res.ok`（番号が 200〜299 か）。成功なら `result` に本文を、失敗なら `error` に `body.detail` を入れる

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: `fetch` は 400 が返ってきたらエラーになると思っていたけど、実は返事が届けば成功扱いで、番号は自分で見る必要があった。

## ✅ できるようになったこと

- [ ] `abc` を送ったときに、Django が SQL を1つも送らずに 400 を返していることを、Network タブとターミナルで見つけて説明できる
- [ ] `ValidationError` をそのまま放っておくと 500 になり、`HttpError(400, …)` に言い換えると 400 になる理由を説明できる
- [ ] `fetch` が 400 でもエラーにならないこと、だから `res.ok` を見て結果と理由を出し分けることを説明できる

## ⏭️ 次の問い（第4回）

今回の 400 は、**`url` が文字列として届いたとき**だけの話です。では、`url` という項目そのものが無い本文 `{}` を送ると、どうなるでしょう？ 画面からは送れないので、ターミナルから送ってみてください。

```sh
curl -s -i -X POST localhost:8001/shorten -H 'Content-Type: application/json' -d '{}'
```

返ってくるのは 400 ではなく **422** で、本文は英語の `"Field required"` です。要件では「Ninja の既定（422）のままにしない。400 と日本語の理由で返す」と決めてあります。

→ **このエラーは、`shorten` 関数の中に入る前に起きています。関数の中の `try` / `except` では受け止められないエラーを、どこで、どうやって 400 に言い換えればいいでしょう？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | ターミナル2（runserver）とターミナル3（`npm run dev`）が止まっていないか。`docker compose ps` で `db` が `running` か |
| **Q2. 何て言ってる？** | ターミナル2の**最後の1行**。Chrome の DevTools の **Console** タブの赤い行 |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`201` 新しく作った / `200` 登録済み / `400` 送ったものがダメ / `422` 本文の形がちがう / `500` Django の中でこわれた → Q2 へ） |
