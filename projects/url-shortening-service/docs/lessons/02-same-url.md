# 第2回: 同じ URL をもう一度入れると、前と同じコードが返る

**重要度**: 🔴 毎日使う — 「すでにあるかを調べてから、無ければ作る」は、会員登録（同じメールアドレスは2つ作らない）、お気に入り登録、タグ付けなど、データを作る機能のほとんどで出てくる形だからです。
**前提**: 第1回（`POST /shorten` で、新しい短縮コードを作って 201 で返す）。
**この回で新しく学ぶこと**: **「1件だけ取り出す。無ければ `None`」という取り出し方**（`.filter(…).first()`）。それ以外は、第1回と本編で書いたことの組み合わせです。
**書く量**: 3か所、合わせて6行。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第1回で、穴③の `make_code` の中身が空っぽのまま「短くする」を押したら、`Column 'short_code' cannot be null` というエラーが出ました。Python の関数が何も `return` しないと、呼んだ側には何が返るのでしたか？（「分からない」でかまいません）

<details><summary>答え</summary>

**`None`**（「値が無い」という印）です。`make_code()` が `None` を返したので、`short_code=None` で保存しようとして、MySQL に「`short_code` は空にできません」と断られました。

今回は、この `None` を**わざと使います**。「探したけど見つからなかった」ことを `None` で表し、`None` かどうかで次にやることを分けます。

</details>

---

## ① 今日できるようになること

**同じ URL をもう一度入れて「短くする」を押すと、新しいコードを作らずに、前と同じコードが出る**ようになります。画面にも「新しく作りました」か「登録済みの URL です」かが出ます。

```mermaid
flowchart LR
    A["1回目<br/>https://example.com/a を入れる"] -->|「短くする」| B["新しく作りました<br/>短縮コード: B3ldQx"]
    B --> C["2回目<br/>同じ https://example.com/a を入れる"]
    C -->|「短くする」| D["登録済みの URL です（前と同じコード）<br/>短縮コード: B3ldQx"]
```

**今のままだと何が困るか**: 第1回のアプリは、同じ URL を送るたびに新しいコードを作ります。たとえば、社内の同じ資料の URL を10人がそれぞれ短くすると、同じ資料に10個の短縮コードができます。どれも同じ場所を指すのに、表は無駄に増え、「この資料の短縮 URL はどれ？」と聞かれても1つに決められません。

**実務では、こんな場面で役立ちます。**

- 会員登録で、同じメールアドレスのアカウントを2つ作らない
- 「お気に入りに追加」を2回押しても、お気に入りが2つにならない
- 外部サービスから同じ通知が2回届いても、注文を2回作らない

どれも「**作る前に、すでにあるかを調べる**」という同じ形です。今日はその形を、画面の裏まで追いかけて作ります。

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。第1回で作った一往復の、**Django の窓口の中**に「探す」を足し、**画面**に「どちらだったか」を出します。

```mermaid
flowchart LR
    subgraph ブラウザ["ブラウザ（localhost:5174）"]
        R["React の画面<br/>frontend/src/App.tsx<br/>✍️ 穴③: 201 か 200 かで<br/>出す文を分ける"]
    end
    subgraph Django["Django（localhost:8001）"]
        N["Ninja の窓口 POST /shorten<br/>shortener/api.py<br/>✍️ 穴②: 200 の形も登録<br/>✍️ 穴①: まず探す"]
        M["make_code<br/>（第1回で作った）"]
    end
    DB[("MySQL<br/>表 shortener_shorturl")]
    R -- "POST {url}" --> N
    N -- "(a) 探す SELECT" --> DB
    N -- "(b) 無ければ呼ぶ" --> M
    N -- "(c) 無ければ保存 INSERT" --> DB
    N -- "201 か 200" --> R
```

> 図の `(a)` `(b)` `(c)` は、③ で runserver のターミナルに出る SQL の順番です。

---

## 🛠️ 準備（毎回）

第1回と同じです。ターミナルを3つ使います。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` |

ブラウザで http://localhost:5174 を開きます。

> 今回は、**ターミナル2に出る SQL** をよく見ます。第1回のあとで、実行した SQL がターミナル2に出る設定を足しました。runserver を第1回の途中から動かしっぱなしなら、一度 `Ctrl + C` で止めて起動し直してください。

---

## ② 完成見本を触る

穴のある2つのファイルを、見本（タグ `l02-sample`）の中身に一時的に入れ替えます。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l02-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

ブラウザで、次の3つを確かめてください。

1. 入力欄に `https://example.com/l02/a` を入れて「短くする」を押す → **「新しく作りました」** と、6文字のコードが出る
2. **同じ URL のまま**もう一度押す → **「登録済みの URL です（前と同じコード）」** と、**1と同じコード**が出る
3. 末尾に `/` を足して `https://example.com/l02/a/` で押す → **「新しく作りました」** と、**別のコード**が出る

3 は、要件（`docs/requirements.md`）に「登録済みかどうかは、送られた文字列が完全に一致するかで判定する。`https://example.com` と `https://example.com/` は別の URL として扱う」と決めてあるからです。人間の目には同じページでも、文字が1つ違えば「別の URL」として扱います。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

今回は、**ブラウザの Network タブ**と、**runserver のターミナル（SQL）**の2か所を見比べます。

**🤔 先に考える**: 同じ URL で2回目に「短くする」を押したとき、Django がデータベースに送る SQL は何種類だと思いますか？ **A. `SELECT`（探す）だけ** / **B. `SELECT` と `INSERT`（保存）の両方**。理由も一言どうぞ。

<details><summary>答え</summary>

**A. `SELECT` だけ** です。探して見つかったら、その行をそのまま返すので、保存（`INSERT`）はしません。下で実際に見ます。

</details>

### 見る手順

1. Chrome の開発者ツール（`Cmd + Option + I`）で **Network** タブを開き、🚫（Clear）で一覧を空にします。
2. ターミナル2で `Enter` を数回押して、空行を入れておきます（どこから新しい出力かを分かりやすくするため）。
3. まだ使っていない URL（例: `https://example.com/l02/b`）で「短くする」を押します。
4. **同じ URL のまま**もう一度押します。

**Network タブ**には、`shorten` が4行（`OPTIONS` と `POST` が2組）出ます。`POST` の行だけ比べます。

| 何回目 | Method | Status | Response の `shortCode` |
| --- | --- | --- | --- |
| 1回目 | `POST` | `201` | 例: `aB3xYz` |
| 2回目 | `POST` | **`200`** | **1回目と同じ** |

2回目の `POST` の Response を開くと、`id`・`createdAt`・`updatedAt` まで、**1回目とまったく同じ**です。新しく作っていないので、データは何も変わっていません。

**ターミナル2**（runserver）には、こう出ます（長いので途中を `…` にしています）。

```
1回目:
(0.001) SELECT … FROM `shortener_shorturl` WHERE `shortener_shorturl`.`url` = 'https://example.com/l02/b' ORDER BY `shortener_shorturl`.`id` ASC LIMIT 1; …
(0.002) INSERT INTO `shortener_shorturl` (`url`, `short_code`, `created_at`, `updated_at`) VALUES ('https://example.com/l02/b', 'aB3xYz', …);
"POST /shorten HTTP/1.1" 201 …

2回目:
(0.001) SELECT … FROM `shortener_shorturl` WHERE `shortener_shorturl`.`url` = 'https://example.com/l02/b' ORDER BY `shortener_shorturl`.`id` ASC LIMIT 1; …
"POST /shorten HTTP/1.1" 200 …
```

1回目は **SELECT → INSERT** の2つ、2回目は **SELECT だけ**です。🤔 の答えのとおりです。

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as ブラウザ（React の画面）
    participant D as Django（Ninja の窓口）
    participant DB as MySQL
    B->>D: POST /shorten {"url": "…/l02/b"}
    D->>DB: SELECT … WHERE url = '…/l02/b' LIMIT 1（穴①）
    alt 見つからなかった（1回目）
        DB-->>D: 0行 → None
        Note over D: make_code で6文字を作る
        D->>DB: INSERT（1行保存）
        D-->>B: 201 {"shortCode": "aB3xYz", …}
        Note over B: 「新しく作りました」（穴③）
    else 見つかった（2回目）
        DB-->>D: 1行 → その行
        D-->>B: 200 {"shortCode": "aB3xYz", …}（穴②で 200 の形を登録）
        Note over B: 「登録済みの URL です」（穴③）
    end
```

> 📇 **ステータスコード 200 と 201** — 正式名称: **200 OK** と **201 Created**（HTTP のステータスコード）
> かみくだくと: 200 は「うまくいきました」、201 は「うまくいって、**新しく1つ作りました**」という返事の番号です。
> 似た言葉との違い: どちらも「成功」を表す 2xx の仲間です。違いは「新しく作ったかどうか」だけで、本文の形は今回まったく同じです。
> この教材では: 新しく作ったら 201、登録済みなら 200。画面は本文を見なくても、番号だけで「どちらだったか」が分かります。根拠: https://developer.mozilla.org/ja/docs/Web/HTTP/Status

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。今回も、**前の穴を埋めて動かすと、次の穴の場所をエラーや画面が教えてくれる**ように作ってあります。

> ℹ️ 穴の状態では、Zed が `App.tsx` の `status` と `setStatus` に「使われていない」という波線を出します。穴③を書くと消えるので、気にせず進めてください。

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① 窓口の中<br/>まず探す。あれば 200 で返す"] --> B["穴② 窓口の入口<br/>200 の形も登録する"] --> C["穴③ 画面<br/>201 か 200 かで文を分ける"]
```

---

### チャンク①: 穴① — まず探し、あれば 200 で返す（`shortener/api.py` の `shorten`）

**🤔 先に考える**: 表から「`url` がこの値の行」を探すとき、見つからなかったら、どうなってほしいですか？ **A. エラーになって止まる** / **B. 「無かった」という印（`None`）が返ってきて、先へ進める**

<details><summary>答え</summary>

**B** です。今回、「見つからない」は**よくある普通のこと**です（初めて送られた URL なら、毎回そうなります）。普通のことでエラーになって止まると困るので、「無かった」を `None` で受け取って、「じゃあ新しく作ろう」と先へ進められる取り出し方を使います。

</details>

ここで使う取り出し方は、この回で**初めて**出てきます。なので1行目は、**完成した1行を見て、手で打ちます**（コピペはしないでください）。打つ前に、下の 🔬 の分解表を読みます。2行目と3行目は、第1回で使った部品の組み合わせなので、穴うめです。

**🎯 書くもの**: `shorten` 関数の中、`# ✍️ 第2回 穴①` の行の代わりに、次の3行を書きます。`short_url = ShortURL.objects.create(…)` の行より**上**です。

1. 表から、`url` が届いた `payload.url` と同じ行を、1件だけ取り出す（無ければ `None`）
2. もし見つかったら（`None` でなければ）
3. その行を、番号 200 と一緒に返す

**🔬 1行ずつ分解**（打つ前に読む）

```python
    existing = ShortURL.objects.filter(url=payload.url).first()
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `ShortURL.objects` | マネージャー（manager） | `ShortURL` の表を操作する窓口（第1回と同じ） | ― |
| `.filter(url=payload.url)` | フィルター（`QuerySet.filter`） | 「`url` 列が、届いた URL と同じ行」という**条件**を付ける。この時点では、まだデータベースに問い合わせない | 本編の第1部で、記事を絞り込むのに使ったもの |
| `.first()` | ファースト（`QuerySet.first`） | 条件に合う行を**1件だけ**取り出す。**1件も無ければ `None`** を返す。ここで初めて SELECT が送られる | `.get(url=…)` にすると、無いときに `DoesNotExist` というエラーになる（🧪 で試します） |
| `existing =` | 代入 | 取り出した行（または `None`）に `existing`（既にあるもの）という名前を付ける | ― |

> 📇 **`.first()`** — 正式名称: **`QuerySet.first()`**（Django の ORM）
> かみくだくと: 「条件に合うものの**先頭の1件**をちょうだい。無ければ `None` でいいよ」という取り出し方です。
> 似た言葉との違い: `.get(…)` = 「**ちょうど1件**あるはず」という取り出し方。0件なら `DoesNotExist`、2件以上なら `MultipleObjectsReturned` というエラーになる。`.first()` = 0件でもエラーにならず `None`。「無いかもしれない」ものを探すときは `.first()`、「必ずあるはず」のものを取るときは `.get()` を使います。
> どういう SQL になるか: ③ でターミナルに出た `… ORDER BY id ASC LIMIT 1` です。「先頭」を決めるために `id` の小さい順に並べ（`ORDER BY`）、1件だけ（`LIMIT 1`）取ります。
> 根拠: https://docs.djangoproject.com/ja/5.2/ref/models/querysets/#first

**✍️ 自分で書く**: 1行目は、上の1行を分解表を見ながら手で打ちます。2〜3行目は `___` を埋めます。

```python
    existing = ShortURL.objects.filter(url=payload.url).first()
    if existing is not ___:
        return Status(___, existing)
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `is not ___` | `.first()` が「無かった」ときに返すもの（🔁 の答え） |
| `Status(___,` | 登録済みのときに返す番号（③ の Network タブ） |

<details><summary>ヒント1: 使う部品の名前</summary>

`None`、`200`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 def shorten(request, payload: ShortenIn):
     # すでに同じ URL が登録されていたら、新しく作らずに、その行を 200 で返す
-    # ✍️ 第2回 穴①: ここを書く（3行）
+    existing = ShortURL.objects.filter(url=payload.url).first()
+    if existing is not None:
+        return Status(200, existing)

     short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
```

</details>

**▶️ 確かめる**: 保存して、画面で**まだ使っていない URL**（例: `https://example.com/l02/c`）を入れて、「短くする」を**2回**押します。

- **1回目**: 第1回と同じく、6文字のコードが出ます（201）。
- **2回目**: 画面は変わりません。Network タブの `POST` は **500**（赤字）です。
- **ターミナル2の最後の方**: 次のエラーが出ます。

```
ninja.errors.ConfigError: Schema for status 200 is not set in response dict_keys([201])
```

**探す（SELECT）までは動いて、見つかった行を 200 で返そうとしたところで、Ninja に止められました。** 次の穴②で直します。

> ブラウザの Console タブには `SyntaxError: Unexpected token …` のような赤い行も出ます。これは、500 のときに Django が返したエラーの文章を、画面が JSON として読もうとして失敗したものです。原因はターミナル2のエラーの方なので、こちらは気にしなくて大丈夫です。

**🔎 答えの見つけ方**: エラーは**最後の行を、後ろから読みます**。`dict_keys([201])` は「登録されている番号の一覧は 201 だけ」、`Schema for status 200 is not set` は「200 のときの形（スキーマ）が登録されていない」という意味です。「200 を返そうとしたけど、200 は登録されていない」と分かります。

**📖 しくみ**

- **何をしているか**: 新しく作る前に、同じ URL の行がすでに表にあるかを1件だけ探しています。見つかったら、その行を 200 で返して、関数をそこで終わらせます。見つからなければ、`if` の中には入らずに、下の `create`（第1回で書いた、新しく作る処理）へ進みます。
- **なぜ必要か**: 探さずに毎回 `create` すると、同じ URL に何個もコードができてしまいます（① の「困ること」）。要件にも「すでに登録済みの URL なら、新しく作らずに既存のコードを返す」と書いてあります。
- **どういう原理で動くか**: `.filter(url=…)` を呼んだ時点では、Django は「こういう条件で探す」という**予定**（QuerySet）を作るだけで、まだデータベースには問い合わせません。`.first()` が呼ばれた瞬間に、Django は予定を SQL（`SELECT … WHERE url = … ORDER BY id LIMIT 1`）に変えて MySQL に送ります。MySQL が1行返せば、Django はそれを `ShortURL` の1件に変えて返し、0行なら `None` を返します。`return` は関数をその場で終わらせるので、見つかったときは下の `create` まで進みません。

---

### チャンク②: 穴② — 200 のときの形も登録する（`shortener/api.py` の `@api.post`）

**🤔 先に考える**: チャンク①のエラーは、`@api.post(…)` の `response={201: ShortURLOut}` に 200 が無いことが原因でした。200 のときの本文の形は、201 のときと**同じ**ですか、**違います**か？（③ の Network タブを思い出してください）

<details><summary>答え</summary>

**同じ**です。③ で、2回目（200）の Response は、1回目（201）とまったく同じ形（`id`・`url`・`shortCode`・`createdAt`・`updatedAt`）でした。なので、200 にも同じ `ShortURLOut` を登録します。

</details>

**🎯 書くもの**: `# ✍️ 第2回 穴②` のすぐ下の行（`@api.post(…)`）の `response=` に、**「200 のときも `ShortURLOut` の形で返す」**を足します。書き終えたら、`# ✍️ 第2回 穴②` のコメント行は消してください。

**✍️ 自分で書く**（穴うめ）: `response=` は「番号: 形」を並べた辞書（dict）です。第1回では `201: ShortURLOut` の1組だけでした。

```python
@api.post("/shorten", response={___: ShortURLOut, 201: ShortURLOut}, by_alias=True)
```

<details><summary>ヒント1</summary>

`___` には、登録済みのときに返す番号が入ります。

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 
 
-# ✍️ 第2回 穴②: response に、200 のときの形も足す（この下の1行を書き換える）
-@api.post("/shorten", response={201: ShortURLOut}, by_alias=True)
+@api.post("/shorten", response={200: ShortURLOut, 201: ShortURLOut}, by_alias=True)
 def shorten(request, payload: ShortenIn):
     # すでに同じ URL が登録されていたら、新しく作らずに、その行を 200 で返す
```

</details>

**▶️ 確かめる**: 保存して、チャンク①で使った URL（`https://example.com/l02/c`）で、もう一度「短くする」を押します。

- **Network タブ**: `POST` が **200** になり、Response に**1回目と同じ `shortCode`** が入っています。
- **画面**: 1回目と同じコードが出ます。でも、まだ「新しく作ったのか、登録済みだったのか」は画面からは分かりません。これを穴③で出します。

テストも動かしてみましょう。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

→ **4 passed** と出れば、Django の側はできあがりです（第2回で足したテスト2つも通ります）。

**🔎 答えの見つけ方**: 「Ninja が何番を受け付けるか」は、`@api.post(…)` の `response=` を見れば分かります。ブラウザで http://localhost:8001/docs を開くと、`POST /shorten` の Responses の欄に、登録した番号（200 と 201）が並んでいるのも確かめられます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `response={…}` | レスポンス（response schema） | 「この窓口は、何番のとき、どの形で返すか」の一覧 | ― |
| `200: ShortURLOut` | キーと値の組 | 「200 のときは `ShortURLOut` の形で返す」 | 無いと、200 を返そうとしたときに `ConfigError`（チャンク①で見たエラー） |
| `201: ShortURLOut` | キーと値の組 | 「201 のときも `ShortURLOut` の形で返す」（第1回から） | ― |

**📖 しくみ**

- **何をしているか**: Django Ninja に「この窓口は、200 と 201 の2種類の返事をする。どちらも `ShortURLOut` の形」と伝えています。
- **なぜ必要か**: Ninja は、返事を JSON にする前に、`response=` の一覧で「その番号のときの形」を探し、その形に合わせて項目を選んだり名前を camelCase に変えたりします。一覧に無い番号を返そうとすると、「どの形にすればいいか分からない」ので、勝手な形で返さずにエラーで止めます。これは、**決めていない形のデータを、うっかり外に出さないため**の安全装置です。
- **どういう原理で動くか**: `return Status(200, existing)` が実行されると、Ninja はまず番号 200 を取り出し、`response=` の辞書から `200` のキーを探します。見つかった `ShortURLOut` に `existing`（`ShortURL` の1行）を当てはめ、`id`・`url`・`short_code`… を取り出して `shortCode` などの名前に変え、JSON の文字列にして、番号 200 と一緒にブラウザへ返します。この「番号ごとの形の一覧」は、`/docs` の画面（OpenAPI）を作るのにも使われています。

---

### チャンク③: 穴③ — 201 か 200 かで、出す文を分ける（`frontend/src/App.tsx`）

ここは React の書き方で、本編の第4部で何度も書いたものの組み合わせです。なので、**日本語の説明（🎯）だけを見て書きます**。分からなくなったら、ヒント1 → ヒント2 → 答え の順に開けてください。

**🤔 先に考える**: 画面が「新しく作ったのか、登録済みだったのか」を知るには、Django の返事のどこを見ればいいですか？ **A. 本文（JSON）の中身** / **B. 返事の番号（ステータスコード）**

<details><summary>答え</summary>

**B. 返事の番号** です。本文は 201 でも 200 でもまったく同じ形なので、本文を見ても区別できません。区別できるのは番号だけです。そのために、穴②まででわざわざ 201 と 200 を使い分けました。

</details>

**🎯 書くもの**: 2か所に、1行ずつ書きます。

- **穴③-1**（`handleSubmit` の中、`setResult(…)` の**上**）: `fetch` の返事 `res` の**番号**を、`status` に入れる
  - 入れ物（`const [status, setStatus] = useState<number | null>(null)`）は、もう用意してあります
- **穴③-2**（`<div className="result">` のすぐ下）: `status` が `201` なら「新しく作りました」、そうでなければ「登録済みの URL です（前と同じコード）」と、`<p>` で出す

どちらも、`✍️ 第2回 穴③` のコメントの代わりに書いてください（コメントは消します）。

<details><summary>ヒント1: 使う部品の名前</summary>

- 穴③-1: `setStatus`、`res.status`
- 穴③-2: `{ }`（JSX の中で JavaScript を書く）、三項演算子 `条件 ? A : B`、`===`

</details>

<details><summary>ヒント2: 骨組み</summary>

```tsx
        setStatus(___);
```

```tsx
                    <p>{___ === ___ ? "新しく作りました" : "登録済みの URL です（前と同じコード）"}</p>
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
             body: JSON.stringify({ url }),
         });
-        // ✍️ 第2回 穴③-1: 返事の番号を status に入れる（1行）
+        setStatus(res.status);
         setResult(await res.json());
     }
```

```diff
             {result && (
                 <div className="result">
-                    {/* ✍️ 第2回 穴③-2: status が 201 なら「新しく作りました」、… */}
+                    <p>
+                        {status === 201
+                            ? "新しく作りました"
+                            : "登録済みの URL です（前と同じコード）"}
+                    </p>
                     <p>
                         短縮コード: <strong>{result.shortCode}</strong>
```

1行で書いても、保存すると Zed が上のように折り返して整形します。どちらも同じ意味です。

</details>

**▶️ 確かめる**: 保存して、画面で確かめます。

- まだ使っていない URL（例: `https://example.com/l02/d`）で押す → **「新しく作りました」**
- 同じ URL でもう一度押す → **「登録済みの URL です（前と同じコード）」** と、同じコード
- Zed の、`status` と `setStatus` の波線が消えている

型チェックも動かしておきます。

```sh
# projects/url-shortening-service/frontend/ で
npx tsc -b
```

→ 何も出なければ OK です。

**🔎 答えの見つけ方**: 画面に何も出ないときは、Chrome の DevTools の **Console** タブの赤い行を見ます。出る文が思ったものと違うときは、Network タブの `POST` の **Status** の列で、Django が実際に何番を返したかを確かめます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `res.status` | ステータス（`Response.status`） | `fetch` の返事の番号（201 や 200）。数値 | `res.ok` は「200〜299 なら true」なので、201 と 200 を区別できない |
| `setStatus(res.status)` | セッター（React の state 更新） | 番号を `status` に覚えさせる。覚えると画面が描き直される | 書かないと `status` がずっと `null` のままで、いつも「登録済み」と出てしまう |
| `{ … }`（JSX の中） | 式の埋め込み（JSX expression） | JSX の中で、JavaScript の式の結果を表示する | ― |
| `status === 201` | 厳密等価演算子（strict equality） | 「`status` が数値の 201 と同じか」 | `==` でも動くが、型まで比べる `===` が決まり |
| `条件 ? A : B` | 三項演算子（conditional operator） | 条件が正しければ A、違えば B | ― |

**📖 しくみ**

- **何をしているか**: `fetch` が受け取った返事の番号を React の state（`status`）に覚えさせ、その番号によって画面に出す文を切り替えています。
- **なぜ必要か**: 本文は 201 でも 200 でも同じ形なので、番号を覚えておかないと、画面はどちらだったのかを知る手段がありません。利用者にとっては、「新しく作られた」のか「前のものが返ってきた」のかで、次にとる行動（たとえば、前に共有した短縮 URL をそのまま使えると分かる）が変わります。
- **どういう原理で動くか**: 「短くする」を押すと `handleSubmit` が動き、`fetch` が Django へ POST します。返事が届くと、`res` には番号（`res.status`）と本文の両方が入っています。`setStatus(res.status)` と `setResult(…)` が呼ばれると、React は「state が変わった」と気づいて `App` をもう一度呼び直し（再レンダー）、新しい `status` の値で JSX を作り直します。そのとき、三項演算子が `status === 201` を調べて、出す文を1つ選びます。

---

### 🧪 壊してみる（チャンク①の取り出し方で）

`shortener/api.py` の穴①の1行目を、次のように `.get(…)` に変えて保存します。

```python
    existing = ShortURL.objects.get(url=payload.url)
```

**予想**: **まだ使っていない URL** で「短くする」を押すと、どうなると思いますか？ **A. いつもどおり 201** / **B. 500 になる**

<details><summary>結果</summary>

**B. 500** になります。ターミナル2の最後の行はこうです。

```
shortener.models.ShortURL.DoesNotExist: ShortURL matching query does not exist.
```

「条件に合う `ShortURL` がありません」というエラーです。`.get()` は「**ちょうど1件あるはず**」という取り出し方なので、0件だと `None` を返さずにエラーで止まります。チャンク①の分解表の `.first()` の行（「無いときに `DoesNotExist` になる」）と同じことが起きています。初めての URL は必ず0件なので、`.get()` ではこのアプリは毎回壊れます。

</details>

確かめたら、`.filter(url=payload.url).first()` に**戻して保存**してください。

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、② で見本を触ったときと同じことを、自分で書いたコードで確かめます。

1. まだ使っていない URL で押す → **「新しく作りました」**
2. 同じ URL でもう一度押す → **「登録済みの URL です（前と同じコード）」** と、**1と同じコード**
3. 末尾に `/` を足して押す → **「新しく作りました」** と、**別のコード**
4. ターミナル2で、1回目は **SELECT と INSERT**、2回目は **SELECT だけ** が出ている
5. テストと型チェックを動かす

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 4 passed
cd frontend && npx tsc -b   # → 何も出なければ OK
```

6. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff l02-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

---

## ✏️ 自分で地図を描く

今回は、**箱の数だけ**を決めた地図です。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
ブラウザ ──POST /shorten {"url": …}──▶ Django の shorten
                                        │
                         ＿＿＿（穴①: 何をする？）
                           ├─ 見つかった ──▶ ＿＿＿ 番で返す（穴②で何を登録した？）
                           └─ 見つからない ─▶ make_code → ＿＿＿（SQL は？）→ 201 で返す
ブラウザ ◀── 番号 ──── Django
   └─ ＿＿＿（穴③: 番号で何を分ける？）
```

<details><summary>答え合わせ</summary>

1. `.filter(url=…).first()` で、同じ URL の行を1件だけ探す（SQL は `SELECT … LIMIT 1`。無ければ `None`）
2. `200`（`response=` に `200: ShortURLOut` を登録した）
3. `INSERT`（`ShortURL.objects.create`）
4. `res.status` を `status` に覚え、201 なら「新しく作りました」、それ以外なら「登録済み」と出し分ける

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: 「同じものは作らない」は保存のときに勝手に防がれると思っていたけど、実は保存の前に自分で探す必要があった。

## ✅ できるようになったこと

- [ ] 同じ URL を2回送ったときの違い（201 と 200、SELECT+INSERT と SELECT だけ）を、Network タブとターミナルで見つけて説明できる
- [ ] 「無いかもしれない」ものを探すときに、`.get()` ではなく `.filter(…).first()` を使う理由を説明できる
- [ ] 画面が「新しく作ったか、登録済みか」を、本文ではなく番号で見分けている理由を説明できる

## ⏭️ 次の問い（第3回）

ここまでのアプリは、入力欄に `abc` や `javascript:alert(1)` のような **URL ではないもの**を入れても、そのまま保存してしまいます（試してみてください）。要件では、こうした入力は **400** で弾き、「何がダメだったのか」を日本語で返すことになっています。

→ **送られてきた文字列が「ちゃんとした URL か」は、どこで、どうやって確かめればいいでしょう？ そして、ダメだったことを画面にどう伝えればいいでしょう？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | ターミナル2（runserver）とターミナル3（`npm run dev`）が止まっていないか。`docker compose ps` で `db` が `running` か |
| **Q2. 何て言ってる？** | ターミナル2の**最後の1行**。Chrome の DevTools の **Console** タブの赤い行 |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`200` 登録済み / `201` 新しく作った / `422` 書き方がちがう / `500` Django の中でこわれた → Q2 へ） |
