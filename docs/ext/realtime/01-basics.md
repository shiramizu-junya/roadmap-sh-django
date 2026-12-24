# realtime 第1回（基礎）: お店が状態を変えても、お客さんの画面は変わらない

**重要度**: 🔴 毎日使う。「画面が古いまま」の問い合わせは、実務でとても多い不具合です。原因が「HTTP は聞かれたときにしか答えない」ことだと分かれば、Polling・SSE・WebSockets のどれで直すかを選べるようになります。
**前提**:
- 第3部（shop）: 注文には状態（確定 → 発送済み → 完了）があり、お店の人が `PATCH /api/orders/{id}/status` で1段ずつ進める
- 第4部（React）: 注文履歴の画面 `/orders`（`OrderList.tsx`）
**この回で新しく学ぶこと**:
- **HTTP のリクエスト・レスポンス**: 1回聞いたら1回答えて、おしまい。サーバーのほうからは話しかけられない
**自分で書く量**: 2か所（④ 6行ほど、⑤ 4行ほど）。`shop/management/commands/advance_order.py`
**かかる時間**: 60〜90分。①〜③ で40分、④・⑤ で30分ほど。途中で区切ってかまいません。

この回は **基礎の回**です（全7回の計画は [README.md](README.md)）。今回から、教材の進め方を変えました。

- 穴埋めはありません。**① 予想する → ② 調べる → ③ 説明する → ④ 自分で書く → ⑤ 壊れたものを直す** の順に進みます
- 読む所は短く区切ってあります。読んだらすぐ、手を動かす段に入ります
- ② の答えは、畳んであります。**自分で見てから**開いてください
- 進んだ量ではなく、調べたことを書いた 📝 も、その日のコミットに数えます

分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第3部で、注文を「発送済み」に進められるのは、だれでしたか？ そして、どこで決めていましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

**お店の人（`is_staff` が True の人）だけ**です。`shop/api.py` の `change_order_status` が、`request.user.is_staff` でなければ 403 を返します。「確定 → 発送済み → 完了」の順だけを許すルールは、モデルの `Order.change_status`（`shop/models.py`）に書きました。

</details>

---

## 🖼️ 図のページを開く

この単元では、1つの図のページを横に開いたまま進めます。回ごとに場面が増えます。

```sh
# リポジトリ直下で（cmux の中なら、横にブラウザの枠が開く）
cmux browser open "file://$PWD/docs/ext/realtime/flow.html"
# cmux の外なら
open docs/ext/realtime/flow.html
```

今回使うのは、上の3つのボタンです。**まだ開くだけ**にして、進めるのは本文で言われてからにしてください。

| ボタン | 使う段 |
| --- | --- |
| ① 今の注文履歴 | ③ の前 |
| ② 3つのやり方：時間の流れ | ③ のあと |
| ③ 完成したときの姿 | ③ のあと（第4回の予告） |

---

## 🧰 準備（5分）

ターミナルを2つ使います。

```sh
# ターミナル1: リポジトリ直下で
uv run python manage.py runserver
# ターミナル2: frontend/ で
npm run dev
```

1. http://localhost:5173/login でログインする（お客さん役。いつものユーザー）
2. http://localhost:5173/orders を開き、**「確定」の注文が1つ以上ある**ことを確かめる
   - 無ければ、`/products` でカートに入れ → `/cart` で注文する
   - 全部「発送済み」「完了」になっていたら、管理画面（http://localhost:8000/admin/shop/order/ 。`createsuperuser` で作った人でログイン）で、どれか1つの「Status」を「確定」に戻して保存する。管理画面は、モデルのルール（`change_status`）を通らずに直接書きかえられます
3. その注文の番号をメモする（以下、**注文 N** と書きます）

---

## ① 予想する（5分）

お客さんが `/orders` を開いたまま、お店の人が、別のタブの管理画面で注文 N を「発送済み」にして保存します。

**問い1**: お客さんの `/orders` の画面は、どうなるでしょう？

- **A.** 保存した瞬間に「発送済み」に変わる
- **B.** 何秒かたってから「発送済み」に変わる
- **C.** 再読み込みするまで「確定」のまま

**問い2**: その間、ブラウザの開発者ツールの Network タブには、`orders` という行が何本出るでしょう？（数字で）

答えを、手元のメモかチャットに書いてから、② に進んでください。当たり外れは気にしなくてよいです。**外れたところが、今日いちばん覚えるところ**です。

---

## ② 調べる（15分）

予想を、自分の目で確かめます。**下の「見る場所」だけ**を頼りに見てください。

### 手順

1. `/orders` のタブで開発者ツールを開く（⌘⌥I）→ **Network** タブ → 上の絞り込みで **Fetch/XHR** を選ぶ → 🚫（Clear）で一覧を空にする
2. `/orders` を再読み込みする
3. **別のタブ**で、管理画面の注文 N を開き、Status を「発送済み」にして **SAVE** を押す
4. `/orders` のタブに戻って、**10秒、何もしないで**見る
5. `/orders` を再読み込みする

### 見る場所

| 何を確かめる | どこを見る |
| --- | --- |
| 画面の注文 N の状態 | 手順 4 のときと、手順 5 のあと |
| Network タブの `orders` の行の数 | 手順 2・4・5 のそれぞれのあと |
| 1本の `orders` の通信が、何ミリ秒で終わっているか | `orders` の行をクリック → **Timing** タブの一番下の数字 |
| Django が何をしたか | ターミナル1（runserver）の、手順 3 のときに増えた行。`UPDATE` で始まる SQL を探す |

### 📝 見えたもの

次の3つを書いてください（チャットに送るか、手元のメモに）。

1. 手順 4 で、画面は変わったか。Network タブの行は増えたか
    2. 増えてない。画面も変わってない。
2. `orders` の通信1本は、何ミリ秒で終わっていたか
    3. 40ms
3. 手順 3 の `UPDATE` の SQL は、だれの操作で出たか（お客さんのブラウザ？ 管理画面？）
    4. 管理画面

<details><summary>答え（書いてから開く）</summary>

1. **画面は「確定」のまま。行も増えない**。問い1の答えは **C** です
2. 環境によりますが、**数十ミリ秒**ほどで終わっています。この時間が過ぎたら、この通信はもう終わっています
3. **管理画面の操作**で出ました。お客さんのブラウザとは別のやり取りです

問い2: 手順 2 で **2本**、手順 4 で **増えない**、手順 5 で **さらに2本**です。1回開くたびに2本なのは、開発中だけ React が `useEffect` を2回動かすからです（`frontend/src/main.tsx` の `StrictMode`。後片付けを忘れていないかを見つけるための仕組みで、本番では1回）。第2回で、この仕組みのおかげで助かる場面が出てきます。

</details>

---

## 📖 しくみ: HTTP のリクエスト・レスポンス（5分）

**何をしているか**: HTTP（HyperText Transfer Protocol — ブラウザとサーバーが話すときの決まり）では、**ブラウザが聞いて（リクエスト）、サーバーが答える（レスポンス）**。これで1回のやり取りがおしまいです。

**なぜこうなっているか**: サーバーは、何万人ものブラウザを相手にします。「答えたら忘れる」ことにしておけば、サーバーは今聞いている人のことだけを考えればよく、相手の数が増えても困りません。Web がここまで広がった理由の1つです。そのかわり、**サーバーのほうから話しかける決まりがありません**。

**どういう原理で動くか**（今日の ② で起きたこと）:

1. お客さんのブラウザが `/orders` を開く → React の `useEffect` が `GET /api/orders` を送る（リクエスト）
2. Django（runserver）が台帳（MySQL）を読み、`[{"id": N, "status": "placed"}]` を返す（レスポンス）。ここで、このやり取りはおしまい。Django は「だれが注文履歴を開いているか」を覚えていない
3. お店の人が管理画面で保存する → Django が台帳を `UPDATE` する。これは別のやり取り
4. Django は、お客さんに「変わったよ」と言いたくても、**答えを返す相手（開いているリクエスト）がない**ので言えない
5. お客さんが再読み込みする → 1 からもう一度。ここで初めて「発送済み」を知る

### 図で確かめる

図のページの **① 今の注文履歴** を開き、「次へ ▶」で最後まで進めてください。

- 4〜5歩目: 答えたら、やり取りがおしまいになるところ
- 7歩目: 下の「お客さんの中身」の箱が**赤く**なる（画面と台帳が食い違う）
- 8歩目: 赤い「お客さんに知らせる道がない」

---

## ③ 説明する（10分）

次の3つに、**自分の言葉で**答えて、チャットに送ってください。短くてかまいません。図の言葉を使っても、使わなくてもよいです。

1. 管理画面で保存したのに、お客さんの画面が変わらなかったのはなぜ？
    2. ブラウザからサーバーへのリクエストが起きていないから
2. Django は、`/orders` を開いているお客さんがいることを知っている？ 知らない？ それはなぜ？
    3. 知らない。サーバーはきたものを捌いて終わりだから
3. 再読み込みしなくても画面が変わるようにするには、ブラウザか Django の、どちらが何をすればよさそう？（当てずっぽうでよい）
    4. ブラウザが定期的にサーバーに問い合わせる　または　サーバーからブラウザに変わったことを通知する

送ってくれたら、足りないところを1つずつ問い返します。答えをまとめて渡すことはしません。

---

## 📖 3つのやり方の地図（5分）

③ の問い3には、大きく分けて2つの考え方があります。

| 考え方 | やり方 | ひとことで |
| --- | --- | --- |
| ブラウザが**何度も聞く** | **Polling**（ポーリング — 定期的に問い合わせる） | 「変わった？」「変わった？」と5秒ごとに聞く。HTTP のまま |
| **道をつないだままにする** | **Server Sent Events**（SSE — サーバーから送られてくる出来事） | ブラウザが「変わったら知らせて」と聞き、Django は答えを**返し終えずに**待つ。変わったら、その道で送る。サーバー → ブラウザの片道 |
| | **WebSockets**（ウェブソケット — 両方向の電話線） | 最初だけ HTTP で「電話線に切りかえよう」と頼み、あとはどちらからでも好きなときに送れる |

### ① 予想 → 図で確かめる

図のページの **② 3つのやり方：時間の流れ** を開いてください。12秒の時点で、お店が注文3を「発送済み」にします。

**「▶ 再生」を押す前に**、それぞれのやり方で、お客さんの画面が「発送済み」になるのは**何秒の時点**か、予想してください（今・Polling・SSE・WebSockets の4つ）。

予想したら、再生します。✔ が画面の変わった時点、青い点が1回の聞く通信、緑の帯がつないだままの道です。下の「くらべる」の表も見てください。

続けて **③ 完成したときの姿** を最後まで進めてください。第4回で作る形です。① との違いは2つだけです。

- (1) で開いた道が、**閉じずに残っている**（緑の帯）
- 最後に、Django から**自分で**送る緑の矢印がある

---

## 🧾 5つの問い（当てずっぽうで、チャットに）

第6回で、同じ問いにもう一度答えます。今の答えと比べるので、**今は外れていてかまいません**。1つ1行でよいです。

1. リアルタイムの通信とは何か
    2. ブラウザからサーバーに一方通行で聞くだけではなく、サーバーからブラウザに変化があれば返したり、双方向で通信を保持しておく
2. なぜ必要か（HTTP の「聞かれたら答える」だけでは何が困るか）
    3. DBが変わってもリアルタイムでブラウザが変化しないから
3. どんな仕組みか（Polling・SSE・WebSockets は、それぞれ何をつないだままにするか）
    4. Polling：ブラウザがサーバーに定期的に問い合わせる
    5. SSE：サーバーがブラウザに変化を通知する
    6. WebSockets：ブラウザとサーバーの通信を保持して、変化をお互いに通知し合う
4. 何が良いか（ふつうの API と比べて）
    5. リアルタイムに最新データを画面に表示できる
5. 何が悪いか（道をつないだままにすると、何が難しくなるか）
    6. 重い？

---

## ④ 自分で書く: ターミナルから状態を進めるコマンド（15分）

### なぜ作るか

この単元では、何十回も「お店が状態を進める → お客さんの画面を見る」をくり返します。毎回、管理画面を開いて選んで保存するのは手間です。それに、管理画面は `change_status` のルールを通りません。

そこで、**お店の人の代わりに、ターミナルから1行で状態を進めるコマンド**を作ります。これが、この単元のずっと使う道具になります。

### 🎯 書くもの

`shop/management/commands/advance_order.py`（外側だけ用意してあります）に、次の動きを書きます。

```sh
uv run python manage.py advance_order 3 shipped
```

```
注文 3: 確定 → 発送済み
```

- 受け取るもの: **どの注文か**（数字）と、**どの状態にするか**（`placed` / `shipped` / `completed` のどれか）→ `add_arguments` に2行
- やること: 注文を探す → 状態を進める（**進んでよいかはモデルに任せる**）→ 「注文 3: 確定 → 発送済み」と出す → `handle` に4行ほど
- 失敗したとき（無い注文・飛ばしすぎ）は、**今は考えなくてよい**です。⑤ でやります

<details><summary>答え（書いてから開く）</summary>

`import` の行は `from shop.models import Order`（`# noqa: F401` を消す）。

```python
    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("order_id", type=int)  # どの注文か（数字）
        parser.add_argument("status", choices=Order.Status.values)  # 3つのどれか

    def handle(self, *args: object, order_id: int, status: str, **options: object) -> None:
        order = Order.objects.get(id=order_id)
        before = order.get_status_display()
        order.change_status(status)  # 進んでよいかは、モデルが決める
        self.stdout.write(f"注文 {order_id}: {before} → {order.get_status_display()}")
```

- `before` は、**進める前に**取っておく。`change_status` のあとでは、もう新しい状態になっている
- `get_status_display()` は、`"placed"` ではなく `「確定」` のような表示名を返す（`choices` を持つ欄に Django が自動で付ける）

</details>

### 🔎 どこを見れば分かるか（答えではなく、見る場所）

| 分からないこと | 見る場所 |
| --- | --- |
| コマンドの形（`add_arguments` と `handle`） | Django 公式「How to create custom django-admin commands」<https://docs.djangoproject.com/en/5.2/howto/custom-management-commands/> の最初の例（`closepoll`）。`add_arguments` で `parser.add_argument(...)`、`handle` で受け取る |
| 「数字だけ」「3つのどれか」の決め方 | Python 公式 argparse の `type=` と `choices=`。`Order.Status.values` で3つの値の一覧が取れる |
| 状態を進めるのに、何を呼ぶか | `shop/api.py` の `change_order_status`。API と同じことをターミナルからやるだけ |
| 「確定」「発送済み」の名前の取り方 | `shop/models.py` の `change_status` の中のエラーメッセージ |
| 画面（ターミナル）への出し方 | 上の公式ページの `self.stdout.write` |

書いたら、ファイル先頭の `# noqa: F401` の印を消してください（`Order` を使うようになったので、もう要りません）。

### ▶️ 確かめる

```sh
# リポジトリ直下で
uv run pytest tests/test_realtime.py -k ships
```

→ `1 passed`。続けて、本物の注文で試します。

1. ブラウザで `/orders` を開いておく
2. 「確定」の注文 N を進める

```sh
uv run python manage.py advance_order N shipped
```

→ ターミナルに「注文 N: 確定 → 発送済み」。runserver ではなくこのターミナルに `UPDATE` の SQL が出ます（コマンドは runserver とは別のプロセスで、自分で台帳に書くからです）。
→ ブラウザの画面は……② と同じく、**変わりません**。再読み込みで「発送済み」になります。

### 答え合わせ

```sh
git diff realtime-01-sample -- shop/management/
```

見本との違いが出ます。⑤ で書く `try` / `except` の部分以外が同じ動きなら、できています（変数名や書く順番は違ってかまいません）。

<details><summary>📖 しくみ: 管理コマンド（書いたあとに開く）</summary>

**何をしているか**: `manage.py` に、自分のアプリ用の命令（`runserver` や `migrate` の仲間）を足しています。**管理コマンド**（management command — Django の中で動く、ターミナル用の命令）と呼びます。

**なぜ必要か**: Django のモデルとルール（`change_status`）を、画面や API を通さずにそのまま使えるからです。実務では、データの直し・夜中の一括処理・動作確認の道具として、よく作ります。

**どういう原理で動くか**:

1. `uv run python manage.py advance_order 3 shipped` を打つと、Django が `INSTALLED_APPS` の各アプリの `management/commands/` の中を探す
2. ファイル名 `advance_order.py` がコマンド名になる。中の `Command` クラスを作る
3. `add_arguments` に書いた決まりで、`3` と `shipped` を読む。`type=int` なので `3` は数字になる。`choices` に無い値なら、ここで止まって使い方を出す
4. 読んだ値が、名前つき（`order_id=3, status="shipped"`）で `handle` に渡される
5. `handle` の中は、ふつうの Django のコードと同じ。設定（`settings.py`）も台帳の接続もそのまま使える

</details>

---

## ⑤ 壊れたものを直す: 失敗したときに、何が起きたか分かるようにする（15分）

④ のコマンドに、**ありえない注文**と**飛ばしすぎ**を渡してみます。どちらも、台帳は変わりません（安心して試してください）。

```sh
uv run python manage.py advance_order 999999 shipped
uv run python manage.py advance_order N completed   # N は「確定」の注文
```

長い赤い文字（トレースバック — エラーがどこを通って起きたかの記録）が出ます。

### 見る順番

1. **一番下の1行**を見る: 何というエラーで、何と言っているか
    2. shop.models.Order.DoesNotExist: Order matching query does not exist.
    3. ValueError: 「完了」から「完了」には進めません
2. 下から上へ、**自分のファイル**（`advance_order.py`）の行を探す: 何行目で起きたか
    3. File "/Users/shiramizujunya/workspace/github.com/shiramizu-junya/roadmap-sh-django/shop/management/commands/advance_order.py", line 18, in handle
        order.change_status(status)  # 進んでよいかは、モデルが決める
        ~~~~~~~~~~~~~~~~~~~^^^^^^^^
    File "/Users/shiramizujunya/workspace/github.com/shiramizu-junya/roadmap-sh-django/shop/management/commands/advance_order.py", line 16, in handle
      order = Order.objects.get(id=order_id)
3. その行で呼んでいるもの（Django の中か、`shop/models.py` か）
    4. はい

📝 2つのエラーそれぞれについて、「エラーの名前・言っていること・自分のファイルの何行目か」を書いてください。

<details><summary>答え（書いてから開く）</summary>

- 999999: `shop.models.Order.DoesNotExist: Order matching query does not exist.` 自分のファイルの `Order.objects.get(...)` の行
- 飛ばしすぎ: `ValueError: 「確定」から「完了」には進めません` 自分のファイルの `change_status(...)` の行。メッセージは、`shop/models.py` の `change_status` が作ったもの

</details>

### 🎯 直すもの

お店の人が困らないように、トレースバックではなく、**1行の分かりやすい失敗**にします。

```
CommandError: 注文 999999 はありません
CommandError: 「確定」から「完了」には進めません
```

<details><summary>答え（直してから開く）</summary>

`import` の行に `CommandError` を足す。

```python
from django.core.management.base import BaseCommand, CommandError, CommandParser
```

`handle` を、失敗しそうな3行だけ `try` で包む。

```python
    def handle(self, *args: object, order_id: int, status: str, **options: object) -> None:
        try:
            order = Order.objects.get(id=order_id)
            before = order.get_status_display()
            order.change_status(status)  # 進んでよいかは、モデルが決める
        except Order.DoesNotExist as e:
            raise CommandError(f"注文 {order_id} はありません") from e
        except ValueError as e:
            raise CommandError(str(e)) from e
        self.stdout.write(f"注文 {order_id}: {before} → {order.get_status_display()}")
```

- `ValueError` のメッセージは `change_status` がもう作ってくれているので、`str(e)` でそのまま使う
- `from e` は「この失敗が元で起きた」という印。`--traceback` を付けたとき、元のエラーまでたどれる

全体は `git diff realtime-01-sample -- shop/management/` で、差が出なければ見本と同じです。

</details>

### 🔎 どこを見れば分かるか

| 分からないこと | 見る場所 |
| --- | --- |
| コマンドで失敗を伝える方法 | ④ の公式ページの `CommandError` の説明。`closepoll` の例にも出てくる |
| API では、同じ2つの失敗をどう扱ったか | `shop/api.py` の `change_order_status`（`get_object_or_404` と `except ValueError`） |
| 期待されている文 | `tests/test_realtime.py` の `match=` |

### ▶️ 確かめる

```sh
uv run pytest tests/test_realtime.py
```

→ `3 passed`。さっきの2つのコマンドも、もう一度打って、1行で終わることを見てください。

<details><summary>📖 しくみ: なぜ CommandError にするのか（直したあとに開く）</summary>

**何をしているか**: 「想定している失敗」を `CommandError` に包みかえています。

**なぜ必要か**: トレースバックは「プログラムの書き間違い」を探す人向けの記録です。お店の人にとっての「注文が無い」「飛ばしすぎ」は書き間違いではなく、**使い方の失敗**です。見る人に合った形で伝えます。API で 404・409 を返したのと同じ考え方です。

**どういう原理で動くか**: `manage.py` は、`handle` から `CommandError` が飛んできたら、トレースバックを出さずに、メッセージだけを赤く出して、終了コード 1（失敗）で終わります。それ以外のエラーは、トレースバックを出します。どうしてもトレースバックが見たいときは、`--traceback` を付けます。

</details>

---

## 🔧 改造課題（10分）

**課題**: 進めたあと、2行目に注文の持ち主を出す。

```
注文 3: 確定 → 発送済み
持ち主: alice
```

**できたかの判定**: 本物の注文で打って、2行目に、その注文をした人のユーザー名が出る。`uv run pytest tests/test_realtime.py` が `3 passed` のまま。

**見る場所**: `shop/models.py` の `Order` が、だれの注文かを何で持っているか。

<details><summary>答え（書いてから開く）</summary>

`handle` の最後（`self.stdout.write(...)` の下）に1行足す。

```python
        self.stdout.write(f"持ち主: {order.user.username}")
```

`Order` は `user = models.ForeignKey(...)` で持ち主を持っています。`order.user` でユーザーがたどれ、その `username` を出します。このとき、runserver ではなくこのターミナルに、ユーザーを読む `SELECT` が1本増えます。

</details>

---

## 📝 ひとこと

`docs/notes.md` の表に `realtime-1` の行を足して、「〜だと思っていたけど、実は〜」を1行書いてください。① の予想が外れたところを書くのがおすすめです。

**今日のコミットは、ここまでで十分です。** ④ まで進めなかった日も、② の 📝 と ③ で書いたことを `docs/notes.md` に残せば、それをコミットしてよいです。

---

## ✅ できるようになったこと

- 「画面が古いまま」の原因が、HTTP の「聞かれたら答える」にあると説明できる
- Network タブの Timing と runserver のログで、1回のやり取りがいつ終わるかを確かめられる
- Polling・SSE・WebSockets が、それぞれ何を変えて、この壁をこえるのかの地図を持っている
- 管理コマンドを作り、想定している失敗を `CommandError` で伝えられる

## ⏭️ 次の問い（第2回: Polling）

ブラウザが5秒ごとに `GET /api/orders` を聞き直せば、画面は変わるようになります。では、

- `/orders` のタブを開いたまま、**別のページに移ったら**、聞き直しはどうなるべき？
- 100人が `/orders` を開きっぱなしにしたら、1分間に Django に届く `orders` は何本？

## 🩺 詰まったら

| 症状 | まず見る所 |
| --- | --- |
| `Unknown command: 'advance_order'` | ファイルの場所が `shop/management/commands/advance_order.py` か。`runserver` と同じ、リポジトリ直下で打っているか |
| `unrecognized arguments: 3 shipped` | `add_arguments` を書いたか（外側だけの状態だと、何も受け取らない） |
| `argument status: invalid choice` | `shipped` のつづり。表示名（発送済み）ではなく、台帳の値（`shipped`）を渡す |
| `/orders` が「読み込めませんでした」 | ログインが切れている。`/login` でログインし直す |
| コミットのときに ruff が `F401`（使っていない import）で止まる | `# noqa: F401` を消したのに、まだ `Order` を使っていない。④ を書いてから消す |
