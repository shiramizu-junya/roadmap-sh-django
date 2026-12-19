# 第6回: URL は2048文字まで（超えたら「長すぎる」と分かる理由で 400）、勝手な項目は無視される

**重要度**: 🔴 毎日使う。「どこまでなら通すか」の**境目（境界値）**をテストで確かめることは、入力を受け取る API ならどこでもやります。もう一つ、**「もう動いている」ものを、テストでどう守るか**も、既存のコードに手を入れる仕事では毎日出てきます。
**前提**:
- 第3回: `url_validator` で URL の形を確かめ、ダメなら `HttpError(400, …)`
- 第4回: `/docs`（Swagger UI）から本文を送る
**この回で新しく学ぶこと**:
- **境界値のテスト**: ちょうど上限は通り、1つ超えたら断られることを確かめる
- **すぐ通ってしまったテストを疑う**: なぜ通ったのかを調べ、本当に落ちることがあるのかを試す
**書く量**: 4か所、合わせて10行（テスト8行、`api.py` 2行）。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第5回で、`createdAt` と `updatedAt` が 0.001 秒ずれることがありました。原因は何でしたか？ また、それを防ぐために、`save()` の中で何を「1回だけ」にしましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

`auto_now_add` と `auto_now` が、**それぞれ別々に時計を読んでいた**ことが原因でした。`save()` の中で、**時計を読むのを1回だけ**にしました（`now = timezone.now().replace(microsecond=0)`）。その1つの値を、2つの列に入れています。小数を切り捨てるだけでは、秒の変わり目をまたいだときのずれは防げませんでした。

</details>

---

## ① 今日できるようになること

**2049文字の URL を送ると、「url が長すぎます。2048 文字までにしてください」という理由で 400 が返ります。2048文字ちょうどなら 201 です。`{"url": "…", "foo": 1, "shortCode": "mine"}` を送っても、`foo` と `shortCode` は無視されます。この2つを、テストで確かめます。**

```mermaid
flowchart LR
    A["今<br/>2049文字 → 400<br/>「http:// か https:// で始まる URL を…」<br/>テスト: 無い"] -->|この回のあと| B["2049文字 → 400<br/>「url が長すぎます。2048 文字までに…」<br/>テスト: 2048 / 2049 / 勝手な項目"]
```

**今のままだと何が困るか**:

- **理由が間違っている**: 2049文字の URL が `https://` で始まっていても、「`http://` か `https://` で始まる URL を入れてください」と言われます。利用者は `https://` で始めているので、何を直せばいいのか分かりません。要件の「**何がダメだったのかが利用者に分かる日本語**」を守れていません。
- **テストが無い**: 「2048文字まで」「勝手な項目は無視」は、今は**たまたま**動いています（なぜ動いているかは ③ と ④ で見ます）。テストが無いと、だれかがコードを変えて壊しても、気づけません。

**実務では、こんな場面で役立ちます。**

- 名前は50文字まで、数量は1〜99個まで、のような「上限・下限」を、**ちょうどの値と、1つ外れた値**でテストする
- 画面やほかのシステムが、決めていない項目を送ってきても、エラーにせずに無視する（逆に、勝手な値を保存しない）
- 古いコードに、「今の動き」を守るテストを先に足してから、手を入れる

---

## 🧭 全体の中のいま

今日さわるのは、次の図の4か所（穴①〜④）です。今回は、**テストを書くのが中心**です。`api.py` は2行だけ足します。画面（React）は変えません。

```mermaid
flowchart LR
    subgraph テスト["テスト（shortener/tests/test_shorten.py）"]
        T1["2048 / 2049 のテスト<br/>✍️ 穴①: 確かめる組<br/>✍️ 穴②: ちょうど N 文字の URL を作る"]
        T2["勝手な項目のテスト<br/>✍️ 穴④"]
    end
    subgraph Django["Django（localhost:8001）"]
        S["ShortenIn（本文の形）<br/>shortener/api.py<br/>（変えない）"]
        N["shorten()<br/>shortener/api.py<br/>✍️ 穴③: 長すぎたら 400"]
        V["url_validator<br/>（第3回）"]
    end
    DB[("MySQL")]
    T1 -- "POST {url: 2048 / 2049 文字}" --> S
    T2 -- "POST {url, foo, shortCode}" --> S
    S -- "(a) url だけ取り出す" --> N
    N -- "(b) 長さ → 形の順に調べる" --> V
    N -- "(c) INSERT" --> DB
```

> 図の `(a)` `(b)` `(c)` は、③ で見る順番です。

---

## 🛠️ 準備（毎回）

いつもの3つのターミナルです。今回は、マイグレーションはありません。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` |

ブラウザで http://localhost:5174 を開きます。

**長い URL の作り方**: 2049文字の URL を手で打つのは無理なので、Chrome の開発者ツール（`Cmd + Option + I`）の **Console** タブで作ります。次の2行を打つと、2049文字の URL が**クリップボードにコピー**されます。

```js
const h = "https://example.com/l06/";
copy(h + "a".repeat(2049 - h.length));
```

> 💡 Console に初めて貼り付けようとすると、「`allow pasting` と打ってください」という警告が出ることがあります。そのときは、言われたとおり `allow pasting` と打ってから、もう一度貼り付けてください（自分で打つ分には出ません）。
> `copy(…)` は、Chrome の Console だけで使える道具です。画面のプログラムからは使えません。

---

## ② 完成見本を触る

穴のある `api.py` を、見本（タグ `l06-sample`）の中身に一時的に入れ替えます。今回、画面から確かめられる違いは `api.py` だけです。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l06-sample -- projects/url-shortening-service/shortener/api.py
```

ブラウザで、次の3つを確かめてください。

1. 🛠️ の2行で、**2049文字**の URL をコピーし、入力欄に貼って「短くする」を押す。**赤い枠に「url が長すぎます。2048 文字までにしてください」** と出る
2. Console で `copy(h + "a".repeat(2048 - h.length))`（**2048文字**）を打ち、入力欄を空にして貼って押す。結果が出る（Network タブの `POST` は **201**）
3. http://localhost:8001/docs を開き、`POST /shorten` →「Try it out」で、本文を次のようにして「Execute」を押す

```json
{"url": "https://example.com/l06/extra", "foo": 1, "shortCode": "mine"}
```

→ **201** が返り、Response body の `shortCode` は `mine` では**なく**、ランダムな6文字。`foo` はどこにも出てこない

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

今回は、**ターミナル2（runserver）**に出るものを見ます。2049文字のときと、勝手な項目を送ったときで、どこまで処理が進んだかを見比べます。

**🤔 先に考える**: 2049文字の URL を送ったとき、MySQL には何か問い合わせ（SQL）が行くと思いますか？ **A. 行く（保存しようとして、MySQL に断られる）** / **B. 行かない（Django が先に断る）**

<details><summary>答え</summary>

**B** です。`shorten()` の最初で長さを調べて、そこで 400 を返すので、MySQL には何も問い合わせません。下で、実際に SQL の行が出ないことを確かめます。

</details>

### 見る手順

1. ターミナル2で `Enter` を数回押して、空行を入れておきます。
2. 画面で、2049文字の URL をもう一度送ります。ターミナル2に出るのは、次の1行**だけ**です。`SELECT` も `INSERT` もありません。

```
Bad Request: /shorten
```

3. もう一度空行を入れて、`/docs` から `{"url": "https://example.com/l06/extra2", "foo": 1, "shortCode": "mine"}` を送ります。`INSERT` の行を探し、`VALUES (…)` を見ます。

```
(0.002) INSERT INTO `shortener_shorturl` (`url`, `short_code`, `created_at`, `updated_at`) VALUES ('https://example.com/l06/extra2', 'Kp3aZq', '2026-12-16 14:10:05', '2026-12-16 14:10:05'); …
```

列は `url`・`short_code`・`created_at`・`updated_at` の4つで、**`foo` の列はありません**。`short_code` も、送った `mine` ではなく、`make_code()` が作ったランダムな値です。

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as ブラウザ / /docs
    participant S as ShortenIn（本文の形）
    participant N as shorten()（api.py）
    participant DB as MySQL
    B->>S: POST {"url": "…2049文字…"}
    S->>N: payload.url（文字列）
    Note over N: 長さを調べる（穴③）<br/>2049 > 2048 なので、ここで断る
    N-->>B: 400 {"detail": "url が長すぎます。…"}
    B->>S: POST {"url": "…/extra2", "foo": 1, "shortCode": "mine"}
    Note over S: url だけ受け取る。<br/>foo と shortCode は捨てる
    S->>N: payload.url だけ
    N->>DB: INSERT（short_code は make_code() の値）
    N-->>B: 201 {"shortCode": "Kp3aZq", …}
```

> 📇 **境界値（きょうかいち）** — 正式名称: **境界値分析（Boundary Value Analysis）**
> かみくだくと: 「ここまでは OK、ここからはダメ」の**境目の両側**の値です。2048文字までなら、境界値は **2048（OK の最後）と 2049（ダメの最初）**です。
> なぜ境目を調べるのか: 間違いは、境目に集まるからです。`>`（より大きい）と `>=`（以上）を書き間違えると、2048文字だけが変わります。10文字や5000文字では、どちらで書いても同じ結果になるので、間違いに気づけません。
> この教材では: 要件の「2048文字ちょうどは 201、2049文字の URL は 400」が、そのまま境界値のテストになっています。

見終わったら、`api.py` を穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py
```

`git status` で何も出なければ、戻っています。

戻したら、画面で**2049文字**の URL をもう一度送ってみてください。**400 にはなります**が、赤い枠の理由は、こうです。

```
url には http:// か https:// で始まる URL を入れてください
```

`https://` で始めているのに、「`https://` で始まる URL を…」と言われました。**断ってはいるけれど、理由が違います。** これを、穴③で直します。その前に、穴①②で、今の動きを守るテストを書きます。

---

## ④ 分解して作り直す

穴は ① → ② → ③ → ④ の順に埋めます。

まず、穴の状態で、テストを動かしてみます。

```sh
# projects/url-shortening-service/ で
uv run pytest -rs
```

```
SKIPPED [1] shortener/tests/test_shorten.py:174: got empty parameter set for (length, status)
FAILED shortener/tests/test_shorten.py::test_urlのほかの項目やshortCodeを送っても無視される - NotImplementedError: ✍️ 第6回 穴④ がまだ空です
1 failed, 18 passed, 1 skipped
```

- `SKIPPED`（飛ばした）: 2048 / 2049 のテストは、**確かめる組が1つも無い**ので、動かされずに飛ばされました。これが穴①です。`-rs` は「飛ばした理由も出して」という指定です
- `FAILED`: 勝手な項目のテストは、中身が空です。これが穴④です

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① 確かめる組<br/>2048→201, 2049→400"] --> B["穴② ちょうど N 文字の<br/>URL を作る"] --> C["穴③ api.py<br/>長すぎたら 400"] --> D["穴④ 勝手な項目は<br/>無視される"]
```

---

### チャンク①: 穴① — 確かめる組を書く（`test_shorten.py` の `parametrize`）

**🤔 先に考える**: 「2048文字まで OK」を確かめるのに、**一番少ない数**で、**一番間違いを見つけやすい**長さを2つ選ぶとしたら、どれにしますか？ **A. 100 と 5000** / **B. 2047 と 2048** / **C. 2048 と 2049**

<details><summary>答え</summary>

**C** です（📇 境界値）。2048 は「OK の最後」、2049 は「ダメの最初」です。A では、`>` と `>=` を書き間違えても見つけられません。B は、どちらも OK の側なので、「ダメ」の方を確かめていません。

</details>

`@pytest.mark.parametrize` は、第3回と第4回のテストで見ました。1つのテストを、**組の数だけ**、値を変えて動かす書き方です。今回は、値が2つ（長さと、返ってくるはずのステータス）なので、**組（タプル）**で書きます。

**🎯 書くもの**: `# ✍️ 第6回 穴①` の行の代わりに、`(長さ, ステータス)` の組を2行書きます。書いたら、`# ✍️ 第6回 穴①` のコメント行は消してください。

**✍️ 自分で書く**（穴うめ）: `___` を埋めます。

```python
@pytest.mark.parametrize(
    ("length", "status"),
    [
        (___, ___),  # ちょうど上限は通る
        (___, ___),  # 1文字でも超えたら断る
    ],
)
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| 左の `___` | 文字数（🤔 の答え） |
| 右の `___` | そのときに返ってくるはずのステータスコード。要件の受け入れ条件「2048文字ちょうどの URL は…、2049文字の URL は…」 |

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     ("length", "status"),
     [
-        # ✍️ 第6回 穴①: ここを書く（2行。(長さ, 返ってくるはずのステータス) の組を2つ）
+        (2048, 201),  # ちょうど上限は通る
+        (2049, 400),  # 1文字でも超えたら断る
     ],
 )
```

</details>

**▶️ 確かめる**: `uv run pytest -rs` を動かします。

```
FAILED shortener/tests/test_shorten.py::test_URLは2048文字までで1文字でも超えると400[2048-201] - NotImplementedError: ✍️ 第6回 穴② がまだ空です
FAILED shortener/tests/test_shorten.py::test_URLは2048文字までで1文字でも超えると400[2049-400] - NotImplementedError: ✍️ 第6回 穴② がまだ空です
```

- `SKIPPED` が消え、テストが**2回**動きました。テスト名の後ろの `[2048-201]` と `[2049-400]` が、どの組で動いたかの印です
- どちらも、テストの最初の `make_url(length)` で止まっています。次は穴②です

**🔎 答えの見つけ方**: `got empty parameter set`（組が空）と出たら、`parametrize` のリストに何も入っていません。テスト名の `[…]` を見ると、どの組で落ちたのかが分かります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `("length", "status")` | 引数の名前の組 | 組の1つ目を `length`、2つ目を `status` という名前で、テストの関数に渡す | 名前が関数の引数（`length: int, status: int`）と違うと、pytest がエラーにする |
| `(2048, 201)` | タプル | 1回目は `length=2048, status=201` で動かす | ― |
| `(2049, 400)` | タプル | 2回目は `length=2049, status=400` で動かす | ― |

**📖 しくみ**

- **何をしているか**: 「長さ」と「返ってくるはずのステータス」の組を2つ書き、同じテストを2回、値を変えて動かしています。
- **なぜ必要か**: 「2048 で 201」と「2049 で 400」は、やることがまったく同じです（URL を作る → 送る → ステータスを見る）。テストを2つ書き写すより、組だけを並べた方が、何を確かめているかが一目で分かります。
- **どういう原理で動くか**: pytest は、テストを集めるときに `@pytest.mark.parametrize` を見て、リストの組の数だけ、テストを作ります。組が0個なら、テストを作れないので「飛ばした」（`SKIPPED`）にします。根拠: https://docs.pytest.org/en/stable/how-to/parametrize.html

---

### チャンク②: 穴② — ちょうど N 文字の URL を作る（`test_shorten.py` の `make_url`）

**🤔 先に考える**: `"https://example.com/"` の後ろに `a` を並べて、**全体で 2048 文字**の URL を作ります。`a` は何個並べればいいでしょう？ **A. 2048 個** / **B. 2048 個から、`"https://example.com/"` の文字数を引いた数**

<details><summary>答え</summary>

**B** です。`"https://example.com/"` は20文字なので、`a` は 2028 個です。A にすると、全体は 2068 文字になってしまいます。数え間違えないように、「20」と手で書かずに、`len("https://example.com/")` で数えさせます。

</details>

**🎯 書くもの**: `make_url` の中の `# ✍️ 第6回 穴②` と `raise NotImplementedError(…)` の2行の代わりに、次の2行を書きます。

1. `"https://example.com/"` に `head` という名前を付ける
2. `head` の後ろに、`a` を「`length` から `head` の文字数を引いた数」だけ並べたものを返す

<details><summary>ヒント1: 使う部品の名前</summary>

`len(…)`（文字数を数える）、`"a" * 個数`（`a` を個数だけ並べた文字列になる）、`+`（文字列をつなげる）、`return`

</details>

<details><summary>ヒント2: 骨組み</summary>

```python
    head = "https://example.com/"
    return head + "a" * (___ - ___)
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     """ちょうど length 文字の URL を作る（https://example.com/ の後ろを a で埋める）。"""
-    # ✍️ 第6回 穴②: ここを書く（2行）
-    raise NotImplementedError("✍️ 第6回 穴② がまだ空です")
+    head = "https://example.com/"
+    return head + "a" * (length - len(head))
 
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
1 failed, 20 passed
```

**2048 / 2049 のテストは、2つとも通りました。** 落ちているのは、穴④の1つだけです。

……でも、ちょっと待ってください。`api.py` の穴③は、**まだ空**です。長さを調べる行は、どこにもありません。それなのに、2049文字のテストは **400 で通りました**。

**🤔 先に考える**: 長さを調べる行が無いのに、2049文字の URL を 400 で断っているのは、だれでしょう？ ③ の最後に画面で見た理由（「`http://` か `https://` で始まる…」）が手がかりです。

<details><summary>答え</summary>

第3回の **`url_validator`**（Django の `URLValidator`）です。`URLValidator` には、最初から「**2048文字を超えたら、URL の形ではない**」という決まりが入っています。だから、2049文字の URL は「URL の形ではない」と判断され、第3回で書いた `except ValidationError:` に入って、「`http://` か `https://` で始まる…」という理由で 400 になっていました。

下の 🔎 で、Django の中のコードを見て確かめます。

</details>

**🔎 答えの見つけ方**: 「だれが断っているのか」は、**断ったときの理由（`detail`）の文字列でコードを検索**すると、たどれます。今回は、`api.py` の `except ValidationError:` の行に行き着きます。その上の `url_validator(payload.url)` が怪しいので、Zed で `URLValidator` の上で `Cmd` を押しながらクリックすると、Django の `django/core/validators.py` が開きます。`class URLValidator` の中に、次の2行があります。

```python
    max_length = MAX_URL_LENGTH
```

```python
        if not isinstance(value, str) or len(value) > self.max_length:
            raise ValidationError(self.message, code=self.code, params={"value": value})
```

ファイルの一番上に `from django.utils.http import MAX_URL_LENGTH` とあるので、その `MAX_URL_LENGTH` の上でも `Cmd` + クリックすると、`django/utils/http.py` の `MAX_URL_LENGTH = 2048` にたどり着きます。**要件の「2048文字」は、`URLValidator` の決まりと同じ数**だったので、たまたま断れていたのです。根拠: https://docs.djangoproject.com/ja/5.2/ref/validators/#urlvalidator （`max_length` の説明）

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `head = "https://example.com/"` | 代入 | URL の頭の部分に名前を付ける | ― |
| `len(head)` | レン（`len`） | `head` の文字数（20）を数える | `20` と手で書くと、`head` を変えたときにずれる |
| `"a" * (length - len(head))` | 文字列のくり返し | `a` を、足りない文字数だけ並べる | `"a" * length` にすると、全体が20文字長くなる（🧪 で試す） |
| `head + …` | 文字列の連結 | 頭と `a` の並びをつなげて、1つの URL にする | ― |

**📖 しくみ**

- **何をしているか**: テストで使う「ちょうど `length` 文字の URL」を作る小さな道具（関数）を作りました。テストの方では、作った直後に `assert len(url) == length` で、本当にその長さになっているかを確かめています。
- **なぜ必要か**: 境界値のテストは、**1文字の違い**を確かめるテストです。テストの道具の方が1文字でもずれていたら、テストは意味を失います。だから、道具の結果もテストの中で確かめています。
- **どういう原理で動くか**: Python の文字列は、`*` で「くり返し」、`+` で「つなげる」ことができます。`len()` は、文字の数を数えます（バイト数ではありません。`"例"` も1文字）。要件でも「文字数は Python の `len()` で数える」と決めてあります。

---

### チャンク③: 穴③ — 長すぎたら「長すぎる」と分かる理由で 400 にする（`shortener/api.py`）

テストは通っているので、**動き（400 になること）は変わりません**。変えるのは、**理由（`detail`）**です。

**🤔 先に考える**: 長さを調べる行は、`url_validator(payload.url)` の**前**と**後**の、どちらに置けばいいでしょう？ **A. 前** / **B. 後**

<details><summary>答え</summary>

**A. 前** です。後に置くと、2049文字の URL は先に `url_validator` に断られて、`except` から「`http://` か `https://` で始まる…」という理由で 400 が返ってしまいます。長さを調べる行まで、たどり着きません。

</details>

ここで書く2行は、第3回の穴②（`raise HttpError(400, …)`）と同じ形です。今回は、**日本語の説明（🎯）とヒントだけ**を見て書きます。

**🎯 書くもの**: `shorten()` の中の `# ✍️ 第6回 穴③: ここを書く（2行）` の代わりに、次の2行を書きます。

1. もし、`payload.url` の文字数が `MAX_URL_LENGTH`（`api.py` の上の方に `2048` と書いてある）より**大きければ**
2. 400 と、「長すぎる」「何文字までか」が分かる日本語の理由を返す（`raise HttpError(…)`）

文言は自由です。`{MAX_URL_LENGTH}` を f文字列で埋め込むと、数を2か所に書かずに済みます。

<details><summary>ヒント1: 使う部品の名前</summary>

`if`、`len(…)`、`>`、`raise HttpError(400, f"…{MAX_URL_LENGTH}…")`

</details>

<details><summary>ヒント2: 骨組み</summary>

```python
    if len(___) > ___:
        raise HttpError(400, f"url が長すぎます。{___} 文字までにしてください")
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     # 長すぎる URL は、形を調べる前に、400 と「何文字までか」という理由で返す
-    # ✍️ 第6回 穴③: ここを書く（2行）
+    if len(payload.url) > MAX_URL_LENGTH:
+        raise HttpError(400, f"url が長すぎます。{MAX_URL_LENGTH} 文字までにしてください")
 
     # URL の形をしていなければ、保存せずに、400 と日本語の理由を返す
```

</details>

**▶️ 確かめる**: 保存して、画面で2049文字の URL を送ります。

- **画面**: 赤い枠に「url が長すぎます。2048 文字までにしてください」（自分で書いた文言）
- **ターミナル2**: `Bad Request: /shorten` だけ（SQL は出ない）

2048文字の URL も送って、結果が出る（201 か、すでに送っていれば 200）ことも確かめます。

**🔎 答えの見つけ方**: 書いたのに理由が変わらないときは、①ファイルを保存したか、②ターミナル2に `Watching for file changes` のあとの再起動の行が出たか、③ 書いた行が `url_validator(…)` より**前**にあるか、の順に見ます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `MAX_URL_LENGTH = 2048` | 定数（見本で用意済み） | 上限の数に名前を付けて、1か所にまとめる | `2048` をあちこちに直接書くと、変えるときに直し漏れる |
| `len(payload.url) > MAX_URL_LENGTH` | 比べる | 文字数が 2048 **より大きい**（2049以上）か | `>=` にすると、2048文字ちょうども断ってしまう（🧪 で試す） |
| `raise HttpError(400, f"…")` | 例外を投げる（第3回） | ここで処理を止めて、400 と理由を返す | ― |
| `f"…{MAX_URL_LENGTH}…"` | f文字列 | `{}` の中の値を、文字列に埋め込む | ― |

**📖 しくみ**

- **何をしているか**: URL の形を調べる前に、長さだけを先に調べ、長すぎたら「長すぎる」という理由で 400 を返しています。
- **なぜ必要か**: 断る**理由**は、利用者が「何を直せばいいか」を知る唯一の手がかりです。結果（400）が同じでも、理由が間違っていれば、利用者は直せません。また、上限を `URLValidator` の決まりに**任せたまま**にしておくと、Django のバージョンが変わって決まりが変わったとき、気づかないうちに上限が変わってしまいます。要件で決めた上限は、自分のコードに書いておきます。
- **どういう原理で動くか**: Python は `if` の条件を上から順に調べるので、先に書いた長さの確認が、形の確認より先に動きます。`HttpError` を `raise` すると、`shorten()` はそこで終わり、Ninja が `{"detail": "…"}` と 400 を返します（第3回と同じ）。

---

### チャンク④: 穴④ — 勝手な項目は無視されることを確かめる（`test_shorten.py`）

**🤔 先に考える**: `ShortenIn`（本文の形）には `url` しか書いてありません。`{"url": "…", "foo": 1, "shortCode": "mine"}` が届いたとき、`foo` と `shortCode` はどうなると思いますか？ **A. エラーになる（知らない項目なので）** / **B. 捨てられる（`url` だけ受け取る）**

<details><summary>答え</summary>

**B** です。② の `/docs` で、201 が返ったのを見ました。Ninja の `Schema` は Pydantic というライブラリで作られていて、Pydantic は、**知らない項目を黙って捨てる**のが最初からの決まりです。要件の「`url` 以外の項目は無視する（エラーにしない）」と、たまたま同じでした。

</details>

ここも、第1回から何度も書いてきた形（`client.post` → `assert`）なので、**日本語の説明（🎯）だけ**を見て書きます。

**🎯 書くもの**: `test_urlのほかの項目やshortCodeを送っても無視される` の中の2行（`# ✍️ 第6回 穴④` と `raise NotImplementedError(…)`）の代わりに、次の4行を書きます。

1. 要件の受け入れ条件と同じ本文（`url` に何か URL、`foo` に `1`、`shortCode` に `"mine"`）を作り、`sent` という名前を付ける
2. それを `/shorten` に送る
3. ステータスが 201 であることを確かめる
4. 返ってきた `shortCode` が `"mine"` **ではない**ことを確かめる

<details><summary>ヒント1: 使う部品の名前</summary>

`client.post("/shorten", json=…)`、`res.status_code`、`res.json()["shortCode"]`、`!=`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 def test_urlのほかの項目やshortCodeを送っても無視される() -> None:
-    # ✍️ 第6回 穴④: ここを書く（4行）
-    raise NotImplementedError("✍️ 第6回 穴④ がまだ空です")
+    sent = {"url": "https://example.com/x", "foo": 1, "shortCode": "mine"}  # 要件の受け入れ条件の形
+    res = client.post("/shorten", json=sent)
+
+    assert res.status_code == 201
+    assert res.json()["shortCode"] != "mine"
```

`shortCode` が英数字6文字であることは、第1回のテストで確かめているので、ここでは「`mine` ではない」ことだけを見ます。

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
21 passed
```

全部通りました。

**🔎 答えの見つけ方**: 「この形（`Schema`）は、知らない項目をどう扱うのか」は、`manage.py shell` で直接試すのが早いです。

```python
>>> from shortener.api import ShortenIn
>>> ShortenIn.model_validate({"url": "u", "foo": 1, "shortCode": "mine"})
ShortenIn(url='u')
```

`url` だけが残り、`foo` と `shortCode` は消えています。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `sent = {…}` | 辞書 | 送る本文。受け入れ条件の形そのまま | `foo` を入れ忘れると、受け入れ条件の半分しか確かめていない |
| `assert res.status_code == 201` | 確かめる | 知らない項目があっても、エラー（400）にならない | ― |
| `assert res.json()["shortCode"] != "mine"` | 確かめる | 送った `shortCode` が使われていない | `== "mine"` で通るようなら、利用者がコードを選べてしまっている |

**📖 しくみ**

- **何をしているか**: 決めていない項目を混ぜて送り、エラーにならないこと、そして混ぜた値が使われていないことを確かめています。
- **なぜ必要か**: もし、だれかが「`shortCode` を受け取れるようにしよう」と `ShortenIn` に足したら、利用者がコードを自由に選べるようになります（要件で「作らない」と決めた機能です）。このテストがあれば、そのときに落ちて気づけます。
- **どういう原理で動くか**: Ninja は、届いた JSON を `ShortenIn` に当てはめるとき、Pydantic に任せます。Pydantic の `model_config` の `extra`（知らない項目の扱い）は、何も書かなければ `"ignore"`（黙って捨てる）です。`"forbid"` にすると、知らない項目があればエラーになります。`ShortenIn` は何も書いていないので、捨てる方です。根拠: https://docs.pydantic.dev/latest/api/config/#pydantic.config.ConfigDict.extra

---

### 🧪 壊してみる（すぐ通ったテストを疑う）

チャンク②で、2048 / 2049 のテストは、**書いた瞬間に通りました**。すぐ通ったテストは、「**本当に間違いを見つけられるのか**」がまだ分かりません。わざと間違えて、落ちるかを試します。

**試し1**: `api.py` の穴③の `>` を **`>=`** に変えて保存します。

**予想**: `uv run pytest` は？ **A. 全部通る** / **B. 2048 の方が落ちる** / **C. 2049 の方が落ちる**

<details><summary>結果</summary>

**B** です。

```
FAILED shortener/tests/test_shorten.py::test_URLは2048文字までで1文字でも超えると400[2048-201]
E       assert 400 == 201
```

`>=` だと、2048文字ちょうども「長すぎる」になります。**2048 の組が無かったら、この間違いは見つけられませんでした。** 境界値の「OK の最後」を入れておく理由です。

</details>

確かめたら `>` に戻します。

**試し2**: `test_shorten.py` の `make_url` の `(length - len(head))` を、**`length`** だけに変えて保存します。

**予想**: `uv run pytest` は？

<details><summary>結果</summary>

2つとも落ちます。

```
E       AssertionError: assert 2068 == 2048
E       AssertionError: assert 2069 == 2049
```

URL が20文字長くなっています。もし `assert len(url) == length` の行が無かったら、2049 の組は「2069文字 → 400」で**通ってしまい**、2048 の組だけが、理由の分かりにくい `assert 400 == 201` で落ちていたはずです。**テストの道具も、テストの中で確かめておく**と、ずれたときにすぐ原因が分かります。

</details>

確かめたら元に戻して、`uv run pytest` が **21 passed** になることを確かめてください。

---

## ⑤ 画面で確かめる

穴を4つとも埋めたら、自分で書いたコードで確かめます。

1. 2049文字の URL を送る → 赤い枠に、自分で書いた「長すぎる」理由
2. 2048文字の URL を送る → 結果が出る
3. `/docs` から `{"url": "https://example.com/l06/extra3", "foo": 1, "shortCode": "mine"}` → **201**、`shortCode` は `mine` ではない
4. `abc` で押す → 「`http://` か `https://` で始まる…」の理由（第3回の動きが壊れていない）
5. テストと型チェックを動かす

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 21 passed
uv run ruff check . && uv run mypy .
```

6. 見本と見比べる → 違いが**文言とコメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff l06-sample -- projects/url-shortening-service/shortener/
```

> ℹ️ 壊れた JSON（`{"url": ` のように途中で切れたもの）を送ると、400 は返りますが、理由は Ninja の英語のメッセージのままです。これは、英語のままでよいと決めました（2026-12-16）。

---

## ✏️ 自分で地図を描く

今回も、**箱の数だけ**を決めた地図です。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
POST {"url": …, "foo": 1, "shortCode": "mine"}
   │
   ▼
ShortenIn ── ＿＿＿（穴④で確かめた: foo と shortCode はどうなる？）
   │ payload.url だけ
   ▼
shorten()
   ├─ ＿＿＿ なら ──▶ 400「長すぎる」（穴③。url_validator より前）
   ├─ url_validator ──▶ ダメなら 400「http:// か https://…」（第3回）
   └─ … ──▶ INSERT ──▶ 201
テスト: 境界値は ＿＿＿ と ＿＿＿（穴①）。URL は ＿＿＿ で作る（穴②）
```

<details><summary>答え合わせ</summary>

1. 知らない項目なので、Pydantic が黙って捨てる（`extra` の既定は `"ignore"`）
2. `len(payload.url) > MAX_URL_LENGTH`（2048文字より大きい）
3. 2048（→ 201）と 2049（→ 400）
4. `make_url(length)`（`head + "a" * (length - len(head))`。長さもテストの中で確かめる）

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: テストが通ったから自分のコードが正しいと思っていたけど、実は、まだ書いていない上限を `URLValidator` が代わりに守っていただけだった。

## ✅ できるようになったこと

- [ ] 上限のテストで、なぜ「ちょうど」と「1つ超え」の2つを選ぶのか説明できる
- [ ] すぐ通ったテストを、わざと間違えて落ちるか試す理由を説明できる
- [ ] 本文の決めていない項目が、なぜエラーにならずに無視されるのか（Pydantic の `extra`）説明できる

## ⏭️ 次の問い（第7回）

受け入れ条件のうち、残っているのは**短縮コードの重複**の3つです。

`make_code()` は、62種類の文字から6文字をランダムに選びます。組み合わせは 62⁶ ≒ 568億通りあるので、めったにぶつかりません。でも、**めったに**です。もし、新しく作ったコードが、別の URL ですでに使われていたら、今のアプリはどうなるでしょう？ `models.py` の `short_code` に付いている `unique=True` が手がかりです。

→ **ぶつかったとき、何が起きるのか。そして、利用者に 500 を見せずに、どうやって作り直せばいいでしょう？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | ターミナル2（runserver）とターミナル3（`npm run dev`）が止まっていないか。`docker compose ps` で `db` が `running` か |
| **Q2. 何て言ってる？** | `uv run pytest -rs` の `FAILED` / `SKIPPED` の行と、その下の `E` の行。画面なら、ターミナル2の**最後の1行** |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`201` 新しく作った / `200` 登録済み / `400` 送ったものがダメ → 赤い枠の理由を読む / `500` → Q2 へ） |
