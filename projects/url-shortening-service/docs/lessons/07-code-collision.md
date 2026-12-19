# 第7回: 短縮コードがほかの行とぶつかったら、別のコードで作り直して 201 を返す

**重要度**: 🔴 毎日使う。「DB に断られたら、やり方を変えてもう一度」は、一意な番号（注文番号・招待コード・ファイル名など）を作るところならどこにでもあります。ここで使う `transaction.atomic()` は、Django で DB を書き換えるコードを書くなら避けて通れません。
**前提**:
- 第1回: `ShortURL.objects.create(…)` で1行保存する。`short_code` には `unique=True` が付いている
- 第3回: `try` / `except` で例外を受け止める
- 第5回: テストで `monkeypatch` を使い、時計をにせものに差し替える（見本のテストで読んだ）
**この回で新しく学ぶこと**:
- **DB の一意制約に断らせてから、作り直す**: 「使われていないか先に調べる」のではなく、保存してみて、断られたら作り直す
- **`transaction.atomic()`**: 失敗した保存だけを巻き戻す
- **テストで、めったに起きないことを起こす**: `pytest.raises` と `monkeypatch`
**書く量**: 4か所、合わせて12行ほど（テスト6行、`api.py` 6行。import を含む）。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第6回で、2048 / 2049 のテストは**書いた瞬間に通りました**。まだ長さを調べる行を書いていなかったのに、なぜ通ったのでしたか？ そして、すぐ通ったテストに対して、何をして確かめましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

第3回の `url_validator`（Django の `URLValidator`）に、最初から「2048文字まで」という決まりが入っていて、代わりに断っていたからです（ただし理由は「`http://` か `https://` で始まる…」と間違っていました）。すぐ通ったテストは、`>` を `>=` に変えるなど**わざと間違えて、本当に落ちるか**を試しました。

今回も、「**もう守られているもの**」（DB の一意制約）をテストで確かめるところから始めます。

</details>

---

## ① 今日できるようになること

**新しく作った短縮コードが、たまたま別の URL のコードと同じだったら、別のコードで作り直して、ふつうに 201 を返します。**

```mermaid
flowchart LR
    A["今<br/>コードがぶつかる<br/>→ IntegrityError で 500<br/>（利用者には何も出ない）"] -->|この回のあと| B["コードがぶつかる<br/>→ 別のコードで作り直す<br/>→ 201"]
```

**今のままだと何が困るか**:

- `make_code()` は、62種類の文字から6文字をランダムに選びます。組み合わせは 62⁶ ≒ **568億通り**なので、めったにぶつかりません。でも、行が増えるほど、ぶつかる確率は上がります。100万行あれば、新しく作るたびに、およそ5万7千回に1回はぶつかります。
- ぶつかると、`short_code` の `unique=True`（**一意制約**）によって、MySQL が保存を断ります。今のアプリは、断られたあとのことを何も書いていないので、**500** になります。利用者は、正しい URL を送ったのに、エラーになります。

**実務では、こんな場面で役立ちます。**

- 招待コード・クーポンコード・注文番号など、ランダムに作る「一意な値」の重複に備える
- 「同じメールアドレスで2人が同時に登録した」ときに、2人目を DB の一意制約で断り、そのあとの処理を書く
- `transaction.atomic()` で、「ここからここまでは、全部成功するか、全部なかったことにするか」をまとめる

---

## 🧭 全体の中のいま

今日さわるのは、次の図の4か所（穴①〜④）です。テストを2つ書いてから、`api.py` の保存の部分に手を入れます。画面（React）は変えません。

```mermaid
flowchart LR
    subgraph テスト["テスト（shortener/tests/test_shorten.py）"]
        T1["DB が断るテスト<br/>✍️ 穴①"]
        T2["作り直すテスト<br/>✍️ 穴②: make_code を差し替える"]
    end
    subgraph Django["Django（localhost:8001）"]
        N["shorten()<br/>shortener/api.py<br/>✍️ 穴③: 断られたら次の回へ<br/>✍️ 穴④: atomic で囲む"]
        C["make_code()<br/>（変えない）"]
    end
    DB[("MySQL<br/>short_code に一意制約")]
    T1 -- "create を2回" --> DB
    T2 -- "POST /shorten" --> N
    N -- "(a) コードを作る" --> C
    N -- "(b) INSERT" --> DB
    DB -- "(c) 重複なら断る" --> N
```

> 図の `(a)` `(b)` `(c)` は、③ で見る順番です。

---

## 🛠️ 準備（毎回）

いつもの3つのターミナルです。マイグレーションはありません。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` |

> 💡 パソコンを起動し直したあとは、Docker Desktop が止まっていることがあります。`docker compose up -d` が `Cannot connect to the Docker daemon` と言ったら、先に Docker Desktop を起動してください。止まったまま `uv run pytest` を動かすと、全部のテストが `Can't connect to MySQL server on '127.0.0.1:3307'` で止まります。

ブラウザで http://localhost:5174 を開きます。

---

## ② 完成見本を触る

今回の「ぶつかる」は、568億分の1の出来事なので、**画面からは起こせません**。そこで、**テスト**で起こします。テストの中で、`make_code()` を「1回目は使用済みのコード、2回目は新しいコード」を返すにせものに差し替えて、ぶつかる場面をわざと作ります。

穴のある2つのファイルを、見本（タグ `l07-sample`）の中身に一時的に入れ替えます。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l07-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/shortener/tests/test_shorten.py
```

テストを動かします。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

→ **23 passed**。今回足した2つのテストも通ります。

画面でも、ふつうに短くできることを確かめておきます（まだ使っていない URL、例: `https://example.com/l07/a` で「短くする」→ 結果が出る）。ぶつからないときは、これまでとまったく同じ動きです。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

今回は、**テストを動かしたときの SQL** を見ます。テストでは、ふだん SQL の記録が出ないので、次のように「SQL も出して」と指定して、作り直すテストだけを動かします。

```sh
# projects/url-shortening-service/ で
uv run pytest -k 作り直して -o django_debug_mode=true -s -p no:logging
```

| 指定 | 意味 |
| --- | --- |
| `-k 作り直して` | 名前に「作り直して」を含むテストだけを動かす |
| `-o django_debug_mode=true` | テストの間も Django の `DEBUG` を `True` にする（Django は `DEBUG` のときだけ SQL を記録する） |
| `-s -p no:logging` | pytest が出力を預からずに、そのまま画面に出す |

**🤔 先に考える**: 1回目のコード（`abc123`）は使用済みです。MySQL に断られたあと、2回目のコード（`xyz789`）で INSERT するまでの間に、何か特別な SQL が出ると思いますか？ **A. 何も出ない（INSERT が2回並ぶだけ）** / **B. 1回目の失敗を「なかったこと」にする SQL が出る**

<details><summary>答え</summary>

**B** です。下の記録の `ROLLBACK TO SAVEPOINT` が、それです。

</details>

### 見る手順

出力のうち、`SAVEPOINT` から `SELECT COUNT(*)` までを見ます（右の方は省略しています）。

```
(0.001) SAVEPOINT `s8411243072_x1`; …
(0.001) None; args=['https://example.com/new', 'abc123', '2026-12-19 02:01:33', '2026-12-19 02:01:33']; …
(0.001) ROLLBACK TO SAVEPOINT `s8411243072_x1`; …
(0.000) RELEASE SAVEPOINT `s8411243072_x1`; …
(0.001) SAVEPOINT `s8411243072_x2`; …
(0.001) INSERT INTO `shortener_shorturl` (`url`, `short_code`, `created_at`, `updated_at`) VALUES ('https://example.com/new', 'xyz789', …); …
(0.001) RELEASE SAVEPOINT `s8411243072_x2`; …
(0.001) SELECT COUNT(*) AS `__count` FROM `shortener_shorturl`; …
```

1. `SAVEPOINT …_x1`: 「**ここまでは無事**」という印（セーブポイント）を付ける
2. `None; args=[…, 'abc123', …]`: `abc123` で INSERT しようとして、**MySQL に断られた**。失敗した文は、SQL の代わりに `None` と記録されます。`args` を見ると、何を入れようとしたかが分かります
3. `ROLLBACK TO SAVEPOINT …_x1`: 印のところまで**巻き戻す**（失敗した INSERT を、なかったことにする）
4. `RELEASE SAVEPOINT …_x1`: 使い終わった印を片付ける
5. `SAVEPOINT …_x2` → `INSERT … 'xyz789'` → `RELEASE`: 2回目は、別のコードで**成功**
6. `SELECT COUNT(*)`: テストの最後の `ShortURL.objects.count()`。2行（`old` と `new`）

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant T as テスト
    participant N as shorten()（api.py）
    participant C as make_code（にせもの）
    participant DB as MySQL
    T->>N: POST /shorten {"url": "…/new"}
    N->>C: 1回目
    C-->>N: "abc123"（使用済み）
    N->>DB: SAVEPOINT x1 → INSERT … 'abc123'
    DB-->>N: IntegrityError（Duplicate entry）
    N->>DB: ROLLBACK TO SAVEPOINT x1
    Note over N: except IntegrityError → continue（穴③）
    N->>C: 2回目
    C-->>N: "xyz789"
    N->>DB: SAVEPOINT x2 → INSERT … 'xyz789'
    DB-->>N: OK
    N-->>T: 201 {"shortCode": "xyz789"}
```

> 📇 **一意制約（いちいせいやく）と `IntegrityError`** — 正式名称: **UNIQUE 制約（unique constraint）**、**整合性エラー（`django.db.IntegrityError`）**
> かみくだくと: 「この列には、同じ値を2つ入れられない」という、**DB 自身が守る決まり**です。`short_code = models.CharField(max_length=6, unique=True)` の `unique=True` が、MySQL に UNIQUE 制約を作らせています。同じ値を入れようとすると、MySQL は `Duplicate entry 'abc123' for key …` と断り、Django はそれを `IntegrityError` という例外にして投げます。
> 似たものとの違い: 「保存する前に `filter(short_code=…).exists()` で調べる」やり方は、**調べてから保存するまでの間**に、別のリクエストが同じコードを保存してしまうと、すり抜けます。一意制約は、DB が1件ずつ順番に確かめるので、同時に来てもすり抜けません。要件の「同時に2つのリクエストが来ても、同じコードが2つできてはいけない」を守るのは、この一意制約です。
> 根拠: https://docs.djangoproject.com/ja/5.2/ref/models/fields/#unique

> 📇 **セーブポイント** — 正式名称: **SAVEPOINT**（トランザクションの途中の印）
> かみくだくと: ゲームの「セーブ」と同じです。印を付けておけば、そのあとで失敗しても、**印のところまで**巻き戻せます。印より前にやったこと（テストの最初に作った `old` の行）は消えません。
> この教材では: `with transaction.atomic():` が、入るときに `SAVEPOINT` を付け、中で例外が起きたら `ROLLBACK TO SAVEPOINT`、無事に終われば `RELEASE SAVEPOINT` をしています（穴④）。

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/shortener/tests/test_shorten.py
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ → ④ の順に埋めます。

まず、穴の状態でテストを動かしてみます。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

```
FAILED shortener/tests/test_shorten.py::test_同じshort_codeで2件保存しようとするとDBが断る - NotImplementedError: ✍️ 第7回 穴① がまだ空です
FAILED shortener/tests/test_shorten.py::test_1回目のコードがぶつかったら別のコードで作り直して201 - NotImplementedError: ✍️ 第7回 穴② がまだ空です
2 failed, 21 passed
```

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① テスト<br/>DB が断ることを確かめる"] --> B["穴② テスト<br/>ぶつかる場面を作る"] --> C["穴③ api.py<br/>断られたら次の回へ"] --> D["穴④ api.py<br/>atomic で囲む"]
```

---

### チャンク①: 穴① — 同じコードの2件目は、DB が断る（`test_shorten.py`）

**🤔 先に考える**: 「同じ `short_code` で2件保存すると、2件目はエラーになる」ことを確かめるテストを書きます。エラーが起きると、ふつうテストは**落ちます**。「エラーが起きること」が正しい動きのときは、どうやって「合格」にすればいいでしょう？

<details><summary>答え</summary>

pytest の **`pytest.raises(例外の種類)`** を使います。`with pytest.raises(IntegrityError):` の中で `IntegrityError` が起きれば**合格**、起きなければ（2件目も保存できてしまったら）**不合格**になります。「起きるはずのエラーが、本当に起きる」ことを確かめる道具です。

</details>

`pytest.raises` は、この回で**初めて**出てきます。なので、**完成したものを見て、手で打ちます**（コピペはしないでください）。打つ前に、下の 🔬 の分解表を読みます。

**🎯 書くもの**: `shortener/tests/test_shorten.py` の2か所です。

1. 上の方の `# ✍️ 第7回 穴①: このコメント行と上の空行を消し、ここに import を1行` の代わりに、`django.db` の `IntegrityError` を読み込む1行。コメント行と、その上の空行は消します
2. `test_同じshort_codeで2件保存しようとするとDBが断る` の中の2行（`# ✍️ 第7回 穴①` と `raise NotImplementedError(…)`）の代わりに、次の3行（と空行1つ）

**🔬 1行ずつ分解**（打つ前に読む）

```python
from django.db import IntegrityError
```

```python
    ShortURL.objects.create(url="https://example.com/one", short_code="abc123")

    with pytest.raises(IntegrityError):
        ShortURL.objects.create(url="https://example.com/two", short_code="abc123")
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `from django.db import IntegrityError` | インテグリティエラー | DB の決まりに違反したときに、Django が投げる例外 | ― |
| 1つ目の `create(…, short_code="abc123")` | 1件目 | `abc123` のコードで、1件保存する | ― |
| `with pytest.raises(IntegrityError):` | レイジズ（`pytest.raises`） | この中で `IntegrityError` が**起きたら合格**。起きなかったら `Failed: DID NOT RAISE` で不合格 | 書かずに2件目を作ると、テストが `IntegrityError` で落ちる |
| 2つ目の `create(…, short_code="abc123")` | 2件目 | **URL は違うが、コードは同じ**ものを保存しようとする | URL も同じにすると、「URL が同じだから」断られたのか分からなくなる（URL には一意制約は無いが、読む人が迷う） |

**✍️ 自分で書く**: 上の4行（import と3行）を、分解表を見ながら手で打ちます。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 
 import pytest
-
-# ✍️ 第7回 穴①: このコメント行と上の空行を消し、ここに import を1行（django.db の IntegrityError）
+from django.db import IntegrityError
 from ninja.testing import TestClient
 
```

```diff
 def test_同じshort_codeで2件保存しようとするとDBが断る() -> None:
-    # ✍️ 第7回 穴①: ここを書く（3行）
-    raise NotImplementedError("✍️ 第7回 穴① がまだ空です")
+    ShortURL.objects.create(url="https://example.com/one", short_code="abc123")
+
+    with pytest.raises(IntegrityError):
+        ShortURL.objects.create(url="https://example.com/two", short_code="abc123")
 
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
FAILED shortener/tests/test_shorten.py::test_1回目のコードがぶつかったら別のコードで作り直して201 - NotImplementedError: ✍️ 第7回 穴② がまだ空です
1 failed, 22 passed
```

穴①のテストは、**すぐ通りました**。第1回から `unique=True` が付いているので、DB はもう断ってくれていたからです。第6回で学んだとおり、すぐ通ったテストは疑います。2つ目の `create` の `short_code` を `"abc124"` に変えて、もう一度動かしてみてください。

```
Failed: DID NOT RAISE IntegrityError
```

「`IntegrityError` が起きるはずなのに、起きなかった」と落ちます。このテストは、ちゃんと間違いを見つけられます。確かめたら `"abc123"` に戻します。

**🔎 答えの見つけ方**: 「この列に一意制約が本当に付いているか」は、DBeaver で表 `shortener_shorturl` の **Indexes**（または **Constraints**）を開くと、`short_code` に UNIQUE が付いているのが見えます。`models.py` の `unique=True` は、第1回のマイグレーションで MySQL に作られています。

**📖 しくみ**

- **何をしているか**: `abc123` のコードで1件保存したあと、URL は違うがコードは同じ2件目を保存しようとして、DB が `IntegrityError` で断ることを確かめています。
- **なぜ必要か**: この回の作り直しは、「**ぶつかったら DB が必ず断る**」ことを前提にしています。もし、だれかが `unique=True` を消したら、作り直しのコードは一度も動かずに、同じコードが2つできてしまいます。このテストがあれば、その時点で落ちて気づけます。要件の受け入れ条件にも「DB に一意制約が本当に付いていることの確認」とあります。
- **どういう原理で動くか**: `with pytest.raises(X):` は、中のコードを動かし、`X`（またはその仲間）の例外が出てきたら、それを**受け止めて**、テストを続けます。例外が出てこなければ、`with` を抜けるところで「出なかった」として不合格にします。根拠: https://docs.pytest.org/en/stable/how-to/assert.html#assertions-about-expected-exceptions

---

### チャンク②: 穴② — ぶつかる場面を作る（`test_shorten.py` の `monkeypatch`）

**🤔 先に考える**: `make_code()` はランダムなので、テストで「1回目にぶつかる」場面を作るのは、ふつうはできません。どうすればいいでしょう？ 第5回のテストで、時計（`timezone.now`）をどうしていたかが手がかりです。

<details><summary>答え</summary>

**`monkeypatch` で、`make_code` をにせものに差し替えます。** 第5回では、時計を「1回目は `.999999`、2回目は `.000001`」を返すにせものに差し替えて、秒の変わり目を起こしました。今回は、`make_code` を「1回目は使用済みの `abc123`、2回目は `xyz789`」を返すにせものにします。

</details>

`monkeypatch` は、第5回の見本のテストで読みました。書くのは初めてなので、**穴うめ**で書きます。

**🎯 書くもの**: `# ✍️ 第7回 穴②` と `raise NotImplementedError(…)` の2行の代わりに、次の2行を書きます。

1. `"abc123"` と `"xyz789"` を、**呼ぶたびに1つずつ**取り出せる形（`iter([…])`）にして、`codes` という名前を付ける
2. `shortener.api` の `make_code` を、「`codes` から次の1つを返す」関数に差し替える

**✍️ 自分で書く**（穴うめ）: `___` を埋めます。

```python
    codes = iter([___, ___])
    monkeypatch.setattr(___, lambda: next(codes))
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `iter([___, ___])` | 1回目と2回目に返したいコード。すぐ上のコメント（「1回目は使用済みの…、2回目は…」） |
| `setattr(___, …)` | 差し替える場所を、`"モジュールの名前.関数の名前"` の文字列で書く。`make_code` があるのは `shortener/api.py` |

> 📇 **`monkeypatch.setattr`** — 正式名称: **モンキーパッチ（pytest の `monkeypatch` フィクスチャ）**
> かみくだくと: テストの間だけ、関数や値を**にせものに差し替える**道具です。テストが終わると、**自動で元に戻ります**。
> 差し替える場所: `"shortener.api.make_code"` のように、**使われている場所**を指定します。`shorten()` は、`api.py` の中の `make_code` という名前を呼ぶので、`api.py` の `make_code` を差し替えれば、`shorten()` はにせものを呼びます。
> 根拠: https://docs.pytest.org/en/stable/how-to/monkeypatch.html

<details><summary>ヒント1: 使う部品の名前</summary>

`"abc123"`、`"xyz789"`、`"shortener.api.make_code"`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     # make_code を、1回目は使用済みの abc123、2回目は xyz789 を返す、にせものに差し替える
-    # ✍️ 第7回 穴②: ここを書く（2行）
-    raise NotImplementedError("✍️ 第7回 穴② がまだ空です")
+    codes = iter(["abc123", "xyz789"])
+    monkeypatch.setattr("shortener.api.make_code", lambda: next(codes))
 
     res = client.post("/shorten", json={"url": "https://example.com/new"})
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
E       django.db.utils.IntegrityError: (1062, "Duplicate entry 'abc123' for key 'shortener_shorturl.short_code'")
FAILED shortener/tests/test_shorten.py::test_1回目のコードがぶつかったら別のコードで作り直して201 - django.db.utils.IntegrityError: …
```

**ぶつかる場面を、テストで起こせました。** 今のアプリは、1回目の `abc123` で DB に断られて、そのまま例外で止まっています（本物のサーバーなら 500）。これを、穴③で直します。

**🔎 答えの見つけ方**: にせものに差し替えたのに、テストの結果が変わらない（ランダムなコードのまま）ときは、差し替える**場所**が違います。`setattr` の文字列が、`make_code` を**呼んでいる側**のモジュール（`shortener.api`）になっているかを見ます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `iter([…])` | イテレータ | リストを「1つずつ順に取り出せるもの」にする | ― |
| `next(codes)` | ネクスト | `codes` から次の1つを取り出す。1回目は `"abc123"`、2回目は `"xyz789"` | 3回目を呼ぶと `StopIteration`（もう無い） |
| `lambda: next(codes)` | ラムダ（名前の無い関数） | 「呼ばれたら `next(codes)` を返す」小さな関数。`make_code()` と同じく、引数なしで呼べる | ― |
| `monkeypatch.setattr("…", …)` | 差し替える | テストの間だけ、`shortener.api.make_code` を、この小さな関数にする | ― |

**📖 しくみ**

- **何をしているか**: `make_code` を、決まった順にコードを返すにせものに差し替えて、「1回目は使用済み」という、本物ではめったに起きない場面を作っています。
- **なぜ必要か**: 568億分の1を待っていたら、テストは書けません。ランダムな部分をにせものにすれば、**めったに起きないこと**を、**毎回同じように**起こせます。第5回の「秒の変わり目」と同じ考え方です。
- **どういう原理で動くか**: Python では、`shorten()` の中の `make_code()` は、呼ぶたびに「`shortener.api` モジュールの `make_code` という名前」を探します。`monkeypatch.setattr` は、その名前が指す先を、テストの間だけ別の関数に付け替えます。テストが終わると、pytest が元の関数に付け替え直します。

---

### チャンク③: 穴③ — 断られたら、次の回で作り直す（`shortener/api.py`）

穴の状態の `api.py` には、`for _ in range(MAX_TRIES):`（最大5回くり返す）の形だけが、見本から用意してあります。

```python
    for _ in range(MAX_TRIES):
        # ✍️ 第7回 穴③: この下の1行を、try / except で囲む（4行になる）
        # ✍️ 第7回 穴④: 穴③のあと、create の行を with で囲む（1行足す）
        short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
        return Status(201, short_url)
```

今は、1回目で `create` が成功すれば `return` で終わり、失敗すれば例外で止まります。つまり、**くり返しは1回目しか動いていません**。

**🤔 先に考える**: `create` が `IntegrityError` で断られたとき、`except` の中で何をすれば、「次の回で、別のコードで作り直す」ことになるでしょう？ **A. `break`** / **B. `continue`** / **C. `return`**

<details><summary>答え</summary>

**B. `continue`** です。`continue` は「このくり返しの残りを飛ばして、**次の回**へ進む」です。次の回では、もう一度 `make_code()` が呼ばれるので、別のコードで作り直せます。`break` は「くり返しを抜ける」、`return` は「関数を終える」なので、作り直しになりません。

</details>

`try` / `except` は、第3回の穴②で書きました。今回は、**日本語の説明（🎯）とヒントだけ**を見て書きます。

**🎯 書くもの**: `shortener/api.py` の2か所です。

1. 上の方の `# ✍️ 第7回 穴③④: 2行上の行の次に import を1行` の代わりに、`django.db` の `IntegrityError` を読み込む1行を、`from django.core.validators import URLValidator` の**次の行**に書く。コメント行と、その上の空行は消す
2. `for` の中の `create` の行を、次の形にする（`# ✍️ 第7回 穴③` のコメント行は消す。`穴④` の行は、まだ残す）
   - `try:` の中で `create` する
   - `IntegrityError` が起きたら、次の回へ進む

<details><summary>ヒント1: 使う部品の名前</summary>

`from django.db import IntegrityError`、`try:`、`except IntegrityError:`、`continue`

</details>

<details><summary>ヒント2: 骨組み</summary>

```python
    for _ in range(MAX_TRIES):
        try:
            short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
        except ___:
            ___
        return Status(201, short_url)
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from django.core.validators import URLValidator
-
-# ✍️ 第7回 穴③④: 2行上の行の次に import を1行（django.db の IntegrityError, transaction）
+from django.db import IntegrityError
 from django.http import HttpRequest, HttpResponse
```

```diff
     for _ in range(MAX_TRIES):
-        # ✍️ 第7回 穴③: この下の1行を、try / except で囲む（4行になる）
         # ✍️ 第7回 穴④: 穴③のあと、create の行を with で囲む（1行足す）
-        short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
+        try:
+            short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
+        except IntegrityError:
+            continue  # このコードは使用済みだった。次の回で別のコードを試す
         return Status(201, short_url)
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
E           django.db.transaction.TransactionManagementError: An error occurred in the current transaction. You can't execute queries until the end of the 'atomic' block.
FAILED shortener/tests/test_shorten.py::test_1回目のコードがぶつかったら別のコードで作り直して201 - django.db.transaction.TransactionManagementError: …
```

**まだ落ちます。** ただし、エラーが変わりました。`IntegrityError` は `except` で受け止められて、2回目に進んでいます。その **2回目の INSERT** で、「今のトランザクションの中でエラーが起きた。`atomic` のブロックが終わるまで、問い合わせはできない」と断られています。

**🤔 先に考える**: 1回目の INSERT が失敗したあと、2回目の INSERT が「問い合わせはできない」と断られました。なぜだと思いますか？（ヒント: テストは、1つずつ**トランザクション**の中で動いています。テストが終わったら、全部巻き戻して、次のテストに DB の中身を残さないためです）

<details><summary>答え</summary>

テストを包んでいるトランザクションの中で、1回目の INSERT が失敗したからです。Django は、トランザクションの中で DB のエラーが起きると、「このトランザクションは、もう信用できない」と印を付けて、それ以上の問い合わせを止めます。失敗したことを**巻き戻さないまま**、次の INSERT をしようとしたので断られました。

失敗した INSERT **だけ**を巻き戻せば、続きができます。それが穴④の `transaction.atomic()`（③ で見た `SAVEPOINT` と `ROLLBACK TO SAVEPOINT`）です。

</details>

**🔎 答えの見つけ方**: `TransactionManagementError` の英文をそのまま検索すると、Django のドキュメントの「Avoid catching exceptions inside atomic!」（atomic の中で例外を受け止めない）の節に行き着きます。そこに、`try:` の中を `with transaction.atomic():` で囲む書き方が載っています。根拠: https://docs.djangoproject.com/ja/5.2/topics/db/transactions/#controlling-transactions-explicitly

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `for _ in range(MAX_TRIES):` | くり返し（見本で用意済み） | 最大 `MAX_TRIES`（5）回くり返す。`_` は「回数の番号は使わない」という印 | ― |
| `try:` | ためす | この中で例外が起きたら、`except` へ飛ぶ | ― |
| `except IntegrityError:` | 受け止める | DB の決まり違反（コードの重複）だけを受け止める | `except Exception:` にすると、DB が止まっているなど、**ほかの原因の失敗まで**作り直しになり、原因が隠れる |
| `continue` | 次の回へ | くり返しの残り（`return`）を飛ばして、次の回へ | `pass` にすると、`return Status(201, short_url)` に進み、`short_url` が無いので `UnboundLocalError`（🧪 で試す） |
| `return Status(201, short_url)` | 返す（見本で用意済み） | 保存できたら、201 で返して関数を終える | ― |

**📖 しくみ**

- **何をしているか**: 保存を試し、DB に「コードが重複している」と断られたら、次の回へ進んで、新しいコードでもう一度保存を試します。
- **なぜ必要か**: 「先に `exists()` で調べてから保存」では、同時に来たリクエストを防げません（📇 一意制約）。**DB に断らせて、断られたら作り直す**のが、同時に来ても安全なやり方です。
- **どういう原理で動くか**: `create` の中で MySQL が `Duplicate entry` と返すと、Django は `IntegrityError` を投げます。`except IntegrityError:` がそれを受け止め、`continue` で `for` の次の回に進みます。次の回では `make_code()` がもう一度呼ばれ、新しいコードで `create` します。

---

### チャンク④: 穴④ — 失敗した保存だけを巻き戻す（`shortener/api.py`）

`transaction.atomic()` は、この回で**初めて**出てきます。なので、**完成したものを見て、手で打ちます**。

**🎯 書くもの**: `shortener/api.py` の2か所です。

1. 穴③で書いた `from django.db import IntegrityError` の行に、`transaction` を足す
2. `try:` の中の `create` の行を、`with transaction.atomic():` で囲む（`create` の行は、1段深く字下げする）。`# ✍️ 第7回 穴④` のコメント行は消す

**🔬 1行ずつ分解**（打つ前に読む）

```python
from django.db import IntegrityError, transaction
```

```python
        try:
            with transaction.atomic():  # 失敗したら、この中だけを巻き戻す（セーブポイント）
                short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
        except IntegrityError:
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `transaction` | トランザクション（`django.db.transaction`） | Django の、トランザクションを扱う道具の置き場所 | ― |
| `with transaction.atomic():` | アトミック | この中の DB の操作を、**全部成功するか、全部なかったことにするか**のひとまとまりにする。外にトランザクションがあるときは、`SAVEPOINT` で印を付ける | 無いと、今見た `TransactionManagementError` |
| `with` の中で例外が起きたとき | 巻き戻し | `atomic` が `ROLLBACK TO SAVEPOINT` で中だけを巻き戻してから、例外を外（`except`）へ投げ直す | ― |
| `try:` の**内側**に `with` を置く | 置き場所 | 巻き戻しが**終わってから**、`except` で受け止める | `with` の中で `try` / `except` すると、巻き戻す前に受け止めてしまい、同じエラーになる（Django のドキュメントの注意） |

**✍️ 自分で書く**: 上の形を、分解表を見ながら手で打ちます。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from django.core.validators import URLValidator
-from django.db import IntegrityError
+from django.db import IntegrityError, transaction
 from django.http import HttpRequest, HttpResponse
```

```diff
     for _ in range(MAX_TRIES):
-        # ✍️ 第7回 穴④: 穴③のあと、create の行を with で囲む（1行足す）
         try:
-            short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
+            with transaction.atomic():  # 失敗したら、この中だけを巻き戻す（セーブポイント）
+                short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
         except IntegrityError:
             continue  # このコードは使用済みだった。次の回で別のコードを試す
```

</details>

**▶️ 確かめる**: `uv run pytest` を動かします。

```
23 passed
```

全部通りました。③ のコマンド（`-o django_debug_mode=true …`）で、自分のコードでも `SAVEPOINT` → `None` → `ROLLBACK TO SAVEPOINT` → `SAVEPOINT` → `INSERT … 'xyz789'` の順に出ることを確かめてください。

**🔎 答えの見つけ方**: `atomic` を足したのに `TransactionManagementError` のままなら、`with` と `try` の**入れ子の順番**を見ます。外から `for` → `try` → `with` → `create` の順になっていれば正しい形です。

**📖 しくみ**

- **何をしているか**: 1回ごとの保存を `atomic` で包み、失敗したらその保存だけを巻き戻してから、`except` で受け止めています。
- **なぜ必要か**: トランザクションの中で DB のエラーが起きたら、巻き戻すまで、そのトランザクションは使えません。テストは1つずつトランザクションの中で動きます。本物のサーバーでも、設定（`ATOMIC_REQUESTS`）や、`shorten()` を呼ぶ側の都合で、トランザクションの中で動くことがあります。**どこから呼ばれても正しく動くように**、失敗するかもしれない保存は `atomic` で包んでおきます。
- **どういう原理で動くか**: `atomic` は、外にトランザクションがあれば `SAVEPOINT`、無ければ新しいトランザクションを始めます。中が無事に終われば `RELEASE SAVEPOINT`（または `COMMIT`）、例外が起きれば `ROLLBACK TO SAVEPOINT`（または `ROLLBACK`）をしてから、例外をそのまま外へ投げます。巻き戻しが済んでいるので、`except` のあとの次の回では、ふつうに INSERT できます。

---

### 🧪 壊してみる（チャンク③の `continue` で）

`shortener/api.py` の `continue` を、**`pass`**（何もしない）に変えて保存します。

**予想**: `uv run pytest` を動かすと、作り直すテストはどうなると思いますか？ **A. 通る（次の回へ進むから）** / **B. 落ちる**

<details><summary>結果</summary>

**B** です。

```
E           UnboundLocalError: cannot access local variable 'short_url' where it is not associated with a value
```

`pass` は「何もしない」だけで、次の回へは進みません。`except` を抜けたあと、すぐ下の `return Status(201, short_url)` に進みます。でも、1回目の `create` は失敗したので、`short_url` には何も入っていません。「値が入っていない `short_url` は使えない」と止まりました。`continue` は、**`return` を飛ばして、次の回へ進む**ために必要でした。

</details>

確かめたら `continue` に戻して、`uv run pytest` が **23 passed** になることを確かめてください。

---

## ⑤ 画面で確かめる

穴を4つとも埋めたら、自分で書いたコードで確かめます。

1. まだ使っていない URL で押す → 結果が出る（ぶつからないときの動きは、これまでと同じ）
2. 同じ URL でもう一度押す → 「登録済みの URL です」（第2回の動き）
3. `abc` で押す → 赤い枠で理由（第3回の動き）
4. テストと型チェック

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 23 passed
uv run ruff check . && uv run mypy .
```

5. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff l07-sample -- projects/url-shortening-service/shortener/
```

### おまけの実験: 画面からぶつける（第8回の予告）

`make_code()` の文字の種類と長さを、**一時的に** `"ab"` の中から1文字だけにすると、コードは `a` か `b` の2通りしかなくなり、画面からでもすぐぶつかります。

```python
    return "".join(secrets.choice("ab") for _ in range(1))  # 実験。終わったら戻す
```

保存して、まだ使っていない URL を3つ（例: `…/l07/x1`、`…/l07/x2`、`…/l07/x3`）、順に送ってみてください。

- 1つ目: `a` か `b` で 201
- 2つ目: 運がよければ1回で、悪ければ作り直して（ターミナル2に `ROLLBACK` が出る）、残りの1つで 201
- 3つ目: `a` も `b` も使用済みなので、5回とも断られて **500**。画面には何も出ません。ターミナル2には `RuntimeError: 短縮コードが 5 回続けて、ほかの行とぶつかりました`

もう一つ、Network タブで、2つ目と3つ目のあとに**新しい URL** を送ると、Response の `id` が**飛んでいる**ことに気づくかもしれません。MySQL は、断った INSERT にも `id` の番号を使ってしまうからです（使った番号は、巻き戻しても戻りません）。`id` は「行を見分ける番号」で、連番である必要はないので、困ることはありません。

**終わったら、必ず元の1行に戻し**、実験で作った行を消してください。

```python
    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))
```

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell -c "from shortener.models import ShortURL; print(ShortURL.objects.filter(url__contains='/l07/').delete())"
```

---

## ✏️ 自分で地図を描く

今回も、**箱の数だけ**を決めた地図です。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
shorten()
   └─ for で最大5回
        ├─ try:
        │    └─ ＿＿＿（穴④: 失敗したら、ここだけ巻き戻す）
        │         └─ create（コードは make_code()）──▶ MySQL ──▶ 重複なら ＿＿＿
        ├─ except ＿＿＿: ＿＿＿（穴③: 次の回で、別のコード）
        └─ 成功したら return 201
   └─ 5回とも失敗 ──▶ RuntimeError（第8回で直す）
テスト: 起きるはずのエラーは ＿＿＿ で確かめる（穴①）。ランダムは ＿＿＿ で差し替える（穴②）
```

<details><summary>答え合わせ</summary>

1. `with transaction.atomic():`（`SAVEPOINT` → 失敗したら `ROLLBACK TO SAVEPOINT`）
2. 一意制約で断られ、Django が `IntegrityError` を投げる
3. `IntegrityError` / `continue`
4. `pytest.raises(IntegrityError)`
5. `monkeypatch.setattr("shortener.api.make_code", …)`

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: 例外を `except` で受け止めれば、そのまま続きの処理ができると思っていたけど、実は、DB のエラーはトランザクションを巻き戻すまで、次の問い合わせができなかった。

## ✅ できるようになったこと

- [ ] 「先に調べてから保存」ではなく、「保存して、DB に断られたら作り直す」理由を説明できる
- [ ] `transaction.atomic()` で包まないと、失敗のあとの INSERT が断られる理由を説明できる
- [ ] めったに起きないことを、テストで毎回起こす方法（`monkeypatch` でにせものに差し替える）と、起きるはずのエラーを確かめる方法（`pytest.raises`）を説明できる

## ⏭️ 次の問い（第8回・最終回）

おまけの実験の3つ目のように、5回続けてぶつかると、今は `RuntimeError` で **500** になります。Network タブの Response は、`{"detail": "…"}` の形ではありません（Django のエラーの文章です）。画面の `res.json()` は読めずに失敗するので、**画面には何も出ません**。

要件は「5回とも重複したら: **500** を返す（本文は 400 のときと同じ `{"detail": "..."}` の形）」です。

→ **5回ぶつかったことを、どうやって `{"detail": "…"}` の 500 にすればいいでしょう？ そして、「本当に5回試してから、あきらめた」ことは、テストでどうやって確かめればいいでしょう？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | `docker compose ps` で `db` が `running` か（Docker Desktop が止まっていると、テストが全部 `Can't connect to MySQL server` で止まる）。ターミナル2・3が止まっていないか |
| **Q2. 何て言ってる？** | `uv run pytest` の `FAILED` の行と、その上の `E` の行。`IntegrityError` なら穴③、`TransactionManagementError` なら穴④、`UnboundLocalError` なら `continue` |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`201` 新しく作った / `200` 登録済み / `400` 送ったものがダメ / `500` → ターミナル2の最後の行。`RuntimeError: 短縮コードが 5 回…` なら、おまけの実験の1行を戻し忘れていないか） |
