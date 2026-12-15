# 第4回: url が無い本文を送っても、422 ではなく 400 と日本語の理由が返る

**重要度**: 🟡 よく使う — 「フレームワークが自動で返すエラーの形を、アプリで決めた形にそろえる」は、API を作る仕事のほとんどで一度は出てくるからです。エラーの形が場所によってバラバラだと、画面を作る人や API を使う人が困ります。
**前提**: 第3回（URL の形でなければ、`HttpError(400, …)` で断る）。
**この回で新しく学ぶこと**: **「関数に入る前に起きたエラー」の返し方を差し替える方法**（Ninja の `@api.exception_handler`）。
**書く量**: 2か所、合わせて4行。

> ℹ️ **この回は、画面（React）を変えません。** 画面はいつも `{"url": "…"}` の形で送るので、`url` の無い本文を送ることがそもそもできないからです。そのかわり、Django Ninja が用意している **`/docs` の画面**（Swagger UI）から送って確かめます。API は、自分の画面以外（スマホのアプリ、ほかの会社のプログラム、curl）からも呼ばれます。今日は「自分の画面からは来ないけど、ほかから来るかもしれない入力」を守る回です。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第3回で、`url_validator` が起こした `ValidationError` を、`shorten` の中で**そのまま放っておいたら**、何番が返るのでしたか？ そして、それを 400 にするために何をしましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

**500** です。Ninja が受け止め方を知らないエラーは、Django が「サーバーの中が壊れた」とみなして 500 にします。そこで、`try` / `except` で `ValidationError` を受け止め、Ninja が受け止め方を知っている **`HttpError(400, …)` に言い換えて**起こし直しました。

今回のポイントは、「**Ninja がエラーをどう受け止めて、どんな返事にするか**」を、自分で決めることです。

</details>

---

## ① 今日できるようになること

**`/docs` の画面から、`url` の無い本文 `{}` を送ると、422 と英語の `Field required` ではなく、400 と日本語の理由が返る**ようになります。

```mermaid
flowchart LR
    A["/docs から {} を送る"] -->|今| B["422<br/>{#quot;detail#quot;: [{#quot;type#quot;: #quot;missing#quot;, …<br/>#quot;msg#quot;: #quot;Field required#quot;}]}"]
    A -->|この回のあと| C["400<br/>{#quot;detail#quot;: #quot;本文に文字列の url がありません。…#quot;}"]
```

**今のままだと何が困るか**: 第3回で、`abc` を送ると `{"detail": "url には …"}`（**文字の** detail）が 400 で返るようにしました。ところが `{}` を送ると、番号は **422**、`detail` は**一覧（リスト）**で、中身は英語です。同じ「送ってきたものがダメ」なのに、**入力によって番号も本文の形も違う**のです。

この API を使う人（たとえば、スマホアプリを作る別の人）の気持ちになると、困ることが2つあります。

- **番号がそろっていない**: 「入力がダメなら 400」と覚えて作ると、422 のときに「知らない番号が来た」となって、エラーを出し損ねます。
- **本文の形がそろっていない**: `detail` を文字として画面に出すように作ると、422 のときは一覧が来るので、`[object Object]` のような意味の分からない文字が出ます。

要件（`docs/requirements.md` の「失敗したとき」）でも、「Ninja の既定（422）のままにしない」「本文は、どの場合も `{"detail": "<日本語のメッセージ>"}`」と決めてあります。

**実務では、こんな場面で役立ちます。**

- 会社の API のエラーの形が `{"error": {"code": …, "message": …}}` のように決まっていて、フレームワークの既定の形を、それにそろえる
- 利用者に英語のエラー文を見せたくないので、日本語にそろえる
- エラーの中身（どの項目がどう悪かったか）を、外に出しすぎないように絞る

---

## 🧭 全体の中のいま

今日さわるのは、次の図の2か所（穴①・穴②）です。今回のエラーは、**`shorten` 関数に入る前**に、Ninja の**入口**で起きています。なので、`shorten` の中ではなく、**Ninja の「エラーの受け止め役」**の方を差し替えます。

```mermaid
flowchart LR
    S["/docs の画面<br/>（Swagger UI）"]
    subgraph Django["Django（localhost:8001）"]
        subgraph Ninja["Ninja"]
            IN["(a) 入口: 本文を ShortenIn に<br/>当てはめる"]
            H["(b) エラーの受け止め役<br/>✍️ 穴①: 登録する<br/>✍️ 穴②: 400 で返す"]
            SH["shorten 関数<br/>（第1〜3回）"]
        end
    end
    S -- "POST {}" --> IN
    IN -- "url が無い → NinjaValidationError" --> H
    IN -. "当てはまったときだけ" .-> SH
    H -- "(c) 400 {detail}" --> S
```

> 図の `(a)` `(b)` `(c)` は、③ で見る順番です。`{}` のときは、点線の `shorten` には**一度も入りません**。

---

## 🛠️ 準備（毎回）

今回は画面（ターミナル3）を使いません。ターミナルは2つです。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |

ブラウザで http://localhost:8001/docs を開きます。

---

## ② 完成見本を触る

穴のあるファイルを、見本（タグ `l04-sample`）の中身に一時的に入れ替えます。今回は `api.py` の1つだけです。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l04-sample -- projects/url-shortening-service/shortener/api.py
```

`/docs` の画面で、次のように送ります。

1. 緑の **`POST /shorten`** の行をクリックして開く
2. 右上の **`Try it out`** を押す
3. **Request body** の欄の中身をすべて消して、`{}` と入れる
4. 青い **`Execute`** を押す
5. 下の **Server response** を見る → **Code が `400`**、Response body が **`{"detail": "本文に文字列の url がありません。{\"url\": \"https://…\"} の形で送ってください"}`**

続けて、3 の欄を次のものに変えて、同じように `Execute` してください。どれも **400 と同じ日本語の理由**になります。

| 入れるもの | どこがダメか |
| --- | --- |
| `{"url": null}` | `url` が「無い」という値（文字列ではない） |
| `{"url": 123}` | `url` が数値（文字列ではない） |
| `[]` | 本文が `{…}`（オブジェクト）ではなく、`[…]`（一覧） |

最後に、ちゃんとした `{"url": "https://example.com/l04/a"}` を送ると、これまでどおり **201** です。

> 💡 Code の下に **`Undocumented`**（説明書に無い）と小さく出ます。`/docs` の画面は、`@api.post(…)` の `response=` に登録した番号（200 と 201）だけを「説明書にある番号」として扱います。400 は `HttpError` やエラーの受け止め役から返しているので、説明書には載っていません。動きには影響しません。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

今回は、**ターミナル2（runserver）**に出る行と、**Ninja の中でエラーが通る道**を見ます。

**🤔 先に考える**: `{}` を送ったとき、`shorten` 関数の1行目（第3回で書いた `url_validator(payload.url)`）は実行されると思いますか？ **A. 実行される** / **B. 実行されない**。理由も一言どうぞ。

<details><summary>答え</summary>

**B. 実行されない** です。`shorten(request, payload: ShortenIn)` の `payload` を作るには、本文を `ShortenIn`（`url: str` の形）に当てはめる必要があります。`{}` には `url` が無いので、当てはめに失敗し、`payload` が作れません。`payload` が無いと関数を呼べないので、Ninja は `shorten` を呼ばずに、エラーの受け止め役へ回します。下で実際に確かめます。

</details>

### 見る手順

1. ターミナル2で `Enter` を数回押して、空行を入れておきます。
2. `/docs` から `{}` を `Execute` します。
3. `/docs` から `{"url": "abc"}` を `Execute` します（第3回の 400）。

**ターミナル2**には、こう出ます。

```
1回目（{}）:
Bad Request: /shorten
"POST /shorten HTTP/1.1" 400 …

2回目（{"url": "abc"}）:
Bad Request: /shorten
"POST /shorten HTTP/1.1" 400 …
```

どちらも **SQL は出ず、400** です。ターミナルだけでは、2つの違いは分かりません。違いは、**エラーが起きた場所**です。

| | `{}` | `{"url": "abc"}` |
| --- | --- | --- |
| 本文を `ShortenIn` に当てはめる | ❌ 失敗（`url` が無い） | ✅ 成功（`url` は文字列） |
| `shorten` 関数に入る | 入らない | 入る |
| エラーを起こすのはだれ | **Ninja**（`NinjaValidationError`） | **自分のコード**（`HttpError`、第3回） |
| 400 にしているのはだれ | **今回の受け止め役**（穴①②） | Ninja の `HttpError` の受け止め役（最初からある） |

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant S as /docs の画面
    participant IN as Ninja の入口
    participant H as エラーの受け止め役
    participant SH as shorten 関数
    S->>IN: POST /shorten {"…"}
    Note over IN: 本文を ShortenIn（url: str）に当てはめる
    alt {} のとき（url が無い）
        IN->>H: NinjaValidationError を渡す
        Note over H: 登録された受け止め役を探す（穴①）
        H-->>S: 400 {"detail": "本文に文字列の url が…"}（穴②）
    else {"url": "abc"} のとき
        IN->>SH: payload を渡して呼ぶ
        SH->>H: HttpError(400, "url には …") を起こす（第3回）
        H-->>S: 400 {"detail": "url には …"}
    end
```

> 📇 **ステータスコード 422** — 正式名称: **422 Unprocessable Content**（HTTP のステータスコード）
> かみくだくと: 「JSON としては読めたけど、**中身の形が決まりに合わない**ので処理できません」という返事の番号です。
> 似た言葉との違い: 400 Bad Request = 「送ってきたものがダメ」全般。422 = その中でも「読めたけど中身の形が違う」に絞った番号。どちらも 4xx（送った側の問題）です。Django Ninja や FastAPI は、本文の形が違うときに 422 を返すのが既定です。
> この教材では: 要件で「入力がダメなら、どれも 400 にそろえる」と決めてあるので、422 は使いません。どちらが正しいということはなく、**API の中でそろっていること**が大事です。根拠: https://developer.mozilla.org/ja/docs/Web/HTTP/Status/422

見終わったら、ファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py
```

`git status` で何も出なければ、戻っています。戻ったら、`/docs` からもう一度 `{}` を送ってみてください。**422 と英語の `Field required`** に戻っています。

---

## ④ 分解して作り直す

穴は ① → ② の順に埋めます。今回も、**穴①を埋めて動かすと、穴②が必要な理由をエラーが教えてくれる**ように作ってあります。

穴の状態の `api.py` には、受け止め役の関数 `validation_error_to_400` が、**中身が空のまま**（`raise NotImplementedError(…)`）置いてあります。この関数を、穴①で「受け止め役として登録」し、穴②で「何を返すか」を書きます。

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① 登録する<br/>NinjaValidationError を<br/>この関数で受け止める"] --> B["穴② 返事を作る<br/>400 と日本語の理由"]
```

---

### チャンク①: 穴① — 受け止め役として登録する（`shortener/api.py`）

**🤔 先に考える**: `api.py` の上の方には、第3回で書いた `from django.core.exceptions import ValidationError` があります。今回受け止めたい Ninja のエラーも、名前は **`ValidationError`** です。同じ名前のものを2つ読み込むと、どうなると思いますか？ **A. 両方使える** / **B. あとから読み込んだ方で上書きされて、片方が使えなくなる**

<details><summary>答え</summary>

**B** です。Python では、名前は1つの物にしか付けられません。あとから `from ninja.errors import ValidationError` と書くと、`ValidationError` という名前は Ninja の方を指すようになり、第3回の `except ValidationError:`（Django の方を受け止めたかった）が、**Ninja の方を受け止めようとする**ようになってしまいます。そこで、Ninja の方には **`as`** で別の名前（`NinjaValidationError`）を付けて読み込みます。

</details>

ここで使う登録の仕方は、この回で**初めて**出てきます。なので、**完成した2行を見て、手で打ちます**（コピペはしないでください）。打つ前に、下の 🔬 の分解表を読みます。

**🎯 書くもの**: `shortener/api.py` の2か所です。

1. 上の方の `# ✍️ 第4回 穴①: この下の行の、さらに下に import を1行` の、2行下（`from ninja.errors import HttpError` の次の行）に、Ninja の `ValidationError` を `NinjaValidationError` という名前で読み込む1行。書いたら、`# ✍️ 第4回 穴①` のコメント行と、その上の空行は消してください
2. `# ✍️ 第4回 穴①: この下に1行書く` の代わりに、すぐ下の関数 `validation_error_to_400` を「`NinjaValidationError` が起きたときの受け止め役」として登録する1行

**🔬 1行ずつ分解**（打つ前に読む）

```python
from ninja.errors import ValidationError as NinjaValidationError
```

```python
@api.exception_handler(NinjaValidationError)
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `ninja.errors` | Ninja のエラー集 | Ninja が使うエラーの置き場所。第3回の `HttpError` もここにある | ― |
| `ValidationError`（Ninja の方） | バリデーションエラー（`ninja.errors.ValidationError`） | 「本文やパラメータを、決めた形（`ShortenIn` など）に当てはめられなかった」ときに Ninja が起こすエラー | Django の `ValidationError`（第3回）とは**別物**。名前が同じだけ |
| `as NinjaValidationError` | 別名を付ける（import … as） | 読み込んだものに、このファイルの中だけで使う別の名前を付ける | 付けないと、第3回の `ValidationError`（Django の方）と名前がぶつかる（🤔 の答え。🧪 で試します） |
| `@api.exception_handler(…)` | 例外ハンドラーの登録（デコレータ） | 「`(…)` のエラーが起きたら、すぐ下の関数を呼んで返事を作って」と、`api`（Ninja）に登録する | 無いと、Ninja は最初から持っている受け止め役を使い、422 と英語の一覧を返す（今の動き） |

> 📇 **例外ハンドラー** — 正式名称: **exception handler**
> かみくだくと: 「**このエラーが起きたら、こう返事をする**」を決めた係です。エラーの受け止め役。
> 似た言葉との違い: `try` / `except`（第3回）は、**自分の関数の中**で起きたエラーを、その場で受け止めます。例外ハンドラーは、**API 全体**で起きたそのエラーを、どこで起きても1か所でまとめて受け止めます。自分の関数より前（Ninja の入口）で起きるエラーは `try` / `except` では届かないので、例外ハンドラーを使います。
> Ninja の中: Ninja は最初から、`HttpError` 用（`{"detail": 理由}` で返す。第3回で使った）と `ValidationError` 用（422 と一覧で返す。今の動き）の受け止め役を持っています。`@api.exception_handler` で登録すると、**最初からある受け止め役と差し替わります**。
> 根拠: https://django-ninja.dev/guides/errors/

> 📇 **デコレータ** — 正式名称: **decorator**（`@` で始まる行）
> かみくだくと: すぐ下の関数に「**ラベルを貼って、だれかに登録する**」書き方です。
> この教材では: 第1回からずっと使っている `@api.post("/shorten", …)` も同じ仲間です。`@api.post` は「`POST /shorten` が来たら、この関数を呼んで」、`@api.exception_handler` は「このエラーが起きたら、この関数を呼んで」と、どちらも `api` に登録しています。

**✍️ 自分で書く**: 上の2行を、分解表を見ながら手で打ちます。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from django.http import HttpRequest, HttpResponse
 from ninja import NinjaAPI, Schema, Status
-
-# ✍️ 第4回 穴①: この下の行の、さらに下に import を1行（Ninja の ValidationError に別名を付ける）
 from ninja.errors import HttpError
+from ninja.errors import ValidationError as NinjaValidationError
 from pydantic import ConfigDict
```

```diff
 
-# ✍️ 第4回 穴①: この下に1行書く（この関数を、NinjaValidationError の受け止め役として登録する）
+@api.exception_handler(NinjaValidationError)
 def validation_error_to_400(request: HttpRequest, exc: Exception) -> HttpResponse:
```

`from ninja.errors import …` が2行に分かれているのは、ruff の決まり（`as` で別名を付ける import は、別の行に書く）に合わせたものです。

</details>

**▶️ 確かめる**: 保存して、`/docs` から `{}` を `Execute` します。

- **Code**: **`500`** です。422 ではなくなりました。
- **Response body**: 長い HTML（Django のエラー画面）です。中の `<title>` に **`NotImplementedError at /shorten`** と書いてあります。
- **ターミナル2の最後の方**: 次の行が出ます。

```
NotImplementedError: ✍️ 第4回 穴② がまだ空です
```

**422 が 500 に変わったのは、前に進んだ証拠です。** Ninja が、最初からある受け止め役（422 を返す係）ではなく、**登録した `validation_error_to_400` を呼んだ**からです。その関数の中身がまだ空（`raise NotImplementedError`）なので、500 になりました。次の穴②で中身を書きます。

> `{"url": "abc"}` を送ると、これまでどおり 400（第3回の理由）です。今回登録したのは `NinjaValidationError` の受け止め役だけで、`HttpError` の受け止め役は変えていないからです。

**🔎 答えの見つけ方**: 「自分の書いた受け止め役が、本当に呼ばれているか」を確かめたいときは、今のように**わざと中身を空（`raise`）にして、エラーの文が変わるか**を見ると確実です。呼ばれていなければ、422 のまま変わりません。

**📖 しくみ**

- **何をしているか**: Ninja に、「`NinjaValidationError` が起きたら、最初からある受け止め役ではなく、`validation_error_to_400` を呼んで返事を作って」と登録しています。
- **なぜ必要か**: `{}` のエラーは、`shorten` 関数に入る**前**の、Ninja の入口で起きます。自分の関数の中の `try` / `except` は、自分の関数の中で起きたエラーしか受け止められないので、届きません。入口で起きたエラーの返し方を変えるには、Ninja の受け止め役そのものを差し替えるしかありません。
- **どういう原理で動くか**: Ninja は、`POST /shorten` が来ると、まず本文を JSON として読み、`ShortenIn` に当てはめようとします。当てはまらなければ `NinjaValidationError` を起こします。Ninja は、エラーが起きると「このエラーの種類に登録された受け止め役」を一覧から探して呼び、その関数が返した返事を、そのままブラウザへ返します。Ninja は起動時に、`HttpError` と `ValidationError` の受け止め役を一覧に入れておきます。`@api.exception_handler(NinjaValidationError)` は、ファイルが読み込まれたときに、この一覧の `ValidationError` の欄を、自分の関数で上書きします。

---

### チャンク②: 穴② — 400 と日本語の理由を返す（`shortener/api.py` の `validation_error_to_400`）

**🤔 先に考える**: 第3回では、`raise HttpError(400, "…")` で 400 を返しました。受け止め役の関数の中でも、`raise HttpError(400, "…")` と書けば 400 になると思いますか？ **A. なる** / **B. ならない**

<details><summary>答え</summary>

**B. ならない** です（500 になります）。`HttpError` を 400 にしてくれるのは、**Ninja の `HttpError` の受け止め役**でした。ところが今は、もう受け止め役の**中**にいます。受け止め役の中で起きたエラーは、もう一度受け止め役に回されることはなく、そのまま Django まで落ちて 500 になります（チャンク①の `NotImplementedError` と同じ）。

なので、受け止め役は、エラーを起こすのではなく、**返事（`HttpResponse`）を自分で作って `return` します**。返事を作るのには、Ninja の `api.create_response(…)` を使います。

</details>

**🎯 書くもの**: `# ✍️ 第4回 穴②: ここを書く（2行）` と、その下の `raise NotImplementedError(…)` の行を消して、次の2行を書きます。

1. 日本語の理由を作って、`detail` という名前を付ける
2. `api.create_response` で、本文 `{"detail": detail}`・番号 400 の返事を作って返す

**✍️ 自分で書く**（穴うめ）: `___` を埋めます。理由の文は、自分の言葉に変えてもかまいません（要件: 「何がダメだったのかが利用者に分かる日本語」）。

```python
    detail = '本文に文字列の url がありません。{"url": "https://…"} の形で送ってください'
    return api.create_response(request, {"___": detail}, status=___)
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `{"___": detail}` | 要件の「エラーの本文は、どの場合も `{"…": "<日本語のメッセージ>"}`」。第3回の 400 の本文と同じ項目名 |
| `status=___` | 要件で決めた、入力がダメなときの番号 |

> 文字列を `'…'`（シングルクォート）で囲んでいるのは、中に `"`（ダブルクォート）が入っているからです。`"…"` で囲むと、中の `"` で文字列が終わってしまいます。

<details><summary>ヒント1: 使う部品の名前</summary>

`detail`、`400`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 def validation_error_to_400(request: HttpRequest, exc: Exception) -> HttpResponse:
     """本文の形が違う（url が無い・文字列でない）とき、422 ではなく 400 と日本語の理由で返す。"""
-    # ✍️ 第4回 穴②: ここを書く（2行）。下の raise の行は、書き終えたら消す
-    raise NotImplementedError("✍️ 第4回 穴② がまだ空です")
+    detail = '本文に文字列の url がありません。{"url": "https://…"} の形で送ってください'
+    return api.create_response(request, {"detail": detail}, status=400)
```

</details>

**▶️ 確かめる**: 保存して、`/docs` から `{}`、`{"url": null}`、`{"url": 123}`、`[]` を順に `Execute` します。

- どれも **Code `400`**、Response body は **`{"detail": "本文に文字列の url がありません。…"}`**
- `{"url": "abc"}` は、第3回の理由（`url には http:// か …`）で 400
- `{"url": "https://example.com/l04/b"}` は 201

テストも動かしてみましょう。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

→ **16 passed** と出れば完成です（第4回で足したテスト5つも通ります）。

**🔎 答えの見つけ方**: `create_response` のような「Ninja が用意している道具」の名前と使い方は、Ninja のドキュメントのエラーのページ（https://django-ninja.dev/guides/errors/ ）の例に、そのまま出てきます。困ったら、**やりたいこと（「エラーの返し方を変えたい」）でドキュメントの目次を探す**と見つかります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `detail = '…'` | 代入 | 返す理由の文に名前を付ける | 1行に書くと長すぎて、ruff が注意（`E501`）を出すので、分けている |
| `api.create_response(…)` | レスポンスを作る（`NinjaAPI.create_response`） | Ninja のやり方で、Python の値を JSON の返事（`HttpResponse`）に変える | 自分で `HttpResponse(…)` を作ると、JSON への変換や文字コードの指定を自分で書くことになる |
| `request` | リクエスト | 届いたリクエスト。返事を作るときに、Ninja が使う | ― |
| `{"detail": detail}` | 本文 | 第3回の `HttpError` の本文と、同じ形にそろえる | 違う項目名にすると、画面（第3回の `body.detail`）が理由を読めなくなる |
| `status=400` | ステータスコード | 返事の番号 | 書かないと 200 になり、「成功」と勘違いされる |
| `return` | 戻り値 | 作った返事を Ninja に渡す。Ninja はそれをそのままブラウザへ返す | `raise` にすると 500（🤔 の答え） |

**📖 しくみ**

- **何をしているか**: `NinjaValidationError` が起きたときの返事を、「400、本文は `{"detail": "<日本語の理由>"}`」に決めて、Ninja に渡しています。
- **なぜ必要か**: Ninja の既定の受け止め役は、422 と、英語の細かい一覧（どの項目の、何が悪いか）を返します。これは、API を作っている人が原因を調べるのには便利ですが、要件で決めた「400、`detail` は日本語の文字」とは形が違います。自分で返事を作ることで、第3回の 400 と、番号も本文の形もそろいます。
- **どういう原理で動くか**: Ninja は、登録された受け止め役を呼ぶとき、`request`（届いたリクエスト）と `exc`（起きたエラー）の2つを渡します。受け止め役は、それを使って返事を作り、`return` します。`api.create_response` は、`{"detail": …}` という Python の辞書を JSON の文字列に変え、`Content-Type: application/json` を付け、指定された番号の `HttpResponse` を作ります。Ninja は、受け止め役が返した返事を、そのままブラウザへ返します。今回は `exc`（どの項目が、どう悪かったかの一覧）を使っていません。`url` 1つしか項目が無いので、「文字列の `url` が無い」という1つの文で、どの場合も説明できるからです。

---

### 🧪 壊してみる（チャンク①の名前で）

`shortener/api.py` の穴①の登録の行を、次のように **`Ninja` を消して**保存します。

```python
@api.exception_handler(ValidationError)
```

**予想**: `/docs` から `{}` を送ると、どうなると思いますか？ **A. 400（日本語）のまま** / **B. 422（英語）に戻る**

<details><summary>結果</summary>

**B. 422** に戻ります。この `ValidationError` は、上で読み込んだ **Django の方**（`django.core.exceptions.ValidationError`、第3回で使ったもの）を指しています。Ninja は「Django の `ValidationError` が起きたら、この関数を呼ぶ」と登録しただけで、**Ninja の `ValidationError` の受け止め役は、最初からあるもの（422）のまま**です。

名前が同じでも、**どこから読み込んだかで別物**です。だから、穴①で `as NinjaValidationError` と別の名前を付けて、どちらを指しているかを、名前で分かるようにしました。

</details>

確かめたら、`@api.exception_handler(NinjaValidationError)` に**戻して保存**してください。

---

## ⑤ 画面で確かめる

穴を2つとも埋めたら、② で見本を触ったときと同じことを、自分で書いたコードで確かめます。

1. `/docs` から `{}` → **400** と日本語の理由
2. `{"url": null}`、`{"url": 123}`、`[]` → どれも **400** と同じ日本語の理由
3. `{"url": "abc"}` → **400** と第3回の理由
4. `{"url": "https://example.com/l04/c"}` → **201**
5. React の画面（http://localhost:5174 、ターミナル3で `npm run dev`）で `abc` と正しい URL を試し、**第3回と同じ動き**のままであること（今回の変更で、画面が壊れていないこと）
6. テストを動かす

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 16 passed
```

7. 見本と見比べる → 違いが**無い**（または、コメントと理由の文だけ）なら完成です

```sh
# リポジトリ直下で
git diff l04-sample -- projects/url-shortening-service/shortener/api.py
```

---

## ✏️ 自分で地図を描く

今回も、**箱の数だけ**を決めた地図です。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
/docs ──POST /shorten {}──▶ Ninja の入口（本文を ShortenIn に当てはめる）
                              │
                              ├─ 当てはまらない ─▶ ＿＿＿ が起きる
                              │                     └─▶ ＿＿＿（穴①: 何で登録した受け止め役？）
                              │                           └─▶ ＿＿＿（穴②: 何で返事を作る？）──▶ 400
                              └─ 当てはまる ────▶ shorten 関数（第3回: ＿＿＿ で 400 / 第1・2回: 201 / 200）
```

<details><summary>答え合わせ</summary>

1. `NinjaValidationError`（`ninja.errors.ValidationError`）
2. `@api.exception_handler(NinjaValidationError)` で登録した `validation_error_to_400`
3. `api.create_response(request, {"detail": …}, status=400)`
4. `url_validator` と `HttpError(400, …)`

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: エラーはぜんぶ自分の関数の中で `try` / `except` すれば受け止められると思っていたけど、実は関数に入る前に起きるエラーがあって、それはフレームワークの受け止め役を差し替える必要があった。

## ✅ できるようになったこと

- [ ] `{}` を送ったときに、`shorten` 関数に入る前にエラーが起きていることを説明できる
- [ ] `try` / `except` と例外ハンドラーの違い（どこで起きたエラーを受け止めるか）を説明できる
- [ ] Django の `ValidationError` と Ninja の `ValidationError` が別物であること、`as` で別名を付ける理由を説明できる

## ⏭️ 次の問い（第5回）

ここまでで、入力がダメなときの受け入れ条件はそろいました。次は、**うまくいったとき**の返事をもう一度よく見ます。`/docs` で、新しい URL を送ったときの Response body の `createdAt` と `updatedAt` を見てください。

```json
"createdAt": "2026-12-15T12:24:47.811Z",
"updatedAt": "2026-12-15T12:24:47.812Z"
```

要件では「`2021-09-01T12:00:00Z` の形（**秒まで、小数なし**）で、**作った直後は同じ値**」と決めてあります。ところが今は、秒の後ろに `.811` のような小数が付いていて、`createdAt` と `updatedAt` が 0.001 秒ずれることもあります。

→ **この小数は、どこで付いて、どうすれば消せるでしょう？ そして、同じ瞬間に作ったはずの2つの日時が、なぜずれるのでしょう？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | ターミナル2（runserver）が止まっていないか。`docker compose ps` で `db` が `running` か |
| **Q2. 何て言ってる？** | ターミナル2の**最後の1行**。`/docs` の Response body |
| **Q3. 呼んだら返事は来る？** | `/docs` の Code（`201` 新しく作った / `200` 登録済み / `400` 送ったものがダメ / `422` 受け止め役が登録されていない → 穴① / `500` 受け止め役の中でこわれた → 穴②） |
