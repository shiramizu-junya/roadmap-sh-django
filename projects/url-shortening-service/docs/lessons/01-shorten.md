# 第1回: URL を入れて「短くする」を押すと、短縮コードが画面に出る

**重要度**: 🔴 毎日使う — 「画面で入力 → API に送る → データベースに保存 → 結果を画面に出す」という一往復は、ほとんどすべての Web アプリの機能の基本形だからです。
**前提**: 本編の第1部（Ninja で API を作る）と第4部（React から API を呼ぶ）。
**この回で新しく学ぶこと**: **推測されにくいランダムな文字列の作り方**（`secrets` モジュール）。それ以外は本編で一度書いたことの組み合わせです。
**書く量**: 3か所、合わせて6行。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

本編の第4部で、React の画面（`localhost:5173`）から Django の API（`localhost:8000`）を呼んだとき、そのままではブラウザに止められました。Django 側に何を足して、呼べるようにしましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

**CORS**（コルス）の設定です。`django-cors-headers` を入れて、`CORS_ALLOWED_ORIGINS` に画面の住所を書きました。

ブラウザは、画面を表示しているサーバー（オリジン）と違うサーバーへの通信を、相手のサーバーが「この画面からならいいよ」と返事をしてくれたときだけ許します。今回のアプリも、画面は `localhost:5174`、API は `localhost:8001` と別々なので、同じ設定がすでに入っています（`shortener_project/settings.py` の最後の行）。この回の ③ で、その「返事」を実際に目で見ます。

</details>

---

## ① 今日できるようになること

画面の入力欄に長い URL を入れて **「短くする」を押すと、6文字の短縮コードが画面に出る** ようになります。

```mermaid
flowchart LR
    A["入力欄に<br/>https://example.com/very/long/path"] -->|「短くする」を押す| B["短縮コード: reWBnW<br/>元の URL: https://example.com/very/long/path"]
```

**実務では、こんな場面で役立ちます。**

- 社内のチャットやメールで、とても長い URL（検索条件が付いた管理画面の URL など）を共有するとき、短い URL にすると読みやすく、途中で切れて壊れることもなくなります。
- SMS のように文字数が限られる通知や、紙に印刷する QR コードでは、URL が短いほど扱いやすくなります。
- そしてもっと大事なのは、今日作る **「画面 → API → データベース → 画面」の一往復** です。会員登録、投稿、注文など、あなたがこれから作るどの機能も、この一往復の形をしています。今日はその一往復を、画面の裏まで目で追いかけます。

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。

```mermaid
flowchart LR
    subgraph ブラウザ["ブラウザ（localhost:5174）"]
        R["React の画面<br/>frontend/src/App.tsx<br/>✍️ 穴①: 送り方"]
    end
    subgraph Django["Django（localhost:8001）"]
        N["Ninja の窓口 POST /shorten<br/>shortener/api.py の shorten<br/>✍️ 穴②: 保存して返す"]
        M["コードを作る関数<br/>shortener/api.py の make_code<br/>✍️ 穴③: ランダムな6文字"]
    end
    DB[("MySQL<br/>データベース shortener<br/>表 shortener_shorturl")]
    R -- "①' 通信（JSON）" --> N
    N -- "呼ぶ" --> M
    N -- "保存（INSERT）" --> DB
    N -- "②' 返事（JSON）" --> R
```

> 図の中の `①'` `②'` は、③ で Network タブに出てくる通信の番号です。

---

## 🛠️ 準備（毎回）

ターミナルを3つ使います。どれもリポジトリ（`roadmap-sh-django`）の中で打ちます。

| ターミナル | 打つ場所 | コマンド | 何が起きるか |
| --- | --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` | MySQL の箱が起動する（本編と同じ箱） |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` | API が `localhost:8001` で動く。**このターミナルの最後の行が、あとで大事な手がかりになります** |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` | 画面が `localhost:5174` で動く |

<details><summary>ブレークポイントで止めて調べたいとき（Zed のデバッガ）</summary>

ターミナル2のコマンドを、次に替えて起動します。

```sh
# projects/url-shortening-service/ で
DEBUGPY=1 uv run python manage.py runserver 8001
```

`debugpy: 127.0.0.1:5678 で接続を待っています` と出たら、Zed のデバッガで **「Django: サーバにアタッチ」** を選びます（本編と同じ設定 `.zed/debug.json` を使います）。そのあと、止めたい行にブレークポイントを置いて、画面で「短くする」を押します。

本編の runserver も `DEBUGPY=1` で同時に動かすと、どちらも 5678 番を使おうとしてぶつかります。デバッグするのは片方だけにしてください。

</details>

<details><summary>最初の1回だけ必要なこと（もう済んでいれば飛ばす）</summary>

- データベースを作る（済み）: `docs/setup-db.sql`
- `.env` を作る（済み）: `projects/url-shortening-service/.env`
- 表を作る: `projects/url-shortening-service/` で `uv run python manage.py migrate`
- 画面の部品を入れる: `projects/url-shortening-service/frontend/` で `npm install`

</details>

---

## ② 完成見本を触る

まず、この回の**完成版（見本）**を動かして、「今日はこれを作るんだ」と体で分かってから始めます。

今、手元のファイルは「穴」が空いた状態（タグ `l01-holes`）です。穴のある2つのファイルだけを、見本（タグ `l01-sample`）の中身に一時的に入れ替えます。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l01-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

`git restore --source=<タグ> -- <ファイル>` は、「指定したファイルだけを、その時点の中身に書き戻す」コマンドです。ほかのファイル（この教材も）はそのまま残ります。runserver と `npm run dev` は、ファイルが変わったことに自分で気づいて読み込み直すので、起動し直す必要はありません。

ブラウザ（Chrome）で **http://localhost:5174** を開き、次の3つを確かめてください。

1. 入力欄に `https://example.com/very/long/path` を入れて「短くする」を押す → 下の枠に **6文字の短縮コード** が出る
2. もう一度、同じ URL で押す → **さっきと違うコード** が出る（今はまだ、同じ URL でも毎回新しく作ります。これは第2回の題材です）
3. データベースに本当に入ったかを、ターミナル2とは別のターミナルで確かめる

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell -c "from shortener.models import ShortURL; print(list(ShortURL.objects.values('id', 'short_code', 'url')))"
```

→ `[{'id': 1, 'short_code': '…', 'url': 'https://example.com/very/long/path'}, …]` のように、押した回数ぶんの行が出れば OK です。

見本を触り終えたら、**まだ穴の状態には戻らずに**、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

「短くする」を押したとき、画面の裏で何が起きているのかを見ます。

**🤔 先に考える**: 「短くする」を1回押すと、ブラウザと Django の間で通信は何回起きると思いますか？ **A. 1回** / **B. 2回**。理由も一言どうぞ（当てずっぽうで大丈夫です）。

<details><summary>答え</summary>

**B. 2回** です。1回目は「送ってもいいですか？」という確認、2回目が本番の送信です。下で実際に数えます。

</details>

### 見る手順

1. Chrome で `localhost:5174` を開いたまま、**開発者ツール**（DevTools）を開きます。Mac なら `Cmd + Option + I` です。
2. 上に並んだタブから **Network**（ネットワーク）を選びます。
3. Network タブの左上にある 🚫（Clear）を押して、一覧を空にします。
4. 画面で「短くする」を押します。
5. 一覧に `shorten` という名前の行が **2つ** 増えます。

| 番号 | Name | Method（送り方） | Status（返事の番号） | Type | 何の通信か |
| --- | --- | --- | --- | --- | --- |
| ①' | `shorten` | `OPTIONS` | `200` | `preflight` | 「この画面から POST で JSON を送ってもいいですか？」という**事前の確認** |
| ②' | `shorten` | `POST` | `201` | `fetch` | 本番の送信。URL を送り、短縮コードを受け取る |

> Method の列が無いときは、列の見出し（Name や Status の所）を右クリックして **Method** にチェックを入れます。2行が見つからないときは、Network タブの上の絞り込みが **All** になっているか確かめてください。
>
> `OPTIONS` の行が出ないときは、**5秒ほど待ってから**もう一度押してください。ブラウザは事前の確認の結果をしばらく覚えていて、覚えている間は確認を省きます。この学習用のアプリでは、毎回確認が見えるように、覚える時間をいちばん短く（`shortener_project/settings.py` の `CORS_PREFLIGHT_MAX_AGE = 0`）しています。何も指定しないと、ブラウザは5秒だけ覚えます（根拠: https://fetch.spec.whatwg.org/#http-access-control-max-age ）。

6. ②' の `POST` の行をクリックし、右に出るタブを順に見ます。
   - **Payload**（送った中身）: `{"url": "https://example.com/very/long/path"}` — 画面が送ったもの
   - **Response**（返ってきた中身）: `{"id": …, "url": …, "shortCode": "…", "createdAt": …, "updatedAt": …}` — Django が返したもの
   - **Headers** の Response Headers: `access-control-allow-origin: http://localhost:5174` — これが 🔁 で思い出した CORS の「この画面からならいいよ」という返事です
7. ターミナル2（runserver）の最後の2行も見てください。同じ2回の通信が、Django の側からも見えます。

```
"OPTIONS /shorten HTTP/1.1" 200 0
"POST /shorten HTTP/1.1" 201 161
```

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as ブラウザ（React の画面）
    participant D as Django（Ninja の窓口）
    participant DB as MySQL
    Note over B: 「短くする」を押す（穴① の fetch が動く）
    B->>D: ①' OPTIONS /shorten（送ってもいい？）
    D-->>B: 200 + access-control-allow-origin（この画面ならいいよ）
    B->>D: ②' POST /shorten {"url": "…"}
    Note over D: 穴② shorten が動き、<br/>穴③ make_code で6文字を作る
    D->>DB: INSERT（url と short_code を1行保存）
    DB-->>D: 保存できた（id が決まる）
    D-->>B: 201 {"id", "url", "shortCode", "createdAt", "updatedAt"}
    Note over B: 返ってきた shortCode を画面に出す
```

> 📇 **プリフライトリクエスト** — 正式名称: **preflight request**（CORS preflight request）
> かみくだくと: ブラウザが本番の送信の前に、相手のサーバーへ「この画面から、この送り方で送ってもいいですか？」と聞く**事前の確認**の通信です。
> いつ起きるか: 別のサーバー（オリジン）に送るときで、しかも `Content-Type: application/json` のように「ふつうのフォーム送信ではしない送り方」をするとき、ブラウザが自動で送ります。JavaScript のコードには1行も書いていません。
> この教材では: Network タブの `OPTIONS` の行（①'）。Django 側では `corsheaders` の部品が返事をしています。

**もう1つ気づいてほしいこと**: Response の項目名は `shortCode`・`createdAt` ですが、データベースの列の名前は `short_code`・`created_at` です。Python では単語を `_` でつなぐ書き方（snake_case）が決まりですが、出典の課題（roadmap.sh）の JSON は大文字でつなぐ書き方（camelCase）です。この変換は、見本の `ShortURLOut` にある `alias_generator=to_camel` と、窓口の `by_alias=True` がしています。**今回は見るだけ**にして、詳しくはあとの回で扱います。

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

`git restore -- <ファイル>`（`--source` なし）は、「最後にコミットした中身（＝穴の状態）に戻す」という意味です。`git status` で何も出なければ、戻っています。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。**前の穴を埋めて「短くする」を押すと、次の穴の場所をエラーが教えてくれる**ように作ってあります。

> ⚠️ 書いている途中でエディタが自動保存すると、runserver が書きかけのファイルを読み込んで止まることがあります。止まったら、書き終えて保存し直してください。それでも動かなければ、ターミナル2で `Ctrl + C` を押してから runserver を起動し直します。

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① 画面<br/>POST で JSON を送る"] --> B["穴② 窓口<br/>保存して 201 を返す"] --> C["穴③ 関数<br/>ランダムな6文字を作る"]
```

---

### チャンク①: 穴① — 画面から POST で JSON を送る（`frontend/src/App.tsx`）

**🤔 先に考える**: 穴①は今、`fetch(住所, { })` のように**設定が空っぽ**です。この状態で「短くする」を押すと、ブラウザはどの送り方（メソッド）で送ると思いますか？ **A. GET** / **B. POST**

<details><summary>答え</summary>

**A. GET** です。`fetch` は、送り方を書かなければ GET で送ります。試しに今のまま押してみてください。Network タブに `shorten` が **1行だけ** 出て、Method は `GET`、Status は **405**（Method Not Allowed: その送り方は受け付けていません）になります。Django の窓口は `@api.post` なので、POST しか受け付けないからです。

GET のときはプリフライト（OPTIONS）も出ません。JSON を送るという「ふつうでない送り方」をしていないからです。

</details>

**🎯 書くもの**: `fetch` の2つ目の引数（`{ }` の中）に、「**POST で送る**」「**中身は JSON だと伝える**」「**中身は `{ url }` を JSON の文字列にしたもの**」の3行を書きます。`// ✍️ 第1回 穴①` の行の代わりに書いてください。

**✍️ 自分で書く**（穴うめ）: 本編の第4部で、ログインやカートの画面から POST したときと同じ形です。`___` を埋めてください。

```tsx
    const res = await fetch(`${API_URL}/shorten`, {
      method: ___,
      headers: { 'Content-Type': ___ },
      body: ___({ url }),
    })
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `method` | ③ の Network タブの Method の列 |
| `'Content-Type'` | ③ で見た Payload が何の形式だったか（JSON の正式な種類名） |
| `body` | JavaScript のオブジェクトを JSON の**文字列**に変える関数（本編の第4部で使いました） |

<details><summary>ヒント1: 使う部品の名前</summary>

`'POST'`、`'application/json'`、`JSON.stringify`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
     event.preventDefault() // フォームの既定の動き（ページの再読み込み）を止める
     const res = await fetch(`${API_URL}/shorten`, {
-      // ✍️ 第1回 穴①: ここを書く（3行）
+      method: 'POST',
+      headers: { 'Content-Type': 'application/json' },
+      body: JSON.stringify({ url }),
     })
     setResult(await res.json())
```

見本と見比べるなら: `git diff l01-sample -- projects/url-shortening-service/frontend/src/App.tsx`（何も出なければ、見本と同じです）

</details>

**▶️ 確かめる**: 保存して、画面で「短くする」を押します。

- **画面**: まだ何も出ません。これで正しいです（穴②③が空なので、Django が正しい返事を返せていません）。
- **Network タブ**: `OPTIONS`（200）と `POST`（**500**、赤字）の2行が出れば OK です。2行になったのは、JSON で送るようになってプリフライトが起きたからです。
- **ターミナル2（runserver）の最後の方**: `NotImplementedError: ✍️ 第1回 穴② がまだ空です` が出ます。**画面からの通信が Django まで届き、次は穴②だ**、と教えてくれています。

**🔎 答えの見つけ方**: 「どの送り方で届いたか」は Network タブの Method の列、「Django の中で何が起きたか」は runserver のターミナルの**最後の1行**を見ます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `method: 'POST'` | メソッド（HTTP method） | 「新しく作ってください」という送り方で送る | 書かないと GET になり、405 が返る |
| `headers: { … }` | ヘッダー（request headers） | 本文の外に付ける「送り状」 | 書かないと、本文の種類が伝わらない |
| `'Content-Type': 'application/json'` | コンテントタイプ（Content-Type） | 送り状に「中身は JSON です」と書く | これを書くと、プリフライト（①'）が起きるようになる |
| `body: JSON.stringify({ url })` | ボディ（request body）、ジェイソン ストリンギファイ | 入力欄の値を `{"url": "…"}` という JSON の**文字列**にして、本文に入れる | 書かないと本文が空になり、Django は「本文（payload）がありません」（422）と返す |
| `{ url }` | 省略記法（shorthand property） | `{ url: url }` の短い書き方。キーも値も `url` | ― |

**📖 しくみ**

- **何をしているか**: ブラウザに「`localhost:8001/shorten` へ、POST で、JSON の本文 `{"url": "…"}` を送ってください」と頼んでいます。
- **なぜ必要か**: Django の窓口は `@api.post("/shorten")` で、「POST で、本文に `url` がある通信」だけを受け付けるように作られています。送り方（method）と中身（body）の両方がそろわないと、窓口は通信を受け取ってくれません。
- **どういう原理で動くか**: 「短くする」を押すと、まず React が `handleSubmit` を呼びます。`handleSubmit` の中の `fetch` が、ブラウザに通信を頼みます。ブラウザは、送り先が別のオリジン（8001番）で、しかも `Content-Type: application/json` なので、まず自分から `OPTIONS` の確認（①'）を送ります。Django の `corsheaders` が「5174 からならいいよ」と返すと、ブラウザは本番の `POST`（②'）を送ります。届いた本文は、Django Ninja が `ShortenIn`（`url: str`）の形と見比べてから、`shorten` 関数の `payload` に渡します。

---

### チャンク②: 穴② — 届いた URL を保存して、201 と一緒に返す（`shortener/api.py` の `shorten`）

**🤔 先に考える**: 新しく1行を作ったときに返す番号は、どちらがふさわしいと思いますか？ **A. 200（OK）** / **B. 201（Created）**。理由も一言どうぞ。

<details><summary>答え</summary>

**B. 201** です。200 は「うまくいきました」という広い意味の返事、201 は「**新しく作りました**」という、もっと具体的な返事です。要件（`docs/requirements.md`）でも、新しく作ったときは 201、すでにある URL のときは 200 と、使い分けることになっています。使い分けると、画面の側が番号だけで「新しく作られたのか、前からあったのか」を区別できます。

</details>

**🎯 書くもの**: `shorten` 関数の中に、次の2行を書きます。`# ✍️ 第1回 穴②` の行と、その下の `raise …` の行の代わりに書いてください。

1. 届いた `url` と、`make_code()` で作ったコードを使って、`ShortURL` の表に1行保存する
2. 保存した行を、番号 201 と一緒に返す

**✍️ 自分で書く**（穴うめ）: 1行目は本編の第1部で記事を作ったときと同じ形です。2行目の `Status` は、本編で書いた `return 201, post` という書き方の新しい形です（下の 📇 を見てください）。

```python
    short_url = ShortURL.objects.___(url=___, short_code=___)
    return ___(201, short_url)
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| `objects.___` | 本編の第1部で、新しい行を作って保存したときのメソッド |
| `url=___` | 届いた本文は `payload` に入っています。その中の `url` |
| `short_code=___` | すぐ上で定義されている、コードを作る関数を呼ぶ |
| `return ___(` | ファイルの先頭で `from ninja import …` している、返事の番号を付ける部品 |

<details><summary>ヒント1: 使う部品の名前</summary>

`create`、`payload.url`、`make_code()`、`Status`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 @api.post("/shorten", response={201: ShortURLOut}, by_alias=True)
 def shorten(request, payload: ShortenIn):
-    # ✍️ 第1回 穴②: ここを書く（2行）。下の raise の行は、書き終えたら消す
-    raise NotImplementedError("✍️ 第1回 穴② がまだ空です")
+    short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
+    return Status(201, short_url)
```

</details>

> 📇 **Status** — 正式名称: **`ninja.Status`**（Django Ninja 1.7 から）
> かみくだくと: 「返事の番号」と「返事の中身」をひとまとめにして Ninja に渡す入れ物です。
> 似た書き方との違い: 本編では `return 201, post` のように番号と中身を並べて返しました。Django Ninja 1.7 ではこの書き方は**古い書き方（deprecated）**になり、テストを動かすと `DeprecationWarning: Returning tuple (status_code, response) is deprecated. Use Status(status_code, response) instead.` という警告が出ます。新しく書くときは `Status(201, …)` を使います。
> この教材では: `return Status(201, short_url)`。Ninja はこの 201 を見て、`response={201: ShortURLOut}` の `ShortURLOut` の形に整えて返します。

**▶️ 確かめる**: 保存して、画面で「短くする」を押します。

- **Network タブ**: `POST` はまだ **500** です。
- **ターミナル2の最後の方**: 今度は `NotImplementedError: ✍️ 第1回 穴③ がまだ空です` に変わります。**穴②を通り過ぎて `make_code()` を呼ぶところまで進んだ**ので、メッセージが穴③に変わりました。

**🔎 答えの見つけ方**: 「Python のどの行で止まったか」は、runserver のターミナルのエラーの、**最後の行と、そのすぐ上の `File "…", line …`** を見ます。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `ShortURL.objects` | マネージャー（manager） | `ShortURL` の表を操作する窓口 | ― |
| `.create(…)` | クリエイト（`QuerySet.create`） | 1行ぶんのデータを作り、すぐに保存（INSERT）する | `ShortURL(…)` だけだと、作るだけで保存されない |
| `url=payload.url` | キーワード引数 | 表の `url` 列に、届いた本文の `url` を入れる | ― |
| `short_code=make_code()` | 関数の呼び出し | 表の `short_code` 列に、作った6文字を入れる | 同じコードが2回出ると、`unique=True` のため保存で失敗する（第3回以降の題材） |
| `return Status(201, short_url)` | ステータス（`ninja.Status`） | 「201 で、この行を返す」と Ninja に伝える | 今は返事の形が `201` の1つだけなので、番号を付けなくても 201 になる。第2回で「登録済みなら 200」も返すようになると、どちらの番号かを `Status` で必ず伝える必要がある |

**📖 しくみ**

- **何をしているか**: 届いた URL と新しいコードを1行として MySQL に保存し、保存した行を「新しく作りました（201）」という番号と一緒に返しています。
- **なぜ必要か**: 保存しないと、あとで短縮コードから元の URL を探せません。また、保存した行を返すことで、`id` や `createdAt` のように**データベースが決めた値**まで画面に伝えられます。
- **どういう原理で動くか**: `create` が呼ばれると、Django の ORM が `INSERT INTO shortener_shorturl (…) VALUES (…)` という SQL を作って MySQL に送ります。MySQL は行を保存して新しい `id` を決め、ORM がその `id` を `short_url` に書き戻します。`created_at` と `updated_at` は、モデルの `auto_now_add` と `auto_now` によって、Django が保存の直前に今の時刻を入れています。最後に Ninja が `Status` の 201 を見て、`short_url` を `ShortURLOut` の形（camelCase の JSON）に変えて返します。

---

### チャンク③: 穴③ — 推測されにくいランダムな6文字を作る（`shortener/api.py` の `make_code`）

ここが、この回で**初めて**出てくる書き方です。なので、穴うめではなく、**完成した1行を見て、手で打ちます**（コピペはしないでください）。打つ前に、先に 🔬 の分解表を読みます。

**🤔 先に考える**: 短縮コードを作るとき、Python の `random` モジュールと `secrets` モジュールのどちらを使うべきだと思いますか？ **A. random** / **B. secrets**。理由も一言どうぞ。

<details><summary>答え</summary>

**B. secrets** です。`random` は、シミュレーションやゲームのための「それっぽく散らばった数」を作る道具で、作られた値をたくさん見ると、次の値を**予測できてしまう**ことがあります。短縮コードが予測できると、他人が作った短縮 URL を順番に当てて、中身（元の URL）を盗み見られるおそれがあります。`secrets` は、パスワードや合言葉のような「**当てられては困る値**」を作るための道具です。要件にも「推測できる作り方はしない」と書いてあります。

</details>

**🎯 書くもの**: `make_code` 関数の中に、「62種類の文字（`CODE_CHARS`）から1文字をランダムに選ぶことを6回くり返し、それをつなげた文字列を返す」1行を書きます。`# ✍️ 第1回 穴③` の行と、その下の `raise …` の行の代わりに書いてください。

**🔬 1行ずつ分解**（打つ前に読む）

```python
    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `secrets.choice(CODE_CHARS)` | シークレッツ ドット チョイス（`secrets.choice`） | 62文字の中から、予測されにくい方法で1文字を選ぶ | `random.choice` でも動くが、予測されるおそれがある |
| `CODE_CHARS` | 定数 | `string.ascii_letters + string.digits`（A-Z・a-z・0-9 の62文字）。ファイルの上の方で定義済み | 記号を足すと、URL の中で特別な意味を持つ文字（`/` や `?`）が混ざるおそれがある |
| `for _ in range(6)` | ジェネレーター式（generator expression） | 「6回くり返す」。`_` は「何回目かは使わない」という印 | `6` を変えると、コードの長さが変わる（要件は6文字ちょうど） |
| `( … for … )` 全体 | ジェネレーター式 | 1文字ずつ、6回ぶんの文字を順に作り出す | ― |
| `"".join(…)` | ジョイン（`str.join`） | 作り出された6つの文字を、間に何も挟まず（`""`）1つの文字列につなげる | `"-".join` にすると `a-B-3-…` のように `-` が挟まる |
| `return` | リターン | できた6文字を、呼んだ側（`shorten`）に返す | ― |

> 🐍 **Python 注**: `"".join(…)` は「`""`（空の文字列）を接着剤にしてつなぐ」と読みます。つなぐ道具（`join`）が、つながれる側ではなく**接着剤の側**に付いているのが、JavaScript の `array.join("")` と逆なので注意してください。

> 📇 **secrets モジュール** — 正式名称: **`secrets`**（Python 標準ライブラリ。Python 3.6 から）
> かみくだくと: パスワード、合言葉、トークンのように「他人に当てられては困る値」を作るための乱数の道具です。
> 似た言葉との違い: `random` = 速くて再現もできるが、予測されることがある（ゲームやシミュレーション向け）。`secrets` = OS が用意する、予測されにくい乱数を使う（安全が大事な値向け）。
> この教材では: `make_code` の中の `secrets.choice`。根拠: https://docs.python.org/ja/3/library/secrets.html

**✍️ 自分で書く**: 上の1行を、分解表を見ながら手で打ってください。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 def make_code() -> str:
     """62種類の文字から、ランダムに6文字を選んでつなげる。"""
-    # ✍️ 第1回 穴③: ここを書く（1行）。下の raise の行は、書き終えたら消す
-    raise NotImplementedError("✍️ 第1回 穴③ がまだ空です")
+    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))
```

</details>

**▶️ 確かめる**: 画面を使う前に、`make_code` だけを2回呼んでみます。

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell -c "from shortener.api import make_code; print(make_code(), make_code())"
```

→ `reWBnW b0uFMk` のように、**英数字6文字のコードが2つ、違う値で**出れば OK です。

**🔎 答えの見つけ方**: 関数1つの動きは、画面を通さずに `manage.py shell -c "…"` で直接呼ぶと、すぐ確かめられます。

**📖 しくみ**

- **何をしているか**: 62種類の文字から1文字を選ぶことを6回くり返し、つなげて6文字のコードにしています。
- **なぜ必要か**: 短縮コードは、元の URL を探すための「鍵」です。連番（`000001`、`000002`…）のように規則があると、他人が鍵を順番に試して、他人の URL を盗み見られます。ランダムで、しかも予測されにくい作り方にすることで、それを防ぎます。
- **どういう原理で動くか**: `shorten` が `make_code()` を呼ぶと、まず `"".join` が、カッコの中のジェネレーター式に「次の文字をちょうだい」と6回頼みます。ジェネレーター式は頼まれるたびに `secrets.choice` を1回呼び、`secrets` は OS（macOS）が用意する予測されにくい乱数を使って、62文字から1文字を選びます。6文字そろうと `join` がつなげて返します。62種類 × 6文字なので、作れるコードは 62⁶ = 約568億通りです。

---

### 🧪 壊してみる（チャンク①の画面で）

`frontend/src/App.tsx` の穴①で書いた `body: JSON.stringify({ url })` を、`body: JSON.stringify({ link: url })` に変えて保存し、「短くする」を押してみます。

**予想**: Network タブの `POST` の Status は何番になると思いますか？（`?:` で番号の意味を聞いてもかまいません）

<details><summary>結果</summary>

Status は **422**（Unprocessable Entity: 書き方がちがう）になり、Response はこうなります。

```json
{"detail": [{"type": "missing", "loc": ["body", "payload", "url"], "msg": "Field required"}]}
```

最後から読むと、`"msg": "Field required"`（必要な項目がありません）、場所は `"loc": ["body", "payload", "url"]`（本文 → `payload` → `url`）です。Django Ninja が、届いた本文を `ShortenIn`（`url: str`）の形と見比べて、「`url` という項目が無い」と弾きました。チャンク①の分解表の `body` の行（「`url` が無いと 422」）と同じことが起きています。`shorten` 関数は一度も呼ばれていません。

</details>

確かめたら、`{ url }` に**戻して保存**してください。

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、② で見本を触ったときと同じことを、自分で書いたコードで確かめます。

1. 画面で「短くする」を押す → **6文字の短縮コード** が出る
2. Network タブに `OPTIONS`（200）と `POST`（201）の **2行** が出る（③ で見たのと同じ）
3. テストを動かす → **2 passed** と出る

```sh
# projects/url-shortening-service/ で
uv run pytest
```

4. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
git diff l01-sample -- projects/url-shortening-service/shortener/api.py projects/url-shortening-service/frontend/src/App.tsx
```

---

## ✏️ 自分で地図を描く

今日の一往復を、穴うめの図で描き直してください。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
ブラウザ ──(1) ＿＿＿ /shorten（送ってもいい？）──▶ Django
ブラウザ ◀─ 200 + ＿＿＿（この画面ならいいよ）── Django
ブラウザ ──(2) POST /shorten {"url": …}（穴①）──▶ Django
                         Django の shorten（穴②）が ＿＿＿ を呼ぶ（穴③）→ ランダムな6文字
                         Django ──＿＿＿──▶ MySQL（1行保存）
ブラウザ ◀─ ＿＿＿ {"shortCode": …}（新しく作りました）── Django
```

<details><summary>答え合わせ</summary>

1. `OPTIONS`（プリフライト）
2. `access-control-allow-origin`（CORS の許可）
3. `make_code`
4. `INSERT`（`ShortURL.objects.create`）
5. `201`（`Status(201, …)`）

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: ボタンを1回押したら通信も1回だと思っていたけど、実は確認（OPTIONS）と本番（POST）の2回だった。

## ✅ できるようになったこと

- [ ] 「短くする」を押したときの通信が2回あることを、Network タブで見つけて説明できる
- [ ] 画面 → API → データベース → 画面 の一往復のうち、どのファイルのどの行が、どの段階を担当しているかを言える
- [ ] 短縮コードに `random` ではなく `secrets` を使う理由を説明できる

## ⏭️ 次の問い（第2回）

② で、**同じ URL を2回送ったら、違うコードが2つできました**。要件（`docs/requirements.md`）では、同じ URL がもう一度送られてきたら「新しく作らずに、前と同じコードを 200 で返す」ことになっています。

→ **すでに登録済みの URL かどうかを、どこで、どうやって確かめればいいでしょう？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | ターミナル2（runserver）とターミナル3（`npm run dev`）が止まっていないか。`docker compose ps` で `db` が `running` か |
| **Q2. 何て言ってる？** | ターミナル2の**最後の1行**。Chrome の DevTools の **Console** タブの赤い行 |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`405` 送り方がちがう / `422` 書き方がちがう / `500` Django の中でこわれた → Q2 へ） |
