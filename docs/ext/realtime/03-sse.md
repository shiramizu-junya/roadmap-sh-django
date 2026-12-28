# realtime 第3回（応用）: Django から、時刻が1秒ごとに流れてくる（Server Sent Events）

**重要度**: 🔴 よく使う。AI のチャットで、答えの文字が少しずつ出てくるのを見たことがありますか？ Claude の API は、あの文字を **SSE** で送っています（[公式ドキュメント](https://platform.claude.com/docs/en/build-with-claude/streaming)）。このあとの「AI の組み込み」の単元でも、そのまま使います。
**前提**:
- 第1回: HTTP は「1回聞いたら1回答えて、おしまい」
- 第2回: Polling は、遅れと空振りの綱引きになる。`useEffect` で始めたものは、後片付けで止める

**この回で新しく学ぶこと**: **SSE**（Server Sent Events）。答えを返し終えずに、サーバーから少しずつ送り続ける
**自分で書く量**: ④ 3行ほど、⑤ 2行、🛠️ は自分で決める（`lab/` に置く）
**かかる時間**: 2日に分けるのがおすすめです。1日目は ①〜④（60分ほど）、2日目は ⑤ と 🛠️（60分ほど）。

進め方は今までと同じです（① 予想する → ② 調べる → ③ 説明する → ④ 自分で書く → ⑤ 壊れたものを直す）。そのあとに、**🛠️ 自分で作る** を足しました。書き方も答えも載せていません。
分からない言葉は `?: <言葉>` と送ってください。

> 注文履歴は、まだ Polling のままです。この回は「時計」という一番小さな題材で、**道をつないだまま送る**仕組みだけに集中します。注文履歴につなぐのは第4回です。

---

## 🔁 前回の思い出し

Polling の間かくを5秒から1秒に縮めると、良くなることと、悪くなることは何でしたか？

<details><summary>答え</summary>

変化に早く気づけます（最大の遅れが5秒 → 1秒）。そのかわり、リクエストが5倍になり、ほとんどが空振りです。

この綱引きは、**ブラウザが聞く**やり方だから起きます。今回は、変わったときに**サーバーから送る**やり方へ進みます。

</details>

---

## 🔤 この回の言葉（3分）

| 言葉 | かみくだくと |
| --- | --- |
| **SSE**（Server Sent Events） | 1回の質問に、答えを少しずつ、ずっと送り続けるやり方。中身はふつうの HTTP |
| **`EventSource`** | SSE を受け取る、ブラウザの道具。`fetch` の「つなぎっぱなし」版 |
| **ストリーミング**（streaming） | 答えを全部そろえずに、できた分から送ること |
| **`yield`** | Python の「1つ渡して、続きはあとで」。`return` と違って、関数は終わらない |
| **ASGI**（エーエスジーアイ） | Django を動かす入れ物の、新しい決まり。長く続く答えを扱える。今までの `runserver` は **WSGI**（ウィズギー）という古い決まりで動いていた |
| **daphne**（ダフネ） | ASGI で Django を動かすサーバー。入れると `runserver` が ASGI 版に替わる |

全部覚えなくて大丈夫です。分からなくなったら、ここに戻ってください。

---

## 🧰 準備（5分）

`daphne` を入れて、設定を済ませてあります。`runserver` を入れ直して、確かめましょう。

```sh
# ターミナル1: 動いていれば Ctrl+C で止めてから、リポジトリ直下で
uv sync
uv run python manage.py runserver
```

起動の表示が、次のように変わっていれば準備完了です。

```
Starting ASGI/Daphne version 4.2.3 development server at http://127.0.0.1:8000/
```

```sh
# ターミナル2: frontend/ で（動いていれば、そのままでよい）
npm run dev
# ターミナル3: リポジトリ直下で。見本を一時的に入れる（中身はまだ見ない）
git restore --source=realtime-03-sample -- config/clock.py
```

図のページは、あとで開きます。ボタンは ⑦・⑧・⑨ が今回の分です。

---

## ① 予想する（5分）

見本は「`/clock` を開くと、Django が1秒ごとに今の時刻を送る」ようにしてあります。

**問い1**: `/clock` を開いて **10秒**見ます。Network タブの `stream` の行は、何本出るでしょう？（数字で）

**問い2**: 10秒たったとき、その行はどうなっているでしょう？

- **A.** 200 で終わっている（かかった時間が出ている）
- **B.** まだ終わっていない

**問い3**: 開いたまま `runserver` を止めて、もう一度動かしたら、画面の時計は？

- **A.** 止まったまま。再読み込みが要る
- **B.** 何もしなくても、また動き出す

答えを書いてから、② に進んでください。

---

## ② 調べる（15分）

### 手順

1. 上のメニューの「**時計**」（<http://localhost:5173/clock>）を開き、開発者ツールの **Network** で、絞り込みに `stream` と入れる。種類は **All** にする（**Fetch/XHR** では出ないことがあります）
2. 再読み込みして、10秒見る
3. `stream` の行をクリックし、**Headers** と **EventStream** の2つを見る
4. ターミナル1で `Ctrl+C` を押して `runserver` を止める。画面の右上の札を見る
5. もう一度 `runserver` を動かし、**5秒**待つ。画面と、`stream` の行の数を見る
6. ターミナル3で、ブラウザを通さずに、流れてくる文字そのものを見る（`Ctrl+C` で止める）

```sh
curl -N -i http://127.0.0.1:8000/api/clock/stream
```

`-N` は「ためずに、届いたらすぐ出す」、`-i` は「見出しも出す」です。

### 見る場所

| 何を確かめる | どこを見る |
| --- | --- |
| 行の数と、終わったかどうか | `stream` の行と、その **Time** の列 |
| 答えの種類 | **Headers** の `Content-Type` |
| 1秒ごとに届くもの | **EventStream** の行が増える様子 |
| 文字の形 | `curl` の出力。1通と1通の間に、何があるか |

### 📝 見えたもの

1. 10秒で何本出たか。その行は終わっていたか
2. `Content-Type` は何だったか（`/api/orders` は `application/json` でした）
3. `runserver` を止めたとき・動かしたとき、画面と行の数はどうなったか
4. `curl` で、1通と1通の間には何があったか

<details><summary>答え（書いてから開く）</summary>

1. **1本**で、**まだ終わっていません**。問い1は1本、問い2は **B** です。10秒で時刻は10回ほど変わったのに、聞いたのは1回だけです
2. `text/event-stream`。「これから出来事を流します」という印です
3. 止めると札が「切れている」に変わります。動かすと、**3秒ほどで勝手に戻り**、`stream` の行が増えます。問い3の答えは **B** です
4. **空の行**です

```
HTTP/1.1 200 OK
Content-Type: text/event-stream
（途中の見出しは省略）
Transfer-Encoding: chunked

data: 23:02:35

data: 23:02:36

data: 23:02:37

```

StrictMode なのに2本出ないのは、`Clock.tsx` に後片付け（`source.close()`）があり、1本目は送る前に閉じられるからです。

</details>

---

## 📖 しくみ: SSE（5分）

**何をしているか**: ブラウザが1回だけ聞き、Django は答えを**返し終えずに**、続きを少しずつ送ります。

**なぜこうするか**: 第1回で、Django が話しかけられなかったのは「答えを返す相手が、もういない」からでした。それなら、**答えを終わらせなければ、相手はずっといます**。HTTP の決まりは破っていません。1回の質問に、とても長く答えているだけです。

**どういう原理で動くか**:

1. `Clock.tsx` の `new EventSource(...)` が、ふつうの GET を1回送る
2. Django は `text/event-stream` という見出しだけ先に返す。本文は終わらせない
3. `ticks()` が `yield` するたびに、その文字が**すぐ**届く
4. ブラウザは、**空の行**が来たら「1通そろった」と判断し、`onmessage` を呼ぶ → 画面が変わる
5. 道が切れたら、`EventSource` が自分でつなぎ直す

1通の形は、これだけです。

```
data: 送りたい文字   ← 「data: 」で始める
                     ← 空の行 = ここで1通おわり
```

Python の文字列では、改行を `\n` と書きます。行の終わりと空の行で、**`\n` が2つ**要ります。

### 図で確かめる

図のページの **⑦ SSE** を開き、最後まで進めてください。青い矢印（聞く）と、緑の矢印（届く）の数を比べます。

```sh
cmux browser open "file://$PWD/docs/ext/realtime/flow.html"
```

### 画面の側のコードを読む

`frontend/src/pages/Clock.tsx` の `useEffect` です。**ここは読むだけ**です。第4回で、同じ形を注文履歴に自分で書きます。

```tsx
const source = new EventSource(`${API_URL}/clock/stream`); // 道を開く
source.onopen = () => setConnected(true); // つながったとき
source.onmessage = (event) => setNow(event.data); // 1通届くたび
source.onerror = () => setConnected(false); // 切れたとき（ブラウザが自分でつなぎ直す）
return () => source.close(); // 画面が消えるときに、道を閉じる
```

第2回の `setInterval` と `clearInterval` が、`new EventSource` と `close` に替わっただけです。

---

## 🔬 小さな実験: 今までの runserver だったら？（5分）

`daphne` を入れた理由を、目で見ます。`--noasgi` を付けると、**今までの `runserver`**（WSGI）で動きます。

**予想**: 同じ `ticks()` を、今までの `runserver` で動かしたら、`curl` には何が出るでしょう？

```sh
# ターミナル3: 今までの runserver を、8001 番で動かす
uv run python manage.py runserver --noasgi 8001
# もう1つターミナルを開いて（10秒待っても変わらなければ Ctrl+C）
curl -N http://127.0.0.1:8001/api/clock/stream
```

<details><summary>答え（試してから開く）</summary>

**1通も届きません。** ターミナル3には、この警告が出ます。

```
Warning: StreamingHttpResponse must consume asynchronous iterators in order to serve them synchronously. Use a synchronous iterator instead.
```

「少しずつ出す `async` の関数を、全部読み切ってから送るしかない」という意味です。`ticks()` は終わらないので、送る番が来ません。

図のページの **⑧ WSGI と ASGI** を、最後まで進めてください。確かめたら、ターミナル3を `Ctrl+C` で止めます。

</details>

<details><summary>📖 もう少し: 変えた設定は3か所だけ</summary>

- `pyproject.toml`: `daphne` を足した
- `INSTALLED_APPS` の先頭に `"daphne"`: `runserver` コマンドを、daphne のものに替える。`django.contrib.staticfiles` も自分の `runserver` を持っているので、それより**前**に置く
- `ASGI_APPLICATION = "config.asgi.application"`: ASGI の入口の場所。`config/asgi.py` は、`startproject` のときからあった

くわしくは Django 公式「[How to use Django with Daphne](https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/daphne/)」。

WSGI でも、`async` でない関数を使えば少しずつ送れます。ただし、つながっている間ずっと、1人につき係を1つ占領します。Django の公式も「WSGI は短いリクエスト向け」と書いています（[StreamingHttpResponse](https://docs.djangoproject.com/en/5.2/ref/request-response/#streaminghttpresponse-objects)）。

</details>

---

## ③ 説明する（10分）

次の3つに、**自分の言葉で**答えて、チャットに送ってください。

1. 第1回では「Django からは話しかけられない」でした。今回、Django から時刻が届いたのは、なぜ？
2. Polling（5秒ごと）と SSE では、10秒の間の「聞く回数」がどう違う？
3. SSE にも、Polling には無い困りごとがありそうです。1万人が開いたら、Django は何を1万人分持つことになる？（第1回の5つの問いで、あなたが書いた答えがヒント）

---

## ④ 自分で書く: 1秒ごとに時刻を送る（15分）

見本を元に戻します。

```sh
git restore config/clock.py
```

`/clock` を見てください。時計は `--:--:--` のままで、Network タブの `stream` の行が**3秒ほどごとに増えます**。

**なぜ増える？** 今の `ticks()` は、1回送ったら終わります。答えが終わると、ブラウザは「切れた」と思って、つなぎ直すからです。

### 🎯 書くもの

`config/clock.py` の `ticks()`（`✍️ realtime 第3回 ④` の印があるところ）です。印の下の `yield` の1行を消して、次の動きにします。

- **ずっとくり返す**（終わらない）
- くり返しの中で、今の時刻を **SSE の1通の形**で `yield` する。時刻の文字は `now_text()` で作れる
- 1通送ったら、**1秒待つ**。待つには `asyncio` の `sleep` を使い、前に `await` を付ける。ファイルの先頭に `import asyncio` も要る

<details><summary>答え（書いてから開く）</summary>

ファイルの先頭に足す。

```python
import asyncio
```

`ticks()` を書きかえる。

```python
async def ticks() -> AsyncIterator[str]:
    while True:
        yield f"data: {now_text()}\n\n"  # 1通ぶん。空の行が「ここで1通おわり」の印
        await asyncio.sleep(1)  # 1秒待つ。待つ間、Django はほかの仕事をしてよい
```

- `\n` は**2つ**。1つだと、つながっているのに画面が変わらない
- `await` を忘れると、1秒待たない

</details>

### 🔎 どこを見れば分かるか

| 分からないこと | 見る場所 |
| --- | --- |
| 終わらないくり返し | Python 公式「[while 文](https://docs.python.org/ja/3/tutorial/introduction.html#first-steps-towards-programming)」。条件に、いつも正しい値を書く |
| 1通の形 | 上の 📖 しくみ の枠の中。② の `curl` の出力 |
| 1秒待つ | Python 公式「[asyncio のコルーチンと Task](https://docs.python.org/ja/3/library/asyncio-task.html)」の最初の例 |

### ▶️ 確かめる

1. `/clock` の時刻が1秒ごとに変わり、札が「つながっている」になる
2. Network タブの `stream` の行が、増えなくなる
3. テストが通る（書く前は `1 failed, 3 passed`）

```sh
uv run pytest tests/test_realtime.py -q
```

→ `4 passed`

> 書いている途中で保存すると、`runserver` が止まったり、返事をしなくなったりすることがあります。書き終えて保存し直せば戻ります。戻らなければ `Ctrl+C` で止めて、動かし直してください。

答え合わせは `git diff realtime-03-sample -- config/clock.py` です。

---

## ⑤ 壊れたものを直す: 時計を足したら、商品一覧が開かなくなった（20分）

チームの人が、時計のコードに手を入れました。**テストは通っています**。ところが、こんな連絡が来ました。

> 「商品一覧が、ときどき開きません。だれかが時計を見ているときに多い気がします」

まず ④ で書いたものをコミットしてから、チームの人のコードに入れ替えてください。**何を変えたかは、まだ見ません**（`git diff` もまだ）。

```sh
git commit -m "学習: realtime 第3回 ④" -- config/clock.py
git restore --source=realtime-03-broken -- config/clock.py
```

### 🎯 やること

1. **再現する**: どうすると商品一覧が開かなくなるか、手順を見つける
2. **原因を探す**: どこで止まっているのかを、画面・Network タブ・ターミナル1で絞る
3. **直す**: 時計が動いたまま、`/products` もすぐ開けるようにする

📝 コードを直す前に、「原因はたぶん〇〇。理由は△△が見えたから」と1行書いてください。外れていてもかまいません。

10分たっても手がかりが無ければ、ヒントを1つずつ開くか、**「こうなるはずが、こうなった」と試したこと**をチャットに送ってください。

<details><summary>ヒント1: どこを見るか</summary>

`/clock` を開いたまま、新しいタブで <http://localhost:5173/products> を開きます。Network タブの `products` の行の Status と、ターミナル1に `GET /api/products` の行が出るかを見ます。

</details>

<details><summary>ヒント2: どう絞るか</summary>

ターミナル1に行が出ないなら、Django は商品一覧の仕事に取りかかれていません。では、Django は今、何をしているのでしょう？ 時計のコードで、**待っている**行を探してください。

</details>

<details><summary>答え（直してから開く）</summary>

原因は `time.sleep(1)` です。時計を1人が開いただけで、Django 全体が止まります。

- `/clock` には、時刻が1通も届かない
- `/products` は「読み込み中」のまま。`products` の行は **(pending)**
- ターミナル1には、`GET /api/products` の行もエラーも出ない
- 時計のタブを閉じても直らない。Django は「閉じられた」ことにも気づけない

`time.sleep(1)` を `await asyncio.sleep(1)` に、`import time` を `import asyncio` に替えます。保存すると `runserver` が動き直します。`/products` は再読み込みしてください。

</details>

直したら、図のページの **⑨ 待ち方で、店が止まる** を最後まで進めて、自分の考えと比べてください。Python 公式「[asyncio での開発](https://docs.python.org/ja/3/library/asyncio-dev.html)」の「ブロッキングコードの実行」にも、同じ話が書かれています。

<details><summary>📖 しくみ: なぜ1人の時計で、全員が止まるのか（直したあとに開く）</summary>

**何をしているか**: `await` は「ここで待つので、その間ほかの仕事をしてください」という印です。

**なぜ必要か**: `async` の仕事は、**1人の店員**が全部を順番に回しています。この店員を **イベントループ**（event loop）と呼びます。店員が手を空けないと、ほかのお客さんを受け付けることも、送ることも、閉じたと気づくこともできません。

**どういう原理で動くか**:

1. 店員が `ticks()` を進め、`yield` で1通を受け取る
2. `await asyncio.sleep(1)`: 「1秒たったら呼んで」と頼んで、店員は**別の仕事へ行く**
3. 1秒後、店員が戻ってきて続きをする
4. `time.sleep(1)` は、店員が**その場で寝る**。起きてもすぐ次の `sleep` なので、手が空かない

だから、つながっている人が多くても、待っている間は店員の手がかかりません。SSE で多くの人とつなげるのは、このおかげです。

気をつけるのは、`async def` の中で時間のかかるふつうの仕事をするときです。第4回では、台帳（MySQL）を読む仕事で同じことを考えます。

今までの API（`def` で書いたもの）は、Django が別の係（スレッド）に回すので、この心配は要りませんでした。

</details>

---

## 🛠️ 自分で作る: カウントダウン（30〜40分）

ここからは、**どう作るかを自分で決めます**。書く場所も答えも載せていません。

### 完成の条件

- <http://localhost:5173/lab/countdown> を開くと、「10」「9」「8」… と1秒ごとに減る
- 数字を送るのは **Django**。ブラウザの中で数えるのはなし
- 0 になったら「おしまい」と出る
- 「おしまい」が出てから**15秒待っても、そのまま**変わらない
- 再読み込みすると、10 からやり直す
- `npm run build` が通る

### 置き場所

| 書くもの | 場所 |
| --- | --- |
| Django 側 | `lab/api.py`。`router` は `/api/lab` につないである |
| 画面側 | `frontend/src/pages/lab/` に、新しいファイルを作る |

### 進め方

書く前に、次の3つを日本語で1行ずつ書いてください。コードはそのあとです。

1. Django は、何を・いつ・何回送る？
2. 画面は、届いたものをどうする？
3. 最初に動かして確かめるのは、どこまで？（全部を一度に書かない）

- **見てよいもの**: 時計のコード・前の回のコード・公式ドキュメント・検索。写すのではなく、「どこを変えればよいか」を考えながら見る
- **思ったとおりに動かないとき**: 起きたこと → たぶん原因はここ → 確かめる、の順に1つずつ。Django 側だけなら `curl -N` で確かめられます
- **10分止まったら**: 「こうなるはずが、こうなった」と試したことを、チャットに送ってください。答えではなく、問いを1つ返します

できたら `lab/README.md` の「作ったもの」に1行足して、コミットします。詰まった所と直し方も書いておくと、あとで効きます。途中まででも、コミットしてかまいません。

### もっとやりたいとき

どちらも、条件だけです。

- **見張りランプ**: Django が動いていれば🟢、止まっていれば🔴。再読み込みしなくても、数秒で切り替わる（第2回の Polling を使う）
- **何通目？**: 時計の下に、受け取った数を出す。1秒ごとに1ずつ増える

---

<details><summary>🏢 実務メモ: SSE を本番で使うとき</summary>

- **1つのブラウザで6本まで**: HTTP/2 でないときは、同じサーバーへの道が6本までに限られます。時計のタブを7つ開くと、7つめはつながりません（[MDN EventSource](https://developer.mozilla.org/ja/docs/Web/API/EventSource) の警告）。本番では HTTP/2 を使って避けます
- **途中のサーバーがためてしまう**: nginx などが前にいると、答えをためてから送ることがあります。答えに `X-Accel-Buffering: no` という見出しを付けると、ためなくなります（[nginx 公式](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering)）
- **Django Ninja の道具**: Ninja にも SSE の機能があります（[Streaming](https://django-ninja.dev/guide/streaming/)）。`data: …\n\n` の形と、上の見出しを付けてくれます。中でやっていることは、今回書いたものと同じです
- **🔓 教材用の簡略化**: この時計は、だれでも見られます。`EventSource` では、身分証（`Authorization` の見出し）を付けられません。どうするかは第4回で扱います

</details>

## 📝 ひとこと

`docs/notes.md` の表に `realtime-3` の行を足して、「〜だと思っていたけど、実は〜」を1行書いてください。⑤ で見えたことが、おすすめです。

**ここまででも、今日のコミットに十分です。** ④ まで進めなかった日も、② と ③ で書いたことを残せば、それをコミットしてよいです。

---

## ✅ できるようになったこと

- SSE は「1回の質問に、終わらない答えを返す」ことで、サーバーから送れると説明できる
- SSE の1通の形（`data: ` と空の行）を、自分で組み立てられる
- `async` の中で `time.sleep` を使うと、なぜ全員が止まるのかを説明できる
- 「開かない」という連絡から、再現して、原因を絞って直せる
- 完成の条件だけを見て、送る側と受け取る側を自分で組み立てられる
- Network タブで、終わらない行と、流れてくる1通ずつを見分けられる

## ⏭️ 次の問い（第4回: 状態が変わった瞬間に届ける）

時計は、1秒ごとに送ればよいだけでした。注文の状態は、**いつ変わるか分かりません**。

- お店の人は、別のターミナルで `advance_order` を打ちます。お客さんの道を持っているのは `runserver` です。**別のプログラム**で起きた変化を、`ticks()` のような関数は、どうやって知ればよいでしょう？
- 時計はだれでも見られました。注文履歴を SSE で送るとき、`EventSource` は身分証を付けられません。どうすれば「だれの道か」が分かるでしょう？

## 🩺 詰まったら

| 症状 | まず見る所 |
| --- | --- |
| 起動の表示に `ASGI/Daphne` と出ない | `runserver` を止めて動かし直したか。`--noasgi` が付いていないか |
| `NameError: name 'asyncio' is not defined. Did you forget to import 'asyncio'?` | ファイルの先頭に `import asyncio` が無い。最初の1通だけ届いて、止まる |
| 札は「つながっている」なのに、時刻が `--:--:--` のまま | `\n` が1つしか無い。`curl -N` で見て、空の行があるか確かめる |
| ④ で、何も届かず、ほかのページも開かない | `asyncio.sleep` の前の `await` を忘れていないか。直して保存する |
| 直して保存しても、返事が無い | ターミナル1で `Ctrl+C` → `runserver` を動かし直す |
| `StopAsyncIteration` でテストが落ちる | `ticks()` が1通で終わっている。くり返しの中に `yield` があるか |
| `stream` の行が3秒ごとに増え続ける | `ticks()` が終わっている（④ を書く前の状態）。または途中でエラーが出ている。ターミナル1の一番下の1行を見る |
| `Listen failure: Couldn't listen on 127.0.0.1:8000: [Errno 48] Address already in use.` | 前の `runserver` がまだ動いている。そのターミナルで `Ctrl+C` |
