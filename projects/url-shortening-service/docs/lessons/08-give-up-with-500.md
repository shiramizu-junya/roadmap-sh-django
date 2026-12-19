# 第8回（最終回）: 5回続けてぶつかったら、ちょうど5回試してから、500 と理由を返す

**重要度**: 🟡 ときどき使う。「何回か試して、だめならあきらめて、分かる形で失敗を返す」は、外部の API を呼ぶとき・メールを送るときなど、やり直しのあるところならどこにでも出てきます。テストで「**何回呼ばれたか**」を数える書き方は、毎日のように使います。
**前提**:
- 第3回: `raise HttpError(400, "…")` で、400 と日本語の理由を返す
- 第6回: すぐ通ったテストは、わざと間違えて、本当に落ちるか試す
- 第7回: `for _ in range(MAX_TRIES)` で最大5回、保存を試す。`monkeypatch.setattr` で `make_code` をにせものに差し替える
**この回で新しく学ぶこと**:
- **利用者のせいではない失敗を、500 で、でも読める形で返す**
- **テストで、にせものが「何回呼ばれたか」を数える**: 関数の中で関数を作る（`def` の入れ子）
**書く量**: 3か所、合わせて13行ほど（テスト12行、`api.py` 1行）。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第7回で、`for` の中の `except IntegrityError:` に `continue` と書きました。これを `pass` に変えると、何が起きましたか？ そして、なぜ `with transaction.atomic():` で囲む必要がありましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

- `pass` は「何もしない」だけで、次の回へは進みません。すぐ下の `return Status(201, short_url)` に進み、`short_url` に何も入っていないので `UnboundLocalError` で止まりました。
- トランザクションの中で DB のエラーが起きると、巻き戻すまで、次の問い合わせができません（`TransactionManagementError`）。`atomic` で包むと、失敗した保存**だけ**を `ROLLBACK TO SAVEPOINT` で巻き戻してから、`except` に進めます。

今回は、その `for` が**5回とも**失敗したあとを作ります。

</details>

---

## ① 今日できるようになること

**短縮コードが5回続けてぶつかったら、利用者に「作れませんでした」という理由を、画面にちゃんと出します。**

```mermaid
flowchart LR
    A["今<br/>5回ぶつかる<br/>→ RuntimeError で 500<br/>本文は Traceback の文章<br/>（画面には何も出ない）"] -->|この回のあと| B["5回ぶつかる<br/>→ 500 と {&quot;detail&quot;: &quot;…&quot;}<br/>（画面に赤い枠で理由）"]
```

**今のままだと何が困るか**:

- 第7回のおまけの実験のとおり、5回ともぶつかると、`RuntimeError` で止まります。返事の本文は Django が書いた **Traceback（エラーの経路）の文章**で、JSON ではありません。
- 画面の `res.json()` は、JSON ではない文章を読めずに失敗します。利用者には**何も出ません**。押したのに何も起きないので、もう一度押すしかありません。
- それに、本文の Traceback には、サーバーのフォルダの場所やコードの一部が書かれています（`DEBUG = True` のとき）。

**実務では、こんな場面で役立ちます。**

- 外部の API やメール送信を「3回まで試して、だめなら利用者に『時間をおいて』と返す」
- エラーの形を1つにそろえる（400 でも 500 でも `{"detail": "…"}`）と、画面側は「`detail` を出す」の1通りだけ書けば済む
- テストで、にせものが**何回呼ばれたか**を数えて、「やり直しの回数」や「同じ問い合わせを2回していないか」を確かめる

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。テストのにせものを書いてから、`api.py` の最後の1行を書き換え、最後にテストの確かめる行を書きます。画面（React）は変えません。第3回から、`error` に `detail` を入れて赤い枠で出す仕組みが、もうあるからです。

```mermaid
flowchart LR
    subgraph テスト["テスト（shortener/tests/test_shorten.py）"]
        T1["にせものの make_code<br/>✍️ 穴①: 数えながら、いつも使用済みを返す"]
        T3["確かめる行<br/>✍️ 穴③: 500・detail・5回"]
    end
    subgraph Django["Django（localhost:8001）"]
        N["shorten()<br/>shortener/api.py<br/>for で5回 → 全部失敗<br/>✍️ 穴②: 500 と理由"]
    end
    subgraph React["画面（localhost:5174）"]
        E["error に detail を入れて<br/>赤い枠で出す（第3回から）"]
    end
    T1 -- "差し替え" --> N
    N -- "(c) 500 {&quot;detail&quot;}" --> E
```

---

## 🛠️ 準備（毎回）

いつもの3つのターミナルです。マイグレーションはありません。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` |

> 💡 `uv run pytest` は、必ず `projects/url-shortening-service/` で打ちます。リポジトリ直下で打つと、本編の設定（`config.settings`）で動いてしまい、`Model class shortener.models.ShortURL doesn't declare an explicit app_label…` で止まります。出力の2行目が `settings: shortener_project.settings (from ini)` になっていれば、正しい場所です。

ブラウザで http://localhost:5174 を開きます。

---

## ② 完成見本を触る

穴のある2つのファイルを、見本（タグ `l08-sample`）の中身に一時的に入れ替えます。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l08-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/shortener/tests/test_shorten.py
```

テストを動かします。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

→ **24 passed**。今回足したテストも通ります。

次に、画面から5回ぶつけます。第7回のおまけの実験と同じく、`shortener/api.py` の `make_code()` の1行を、**一時的に**「`a` か `b` の1文字だけ」にします。

```python
    return "".join(secrets.choice("ab") for _ in range(1))  # 実験。終わったら戻す
```

保存したら、ブラウザで **F12 → Network タブを開いてから**、まだ使っていない URL を3つ、順に送ります。

1. `https://example.com/l08/1` → 201（コードは `a` か `b`）
2. `https://example.com/l08/2` → 201（残りの1文字。運が悪いと作り直してから）
3. `https://example.com/l08/3` → `a` も `b` も使用済み。**赤い枠に「短縮コードを作れませんでした。…」** と出る

第7回のおまけでは、3つ目は**何も出ませんでした**。今は理由が出ます。

画面を確かめたら、まだ元に戻さずに、そのまま ③ に進んでください（③ は Network タブを見るだけです）。

---

## ③ 裏のやり取りを見る

Network タブで、**3つ目**の `shorten` の行をクリックします。

**🤔 先に考える**: 第7回のおまけの実験（穴の状態の `RuntimeError`。やっていなければ、下の表の左の列）でも、今の見本でも、Status は同じ **500** です。それなのに、第7回は画面に何も出ず、今は理由が出ました。返事のどこが違うと思いますか？ **A. Status の番号** / **B. 本文の形（と、それを伝えるヘッダー）**

<details><summary>答え</summary>

**B** です。Status は同じ 500 ですが、本文が「Traceback の文章」から「`{"detail": "…"}` の JSON」に変わりました。

</details>

### 見る手順

1. **Headers** タブの Response Headers にある `Content-Type`
2. **Response** タブ（本文）

見本（今）は、こうなっています。

```
Status Code: 500 Internal Server Error
Content-Type: application/json; charset=utf-8

{"detail": "短縮コードを作れませんでした。少し時間をおいて、もう一度送ってください"}
```

穴の状態（`RuntimeError` のまま）だと、同じ3つ目は、こうなります（右と下は省略しています）。

```
HTTP/1.1 500 Internal Server Error
Content-Type: text/plain

Traceback (most recent call last):
  File "/Users/…/.venv/lib/python3.14/site-packages/ninja/operation.py", line 229, in run
    result = self.view_func(request, **values)
  …
RuntimeError: 短縮コードが 5 回続けて、ほかの行とぶつかりました
```

| 見るところ | 穴の状態（`RuntimeError`） | 見本（`HttpError(500, …)`） |
| --- | --- | --- |
| Status | 500 | 500 |
| `Content-Type` | `text/plain`（ただの文章） | `application/json`（JSON） |
| 本文 | Traceback。サーバーのフォルダの場所まで出る | `{"detail": "…"}`。400 のときと同じ形 |
| 画面の `res.json()` | 読めずに失敗する（Console に `SyntaxError: … is not valid JSON` のような赤い行） | 読める → `body.detail` を赤い枠に出す |

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as 画面（App.tsx）
    participant N as shorten()（api.py）
    participant DB as MySQL
    B->>N: POST /shorten {"url": "…/l08/3"}
    loop MAX_TRIES（5）回
        N->>DB: SAVEPOINT → INSERT … 'a' か 'b'
        DB-->>N: IntegrityError（Duplicate entry）
        N->>DB: ROLLBACK TO SAVEPOINT
    end
    Note over N: for を抜けた = 5回とも失敗（穴②）
    N-->>B: 500 {"detail": "短縮コードを作れませんでした。…"}
    B->>B: res.json() → setError(body.detail) → 赤い枠
```

> 📇 **500 Internal Server Error** — 正式名称: **500 Internal Server Error（サーバー内部のエラー）**
> かみくだくと: 「**送ってくれたものは正しい。でも、こちら（サーバー）の都合でできなかった**」という返事です。400 番台（400・404 など）は「送った側に直すところがある」、500 番台は「送った側には直しようがない」と分かれています。
> 似たものとの違い: 今回の失敗は、利用者の URL が悪いのではなく、たまたまコードが5回ぶつかったからです。なので 400 ではなく 500 です。要件の「5回とも重複したら: **500** を返す」も、これに沿っています。
> 根拠: https://developer.mozilla.org/ja/docs/Web/HTTP/Reference/Status/500

見終わったら、実験で作った行を消し、2つのファイルを穴の状態に戻します（`git restore` で、`make_code()` の実験の1行も元に戻ります）。

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell -c "from shortener.models import ShortURL; print(ShortURL.objects.filter(url__contains='/l08/').delete())"
```

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/shortener/tests/test_shorten.py
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。

まず、穴の状態でテストを動かしてみます。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

```
FAILED shortener/tests/test_shorten.py::test_コードが5回続けてぶつかると5回試してから500で理由が返る - NotImplementedError: ✍️ 第8回 穴① がまだ空です
1 failed, 23 passed
```

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① テスト<br/>数えるにせもの"] --> B["穴② api.py<br/>500 と理由"] --> C["穴③ テスト<br/>500・detail・5回を確かめる"]
```

---

### チャンク①: 穴① — 呼ばれた回数を数える、にせもの（`test_shorten.py`）

テストの前半は、見本から用意してあります。

```python
@pytest.mark.django_db
def test_コードが5回続けてぶつかると5回試してから500で理由が返る(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ShortURL.objects.create(url="https://example.com/old", short_code="abc123")
    # make_code を、呼ばれた回数を数えながら、いつも使用済みの abc123 を返す、にせものに差し替える
    # ✍️ 第8回 穴①: ここを書く（6行と空行2つ）
    raise NotImplementedError("✍️ 第8回 穴① がまだ空です")
```

**🤔 先に考える（1）**: 第7回のにせものは `lambda: next(codes)` の1行でした。今回のにせものは、「**呼ばれたことを記録する**」と「**`"abc123"` を返す**」の2つをします。`lambda` で書けると思いますか？

<details><summary>答え</summary>

**書きにくいです。** `lambda` は「式を1つだけ書いて、その値を返す」小さな関数です。「記録する」と「返す」の2つの仕事は、ふつうの `def` で書きます。関数の**中で** `def` を書くと、その関数の中だけで使える関数ができます。

</details>

**🤔 先に考える（2）**: そもそも、なぜ回数を数えるのでしょう？ 「500 が返る」ことだけを確かめるのでは、足りないでしょうか？

<details><summary>答え</summary>

足りません。たとえば、だれかが `MAX_TRIES = 5` を `1` に変えても、「500 が返る」ことは変わりません。要件は「**最初の1回を含めて合計5回まで**」です。5回試してからあきらめたことは、にせものが**何回呼ばれたか**を数えないと確かめられません（穴③で確かめ、🧪 で本当に見つけられるか試します）。

</details>

`monkeypatch.setattr` は第7回で書きました（2回目）。`def` の入れ子は初めてなので、今回も**穴うめ**で書きます。

**🎯 書くもの**: `# ✍️ 第8回 穴①` と `raise NotImplementedError(…)` の2行の代わりに、次の3つ（6行と空行2つ）を書きます。

1. 呼ばれた記録をためる、空のリスト `calls`
2. 呼ばれるたびに `calls` に1つ足して、`"abc123"` を返す関数 `always_taken`
3. `shortener.api` の `make_code` を、`always_taken` に差し替える

**✍️ 自分で書く**（穴うめ）: `___` を埋めます。

```python
def test_コードが5回続けてぶつかると5回試してから500で理由が返る(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # …（上の2行はそのまま）
    calls: list[str] = []

    def always_taken() -> str:
        calls.___("abc123")
        return ___

    monkeypatch.setattr(___, ___)
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `calls.___(…)` | リストの最後に1つ足すメソッド。第何回でも使う、いちばん基本のもの |
| `return ___` | にせものが毎回返すコード。すぐ上のコメント（「いつも使用済みの…」） |
| `setattr(___, ___)` | 1つ目は第7回と同じ「差し替える場所」の文字列。2つ目は、差し替え先の関数。**名前だけ**を書き、`()` は付けない |

<details><summary>ヒント1: 使う部品の名前</summary>

`append`、`"abc123"`、`"shortener.api.make_code"`、`always_taken`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     ShortURL.objects.create(url="https://example.com/old", short_code="abc123")
     # make_code を、呼ばれた回数を数えながら、いつも使用済みの abc123 を返す、にせものに差し替える
-    # ✍️ 第8回 穴①: ここを書く（6行と空行2つ）
-    raise NotImplementedError("✍️ 第8回 穴① がまだ空です")
+    calls: list[str] = []
+
+    def always_taken() -> str:
+        calls.append("abc123")
+        return "abc123"
+
+    monkeypatch.setattr("shortener.api.make_code", always_taken)
 
     res = client.post("/shorten", json={"url": "https://example.com/new"})
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
E       RuntimeError: 短縮コードが 5 回続けて、ほかの行とぶつかりました
FAILED shortener/tests/test_shorten.py::test_コードが5回続けてぶつかると5回試してから500で理由が返る - RuntimeError: …
```

**5回ぶつかる場面を、テストで起こせました。** にせものがいつも使用済みの `abc123` を返すので、5回とも断られ、`for` を抜けて `RuntimeError` まで来ています。② の Network タブで見た「穴の状態の 500」と同じことが、テストの中で起きています。これを、穴②で直します。

**🔎 答えの見つけ方**: `RuntimeError` ではなく、`穴③ がまだ空です（今のステータス: 201）` で止まったら、差し替えが効いていません。本物の `make_code` がランダムなコードを返して、1回目で保存できてしまっています。`setattr` の1つ目の文字列が `"shortener.api.make_code"` か、2つ目に `()` を付けていないかを見ます。`always_taken()` と書くと、関数ではなく、**呼んだ結果の `"abc123"`（文字列）**で差し替えてしまい、`shorten()` が `make_code()` を呼んだところで `TypeError: 'str' object is not callable` になります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `calls: list[str] = []` | 型の注記つきの空のリスト | 呼ばれた記録をためる入れ物。`: list[str]` は「文字列のリスト」という印 | `: list[str]` を外しても、mypy は下の `append` から推測できるので通る。読む人に「何が入るか」を伝えるために付けている |
| `def always_taken() -> str:` | 入れ子の関数 | テストの**中だけ**で使う関数。`make_code()` と同じく、引数なしで文字列を返す | ― |
| `calls.append("abc123")` | アペンド | 呼ばれるたびに、`calls` に1つ足す。あとで `len(calls)` を見れば、呼ばれた回数が分かる | 無いと、何回呼ばれても `calls` は空のまま。穴③の `len(calls) == 5` が `0 == 5` で落ちる |
| `return "abc123"` | 返す | いつも使用済みのコードを返す。だから毎回ぶつかる | ― |
| `monkeypatch.setattr("…", always_taken)` | 差し替える | テストの間だけ、`shortener.api.make_code` を `always_taken` にする | `always_taken()` と `()` を付けると、関数ではなく文字列で差し替えてしまう |

> 📇 **入れ子の関数が、外の変数を使えるしくみ** — 正式名称: **クロージャ（closure）**
> かみくだくと: `always_taken` は、自分の外（テスト関数の中）にある `calls` を、そのまま使えます。関数は、**作られた場所の変数を覚えている**からです。
> 注意: `calls.append(…)` のように、リストの**中身を足す**のはそのままできます。でも、`count = 0` を外に置いて、中で `count += 1` と**数そのものを付け替える**と、`UnboundLocalError` になります（`nonlocal count` が要る）。リストに足す形にしたのは、そのためです。
> 根拠: https://docs.python.org/ja/3/reference/executionmodel.html#resolution-of-names

**📖 しくみ**

- **何をしているか**: `make_code` を、「呼ばれたら記録して、いつも使用済みの `abc123` を返す」にせものに差し替えて、5回続けてぶつかる場面を作り、同時に、何回呼ばれたかを数えています。
- **なぜ必要か**: 5回続けてぶつかる確率は、本物では、ほぼ0です。にせものなら、毎回確実に起こせます。そして、回数を数えておけば、「ちょうど5回試してから、あきらめた」ことを確かめられます。
- **どういう原理で動くか**: `shorten()` は、`for` の各回で `make_code()` を呼びます。その名前は、テストの間 `always_taken` を指しているので、`always_taken` が5回呼ばれ、`calls` に5つたまります。

---

### チャンク②: 穴② — 5回とも失敗したら、500 と理由を返す（`shortener/api.py`）

穴の状態の `api.py` の最後は、こうなっています。

```python
    # MAX_TRIES 回とも、ぶつかった
    # ✍️ 第8回 穴②: この下の1行を、500 と日本語の理由を返す1行に書き換える
    raise RuntimeError(f"短縮コードが {MAX_TRIES} 回続けて、ほかの行とぶつかりました")
```

**🤔 先に考える**: 第3回で、URL の形が悪いときは `raise HttpError(400, "…")` と書きました。今回は何番にしますか？ **A. 400** / **B. 500**。そして、なぜその番号ですか？

<details><summary>答え</summary>

**B. 500** です。③ の 📇 のとおり、400 番台は「送った側に直すところがある」です。今回、利用者の URL は正しく、直しようがありません。こちら（サーバー）の都合でできなかったので、500 番台です。要件にも「5回とも重複したら: **500**」とあります。

</details>

`HttpError` は、第3回・第6回で書きました（3回目）。今回は、**日本語の説明（🎯）とヒントだけ**を見て書きます。

**🎯 書くもの**: `shortener/api.py` の最後の3行を、次の2行にします。

1. 1行目のコメントを、「なぜ 500 で、なぜその形にするか」が分かる一言に書き足す（自分の言葉でかまいません）
2. `RuntimeError` の行を、`HttpError` で **500** と、**利用者が次に何をすればいいか分かる**日本語の理由を返す1行にする。`# ✍️ 第8回 穴②` のコメント行は消す

`import` は要りません。`HttpError` は第3回から読み込んであります。

<details><summary>ヒント1: 使う部品の名前</summary>

`raise`、`HttpError`、`500`、理由の文字列（例: 「短縮コードを作れませんでした。少し時間をおいて、もう一度送ってください」）

</details>

<details><summary>ヒント2: 骨組み</summary>

```python
    # MAX_TRIES 回とも、ぶつかった。＿＿＿
    raise HttpError(___, "___")
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
         return Status(201, short_url)
 
-    # MAX_TRIES 回とも、ぶつかった
-    # ✍️ 第8回 穴②: この下の1行を、500 と日本語の理由を返す1行に書き換える
-    raise RuntimeError(f"短縮コードが {MAX_TRIES} 回続けて、ほかの行とぶつかりました")
+    # MAX_TRIES 回とも、ぶつかった。利用者のせいではないので 500。本文は 400 のときと同じ形にする
+    raise HttpError(500, "短縮コードを作れませんでした。少し時間をおいて、もう一度送ってください")
```

理由の文言は、見本と違ってかまいません。テストは「空でない文字列か」だけを確かめます（要件のとおり）。

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
E       NotImplementedError: ✍️ 第8回 穴③ がまだ空です（今のステータス: 500）
```

`RuntimeError` が消えて、**ステータスが 500 の返事**が、テストまで返ってくるようになりました。テストは、まだ何も確かめていないので、穴③の印で止まっています。

**🔎 答えの見つけ方**: 「`HttpError` で返すと、本文がどういう形になるか」は、`/docs`（http://localhost:8001/docs）ではなく、Django Ninja のドキュメントの「Throwing HTTP errors」に載っています。Ninja が知らない例外（`RuntimeError` など）がどうなるかは、同じページの「Unhandled exceptions」にあります。根拠: https://django-ninja.dev/guide/errors/#throwing-http-errors

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `for` を抜けたあとの行 | くり返しのあと | `for` の中の `return` は、成功したときだけ通る。**ここまで来た = 5回とも失敗した** | ― |
| `raise HttpError(500, "…")` | 500 で返す | Ninja が、`{"detail": "…"}` の JSON と、ステータス 500 の返事を作る | `RuntimeError` のままだと、Ninja は返事を作れず、本文は Traceback の文章（③ で見たもの） |
| 理由の文字列 | detail | 利用者が**次に何をすればいいか**が分かる日本語 | 「エラーです」だけでは、利用者は何もできない（要件の「何がダメだったのか分かる」） |
| `from None` が無い | ― | 第3回は `except` の**中**で `raise` したので、元の例外を隠す `from None` を付けた。今回は `except` の外なので要らない | ― |

**📖 しくみ**

- **何をしているか**: 5回とも保存に失敗したら、`HttpError` で、500 と日本語の理由を返しています。
- **なぜ必要か**: 画面は、400 でも 500 でも「`body.detail` を赤い枠に出す」だけを書いています（第3回）。本文の形を 400 と**同じ `{"detail": "…"}`** にそろえれば、画面を変えずに、理由を出せます。
- **どういう原理で動くか**: Ninja は、`HttpError` を受け止めて、`{"detail": <理由>}` の JSON とステータス番号の返事を作ります。`RuntimeError` のような、Ninja が知らない例外は、そのまま外に投げます。そのとき、`DEBUG = True` なら Traceback の文章、`DEBUG = False` なら Django の 500 のページになります（どちらも JSON ではない）。

---

### チャンク③: 穴③ — 500・理由・5回を確かめる（`test_shorten.py`）

穴の状態の、テストの最後は、こうなっています。

```python
    res = client.post("/shorten", json={"url": "https://example.com/new"})

    # ✍️ 第8回 穴③: ここを書く（6行）
    raise NotImplementedError(f"✍️ 第8回 穴③ がまだ空です（今のステータス: {res.status_code}）")
```

**🤔 先に考える**: 「5回ぶつかったら 500 で理由が返る」が守られていることを確かめるには、何を確かめればいいでしょう？ 思いつくだけ挙げてから、下を開いてください。

<details><summary>答え</summary>

要件の受け入れ条件と、チャンク①の 🤔 から、4つです。

1. ステータスが **500**
2. `detail` が**空でない文字列**（400 のテストと同じ確かめ方）
3. `make_code` が**ちょうど5回**呼ばれた（`len(calls) == 5`）
4. 新しい行が**増えていない**（最初に作った `old` の1行だけ）

</details>

`assert` と、`detail` の確かめ方は、第3回のテストで読み、第6回で書きました。今回は、**日本語の説明（🎯）とヒントだけ**を見て書きます。

**🎯 書くもの**: `# ✍️ 第8回 穴③` と `raise NotImplementedError(…)` の2行の代わりに、上の4つを確かめる6行を書きます。

- `detail` は、`res.json()["detail"]` を一度 `detail` という名前に入れてから、「文字列か」と「空でないか」を1行ずつ確かめる
- 回数は、要件の数 **5** をそのまま書く（`MAX_TRIES` は使わない。理由は 🧪 で分かります）

<details><summary>ヒント1: 使う部品の名前</summary>

`assert`、`res.status_code`、`res.json()["detail"]`、`isinstance(detail, str)`、`len(calls)`、`ShortURL.objects.count()`

</details>

<details><summary>ヒント2: 似た形（第3回のテスト）</summary>

```python
    assert res.status_code == 400
    detail = res.json()["detail"]
    assert isinstance(detail, str)
    assert detail != ""
    assert ShortURL.objects.count() == 0
```

今回は、番号・行の数が違い、回数の1行が増えます。

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     res = client.post("/shorten", json={"url": "https://example.com/new"})
 
-    # ✍️ 第8回 穴③: ここを書く（6行）
-    raise NotImplementedError(f"✍️ 第8回 穴③ がまだ空です（今のステータス: {res.status_code}）")
+    assert res.status_code == 500
+    detail = res.json()["detail"]
+    assert isinstance(detail, str)
+    assert detail != ""
+    assert len(calls) == 5  # 最初の1回を含めて、ちょうど5回試してから、あきらめた
+    assert ShortURL.objects.count() == 1  # 新しい行は増えていない
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
24 passed
```

全部通りました。**これで、要件の受け入れ条件のすべてに、テストがそろいました。**

**🔎 答えの見つけ方**: `res.json()["detail"]` で `KeyError: 'detail'` になったら、本文に `detail` がありません。`print(res.json())` を1行足して、何が返っているかを見ます（見終わったら消す）。`len(calls) == 5` が `0 == 5` で落ちたら、穴①の `calls.append(…)` を見ます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `res.status_code == 500` | ステータス | 500 が返ったか | ― |
| `detail = res.json()["detail"]` | 名前を付ける | 本文の `detail` を取り出す。本文が JSON でなければ、ここで落ちる | ― |
| `isinstance(detail, str)` / `detail != ""` | 型と中身 | 文字列で、空でないか（要件の「`detail` が空でない文字列」） | ― |
| `len(calls) == 5` | 呼ばれた回数 | にせものが、ちょうど5回呼ばれたか | `== MAX_TRIES` と書くと、`MAX_TRIES` を変えても通ってしまう（🧪） |
| `ShortURL.objects.count() == 1` | 行の数 | 失敗した5回の保存が、DB に何も残していないか | ― |

**📖 しくみ**

- **何をしているか**: 返事の形（500 と `detail`）と、そこに至るまでの経過（5回試した・何も残っていない）を確かめています。
- **なぜ必要か**: 返事だけを見ると、「1回であきらめた」「10回も試した」が区別できません。にせものに数えさせると、**見えない途中の経過**もテストできます。
- **どういう原理で動くか**: `calls` は、テスト関数の中の変数です。`always_taken` が `shorten()` の中から呼ばれるたびに、同じ `calls` に1つずつ足されます（📇 クロージャ）。だから、`client.post(…)` のあとで `len(calls)` を見れば、何回呼ばれたかが分かります。

---

### 🧪 壊してみる（`MAX_TRIES` で）

`shortener/api.py` の `MAX_TRIES = 5` を、**`MAX_TRIES = 4`** に変えて保存します。

**予想**: `uv run pytest` を動かすと、この回のテストはどうなると思いますか？ **A. 通る（4回でも 500 は返るから）** / **B. 落ちる**

<details><summary>結果</summary>

**B** です。

```
E       AssertionError: assert 4 == 5
E        +  where 4 = len(['abc123', 'abc123', 'abc123', 'abc123'])
```

500 も `detail` も正しく返っていますが、`len(calls)` が 4 なので、5行目で落ちました。**回数を数えていなければ、この変更は見つけられませんでした。**

もし、テストに `len(calls) == MAX_TRIES` と書いていたら、`4 == 4` で通ってしまいます。テストは、**コードの中の数ではなく、要件の数**と比べます。コードの数と比べると、コードが間違えたとき、テストも一緒に間違えるからです。

</details>

確かめたら `MAX_TRIES = 5` に戻して、`uv run pytest` が **24 passed** になることを確かめてください。

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、自分で書いたコードで確かめます。

1. ② と同じく、`make_code()` の1行を一時的に `secrets.choice("ab") for _ in range(1)` にして、まだ使っていない URL を3つ送る → 3つ目で、**自分で書いた理由**が赤い枠に出る
2. Network タブで、3つ目の `Content-Type` が `application/json`、Response が `{"detail": "…"}` になっている
3. **`make_code()` の1行を元に戻す**（`secrets.choice(CODE_CHARS) for _ in range(6)`）。まだ使っていない URL で押して、ふつうに 6文字のコードが出る
4. 実験で作った行を消す

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell -c "from shortener.models import ShortURL; print(ShortURL.objects.filter(url__contains='/l08/').delete())"
```

5. テストと型チェック

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 24 passed
uv run ruff check . && uv run mypy .
```

6. 見本と見比べる → 違いが**コメントと理由の文言だけ**なら完成です

```sh
# リポジトリ直下で
git diff l08-sample -- projects/url-shortening-service/shortener/
```

---

## ✏️ 自分で地図を描く（白紙）

最終回なので、地図は**白紙**です。`shorten()` が、届いた `{"url": "…"}` を受け取ってから返事をするまでを、**上から順に**、箱と矢印で描いてください。各箱には「何を・なぜ」を一言ずつ書きます。返事の番号（201 / 200 / 400 / 500）が、どの箱から出るかも書き込みます。

紙でも、Mermaid でも、箇条書きでもかまいません。描けたら、下の答え合わせと比べます。

<details><summary>答え合わせ</summary>

```mermaid
flowchart TB
    IN["{&quot;url&quot;: &quot;…&quot;} が届く"] --> S{"本文の形は正しい？<br/>（url が文字列で、ある）"}
    S -- "いいえ" --> E1["400 {detail}<br/>第4回: 422 を 400 に"]
    S -- "はい" --> L{"2048文字以下？"}
    L -- "いいえ" --> E2["400 {detail}<br/>第6回: 長すぎる"]
    L -- "はい" --> V{"http / https の URL の形？<br/>（URLValidator）"}
    V -- "いいえ" --> E3["400 {detail}<br/>第3回: 形が違う"]
    V -- "はい" --> X{"同じ URL が登録済み？"}
    X -- "はい" --> OK200["200 前と同じ行<br/>第2回"]
    X -- "いいえ" --> F["for で最大5回<br/>第7回"]
    F --> C["make_code() で6文字<br/>第1回"]
    C --> A["atomic の中で INSERT<br/>（created_at と updated_at は同じ秒。第5回）"]
    A -- "成功" --> OK201["201 新しい行<br/>第1回"]
    A -- "IntegrityError（ぶつかった）" --> R["巻き戻して continue<br/>第7回"]
    R -- "まだ5回未満" --> C
    R -- "5回とも失敗" --> E5["500 {detail}<br/>第8回"]
```

</details>

---

## 🔗 8回をつなぐ「なぜ」の鎖

ばらばらに足してきた8回は、実は1本の問いの道でした。各回の「⏭️ 次の問い」が、次の回を作っています。

```mermaid
flowchart TB
    Q1["第1回: 長い URL を短くするには？<br/>→ ランダムな6文字を作り、URL と一緒に保存して 201"]
    Q2["第2回: 同じ URL を2回送ったら、2行できてしまう<br/>→ 登録済みなら、前と同じ行を 200 で返す"]
    Q3["第3回: abc のような URL でないものも保存されてしまう<br/>→ URLValidator で調べ、400 と理由"]
    Q4["第4回: url が無いと、Ninja が 422 で英語の理由を返す<br/>→ 例外ハンドラで 400 と日本語の理由にそろえる"]
    Q5["第5回: 日時に小数が付き、作った日時と変えた日時がずれる<br/>→ 時計を1回だけ読み、秒までにそろえる"]
    Q6["第6回: 長すぎる URL の理由が「http で始まる…」とずれる<br/>→ 長さを先に調べ、2048 / 2049 の境界をテスト"]
    Q7["第7回: コードがぶつかると 500 で止まる<br/>→ DB に断らせ、atomic で巻き戻して作り直す"]
    Q8["第8回: 5回ぶつかると、画面に何も出ない<br/>→ 500 と {detail}。5回試したことを数えて確かめる"]
    Q1 --> Q2 --> Q3 --> Q4 --> Q5 --> Q6 --> Q7 --> Q8
```

どの回も、「**今のままだと、利用者にとって何が困るか**」から始まり、「**それをテストで先に書いてから、直す**」で終わっています。

---

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: 500 はサーバーが落ちたときに勝手に出るものだと思っていたけど、実は、こちらの都合でできなかったことを、理由つきで自分から返すこともできた。

## ✅ できるようになったこと

- [ ] 400 と 500 の使い分けを、「送った側に直すところがあるか」で説明できる
- [ ] 本文の形を `{"detail": "…"}` にそろえると、画面が1通りの書き方で済む理由を説明できる
- [ ] テストで、にせものが何回呼ばれたかを数える方法と、比べる数を「コードの数」ではなく「要件の数」にする理由を説明できる

---

## 🏁 8回を終えて

### ここまでで何ができるようになったか

- 要件に書いた `POST /shorten` を、受け入れ条件の**すべてにテストがある状態**で作り終えた（24本）
- 「見本を触る → 裏のやり取りを見る（Network タブ・SQL）→ 分解して作り直す」で、Django + Ninja + React の1本の流れを、自分で読み書きできる
- 400 / 422 / 500、一意制約とトランザクション、UTC の日時、境界値のテスト、`monkeypatch` のにせもの、を、このアプリの具体的な行と結びつけて説明できる
- すぐ通ったテストを疑い、わざと壊して、本当に落ちるか確かめる習慣がついた

**ここで止めても、要件どおりに動き、テストのそろった URL 短縮 API と画面が、成果物として残ります。**

### 次に何が増えるか（続けるなら）

- roadmap.sh の課題には、ほかに「短縮コードから元の URL を取り出す」「URL を書き換える」「消す」「アクセスされた回数を見る」があります。今の要件は、意図して `POST /shorten` だけにしています
- 続けるかどうか、どれを足すかは、自分で決めてください。続けるなら、まず `docs/requirements.md` に、次のエンドポイントの要件と受け入れ条件を**自分で**書きます。そこから、同じ「見本 → 穴 → 教材」の流れで作れます
- 要件の最後にある「**AI に任せる前の予想**」の表（当たった？・原因）は、8回ぶんの経験で埋められるはずです。次の要件を書く前に、埋めてみてください

---

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | `docker compose ps` で `db` が `running` か（Docker Desktop が止まっていると、テストが全部 `Can't connect to MySQL server` で止まる）。ターミナル2・3が止まっていないか。`uv run pytest` を `projects/url-shortening-service/` で打っているか |
| **Q2. 何て言ってる？** | `uv run pytest` の `FAILED` の行と、その上の `E` の行。`NotImplementedError: … 穴①` なら穴①、`RuntimeError: 短縮コードが 5 回…` なら穴②、`穴③ がまだ空です` なら穴③、`assert 4 == 5` なら `MAX_TRIES` を戻し忘れ、`'str' object is not callable` なら `setattr` の `always_taken` に `()` を付けている |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`201` 新しく作った / `200` 登録済み / `400` 送ったものがダメ / `500` → Response が `{"detail": …}` なら穴②どおり。Traceback の文章なら、まだ `RuntimeError`）。ふつうの URL で 500 が出るなら、`make_code()` の実験の1行を戻し忘れていないか |
