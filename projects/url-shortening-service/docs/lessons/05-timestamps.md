# 第5回: 作った日時が「秒まで」の形でそろい、画面には日本時間で出る

**重要度**: 🔴 毎日使う — 「作った日時」「最後に変えた日時」は、ほとんどすべての表に付いているからです。日時の形（小数・タイムゾーン）が API ごとにバラバラだと、画面で並べ替えたり、ほかのシステムとつないだりするときに、すぐ困ります。
**前提**: 第1回（`ShortURL` の表を作り、`ShortURL.objects.create(…)` で1行保存する）。
**この回で新しく学ぶこと**: **「保存の直前に、自分で値を入れる」方法**（モデルの `save()` を上書きする）。画面の方は、UTC の日時を「見る人の時刻」に直して出します。
**書く量**: 3か所、合わせて6行（import の1行を含む）。

分からないところがあっても、印を付けて先へ進んでかまいません。分からない言葉は `?: <言葉>` と送ってください。

---

## 🔁 前回の思い出し

第4回で、`/docs` の画面から新しい URL を送ったとき、Response body の `createdAt` と `updatedAt` はどんな形でしたか？ 要件（`docs/requirements.md`）では、どんな形にすると決めてありましたか？（「分からない」でかまいません）

<details><summary>答え</summary>

今はこんな形です（第4回の ⏭️ で見ました）。

```json
"createdAt": "2026-12-15T12:24:47.811Z",
"updatedAt": "2026-12-15T12:24:47.812Z"
```

要件では「**UTC で、末尾に `Z`、秒まで（小数なし）**。例: `2021-09-01T12:00:00Z`」「**作った直後は同じ値**」と決めてあります。今は、秒の後ろに `.811` のような**小数**が付いていて、しかも `createdAt` と `updatedAt` が **0.001 秒ずれる**ことがあります。この回で、両方を直します。

</details>

---

## ① 今日できるようになること

**新しい URL を短くすると、`createdAt` と `updatedAt` が `2026-12-16T12:00:00Z` の形（小数なし）で、同じ値になります。画面の「作った日時」には、`2026/12/16 21:00:00` のように日本時間で出ます。**

```mermaid
flowchart LR
    A["今<br/>createdAt: …12:24:47.811Z<br/>updatedAt: …12:24:47.812Z<br/>画面: 2026-12-15T12:24:47.811Z"] -->|この回のあと| B["createdAt: …12:24:47Z<br/>updatedAt: …12:24:47Z<br/>画面: 2026/12/15 21:24:47"]
```

**今のままだと何が困るか**:

- **小数があったり無かったりする**: この API を使う人が、「`2021-09-01T12:00:00Z` の形」という説明を信じて、その形だけを読めるプログラムを書くと、`.811` が付いたときに読めずに壊れます。
- **作った直後なのに、2つの日時が違う**: 「`createdAt` と `updatedAt` が同じなら、まだ一度も変えていない」という見分け方ができなくなります。0.001 秒の違いでも、プログラムは「違う」と判断します。
- **画面の日時が読みにくい**: 画面に `2026-12-15T12:24:47.811Z` と出ても、利用者は「これは日本時間の何時？」と計算しないといけません（`Z` は UTC。日本時間は9時間進んでいる）。

**実務では、こんな場面で役立ちます。**

- 注文・投稿・予約などの「作った日時」「最後に変えた日時」を、API で決めた形にそろえる
- 保存の直前に、ほかの値も自動で入れる（例: 名前の前後の空白を取る、「最後に変えた人」を入れる）
- サーバーは UTC で持ち、画面で見る人の時刻に直す（海外の利用者がいても、同じデータで正しく出せる）

---

## 🧭 全体の中のいま

今日さわるのは、次の図の3か所（穴①〜③）です。今回は、Ninja の窓口（`api.py`）ではなく、その奥の**モデル**（`models.py`）に手を入れます。日時は、保存するときに決まるからです。

```mermaid
flowchart LR
    subgraph ブラウザ["ブラウザ（localhost:5174）"]
        R["React の画面<br/>frontend/src/App.tsx<br/>✍️ 穴③: 日本時間で出す"]
    end
    subgraph Django["Django（localhost:8001）"]
        N["Ninja の窓口<br/>shortener/api.py<br/>（今回は変えない）"]
        M["ShortURL の save()<br/>shortener/models.py<br/>✍️ 穴①: 時計を1回だけ読む<br/>✍️ 穴②: 2つの日時に入れる"]
    end
    DB[("MySQL<br/>表 shortener_shorturl")]
    R -- "POST {url}" --> N
    N -- "(a) create(…)" --> M
    M -- "(b) INSERT" --> DB
    N -- "(c) 201 {createdAt, updatedAt}" --> R
```

> 図の `(a)` `(b)` `(c)` は、③ で見る順番です。

---

## 🛠️ 準備（毎回）

いつもの3つのターミナルに加えて、**今回は最初に1回だけ、マイグレーションを当てます**。

| ターミナル | 打つ場所 | コマンド |
| --- | --- | --- |
| 1 | リポジトリ直下 | `docker compose up -d` |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py migrate`（**今回だけ**。終わったら次の行） |
| 2 | `projects/url-shortening-service/` | `uv run python manage.py runserver 8001` |
| 3 | `projects/url-shortening-service/frontend/` | `npm run dev` |

`migrate` で、次のように出れば OK です。

```
  Applying shortener.0002_save_sets_timestamps... OK
```

> 💡 **このマイグレーションは何？** モデルの `created_at` と `updated_at` から、`auto_now_add=True` と `auto_now=True` を外しました（理由は ③ と ④ で分かります）。Django は、モデルの書き方が変わると、それをマイグレーションのファイルに記録します。今回は「Django の中での扱い」が変わるだけで、**MySQL の表の形は変わりません**。`uv run python manage.py sqlmigrate shortener 0002` で、実行される SQL を見ると `-- (no-op)`（何もしない）と出ます。

ブラウザで http://localhost:5174 を開きます。

---

## ② 完成見本を触る

穴のある2つのファイルを、見本（タグ `l05-sample`）の中身に一時的に入れ替えます。今回は `models.py` と `App.tsx` です。

```sh
# リポジトリ直下（roadmap-sh-django）で
git restore --source=l05-sample -- projects/url-shortening-service/shortener/models.py projects/url-shortening-service/frontend/src/App.tsx
```

ブラウザで、次の2つを確かめてください。

1. まだ使っていない URL（例: `https://example.com/l05/a`）で「短くする」を押す → **「作った日時: 2026/12/16 21:33:31」** のように、日本時間で、`T` も `Z` も小数も無い形で出る
2. Chrome の開発者ツール（`Cmd + Option + I`）の **Network** タブで、`POST` の行の **Response** を見る → `createdAt` と `updatedAt` が **`"2026-12-16T12:33:31Z"` の形で、同じ値**

画面の時刻（21時）と、Response の時刻（12時）が **9時間ずれている**のを確かめてください。どちらも**同じ瞬間**です。Response は UTC（イギリスの時刻。`Z` が目印）、画面は日本時間（UTC より9時間進んでいる）で表しています。

見本を触り終えたら、まだ穴の状態には戻らずに、そのまま ③ に進んでください。③ も見本で見ます。

---

## ③ 裏のやり取りを見る

今回は、**ターミナル2（runserver）に出る SQL** の、`INSERT` の行をよく見ます。

**🤔 先に考える**: 第4回までのアプリ（`auto_now_add=True` と `auto_now=True`）では、`createdAt` と `updatedAt` が 0.001 秒ずれることがありました。同じ1回の保存なのに、なぜずれると思いますか？ **A. MySQL が、列ごとに別々の時刻を入れている** / **B. Django が、列ごとに別々に時計を読んでいる**

<details><summary>答え</summary>

**B** です。`auto_now_add=True` の列も、`auto_now=True` の列も、保存の直前に**それぞれが自分で** `timezone.now()`（今の時刻）を呼びます。時計を2回読むので、その間にほんの少し時間が進むと、値がずれます。MySQL は、Django から渡された値をそのまま入れているだけです。下で、Django が渡している値を見ます。

</details>

### 見る手順

1. ターミナル2で `Enter` を数回押して、空行を入れておきます。
2. まだ使っていない URL（例: `https://example.com/l05/b`）で「短くする」を押します。
3. ターミナル2の `INSERT` の行を探し、`VALUES (…)` の中の**2つの日時**を見ます。

```
(0.002) INSERT INTO `shortener_shorturl` (`url`, `short_code`, `created_at`, `updated_at`) VALUES ('https://example.com/l05/b', 'xY7pQa', '2026-12-16 12:33:31', '2026-12-16 12:33:31'); …
```

**2つの日時が、小数なしで、まったく同じ**です。これが見本の動きです。

比べるために、第4回までのアプリ（`auto_now_add` と `auto_now`）では、同じ行は**たとえば**こうなります（数字は一例です）。

```
… VALUES ('https://example.com/l04/b', 'aB3xYz', '2026-12-15 12:24:47.811432', '2026-12-15 12:24:47.811468'); …
```

小数が6けた（マイクロ秒。100万分の1秒）まで付いていて、最後の方が違います（`…432` と `…468`）。Response で `.811Z` と3けたしか見えなかったのは、Django が JSON にするときに、ミリ秒（1000分の1秒）までに切っていたからです。

### 見たものを図にすると

```mermaid
sequenceDiagram
    autonumber
    participant B as ブラウザ（React の画面）
    participant N as Ninja の窓口（api.py）
    participant M as ShortURL の save()（models.py）
    participant DB as MySQL
    B->>N: POST /shorten {"url": "…/l05/b"}
    N->>M: ShortURL.objects.create(url=…, short_code=…)
    Note over M: 時計を1回だけ読み、小数を切る（穴①）<br/>→ 2026-12-16 12:33:31
    Note over M: created_at と updated_at に<br/>同じ値を入れる（穴②）
    M->>DB: INSERT … VALUES (…, '…12:33:31', '…12:33:31')
    N-->>B: 201 {"createdAt": "…T12:33:31Z", "updatedAt": "…T12:33:31Z"}
    Note over B: new Date(…) で日本時間に直して出す（穴③）<br/>→ 2026/12/16 21:33:31
```

> 📇 **UTC と `Z`** — 正式名称: **協定世界時（Coordinated Universal Time）**
> かみくだくと: 世界の時刻の「基準」です。イギリスの時刻とほぼ同じで、日本時間（JST）は UTC より9時間進んでいます（UTC の 12時 = 日本の 21時）。日時の末尾の **`Z`** は「これは UTC です」という印です。
> 似た言葉との違い: `+00:00` も「UTC から0時間ずれ」なので、`Z` と同じ意味です。`+09:00` は日本時間。要件では、書き方を1つにそろえるために `Z` だけを使うと決めてあります。
> この教材では: Django の設定で `USE_TZ = True`・`TIME_ZONE = "UTC"` にしてあるので、Django は日時をいつも UTC で扱い、MySQL にも UTC で保存します。画面で、見る人の時刻に直します。根拠: https://docs.djangoproject.com/ja/5.2/topics/i18n/timezones/

見終わったら、2つのファイルを穴の状態に戻します。

```sh
# リポジトリ直下で
git restore -- projects/url-shortening-service/shortener/models.py projects/url-shortening-service/frontend/src/App.tsx
```

`git status` で何も出なければ、戻っています。

戻したら、画面で**まだ使っていない URL**を入れて「短くする」を押してみてください。**何も出ません**。Network タブの `POST` は **500**、ターミナル2の最後の行はこうです。

```
django.db.utils.IntegrityError: (1048, "Column 'created_at' cannot be null")
```

「`created_at` の列は空にできません」と、MySQL に断られました。`auto_now_add=True` を外したので、だれも `created_at` に値を入れていないからです。これを、穴①②で自分で入れます。

---

## ④ 分解して作り直す

穴は ① → ② → ③ の順に埋めます。

穴の状態の `models.py` には、`save()` という関数が、**中身がほとんど空のまま**置いてあります。

```python
    def save(self, *args: Any, **kwargs: Any) -> None:
        """保存のたびに、今の時刻を「秒まで」で入れる。作るときは、作った日時にも同じ時刻を入れる。"""
        # ✍️ 第5回 穴①: ここを書く（1行）
        # ✍️ 第5回 穴②: ここを書く（3行）
        super().save(*args, **kwargs)
```

> 📇 **`save()` の上書き** — 正式名称: **メソッドのオーバーライド（override）**
> かみくだくと: Django が最初から持っている「保存する」という動き（`save()`）に、**自分の処理を前に足す**書き方です。
> 何が起きるか: `ShortURL.objects.create(…)` は、中で `ShortURL(…)` を作ってから `.save()` を呼びます。`ShortURL` に `save()` を書いておくと、Django は**こちらの `save()` を呼びます**。最後の `super().save(*args, **kwargs)` は、「ここまで自分の処理をしたので、あとは Django が最初から持っている保存（INSERT や UPDATE を送る）をして」という意味です。
> `*args, **kwargs`: `save()` に渡されたもの（`using=…` など）を、受け取ったまま、すべて `super().save` に渡すための書き方です。中身を気にする必要はありません。
> 根拠: https://docs.djangoproject.com/ja/5.2/topics/db/models/#overriding-predefined-model-methods

### 🗺️ 今日の地図

```mermaid
flowchart LR
    A["穴① 時計を1回だけ読む<br/>小数を切り捨てる"] --> B["穴② 2つの日時に入れる<br/>作るときだけ created_at"] --> C["穴③ 画面<br/>日本時間で出す"]
```

---

### チャンク①: 穴① — 時計を1回だけ読み、小数を切り捨てる（`shortener/models.py` の `save`）

**🤔 先に考える**: Django で「今の時刻」を取ると、どこまで細かい値が返ってくると思いますか？ **A. 秒まで** / **B. 秒の小数（100万分の1秒）まで**

<details><summary>答え</summary>

**B** です。下の ▶️ で、実際に見ます。要件では「秒まで」なので、小数の部分を **0 にして**（切り捨てて）使います。

</details>

ここで使う道具は、この回で**初めて**出てきます。なので、**完成した2行を見て、手で打ちます**（コピペはしないでください）。打つ前に、下の 🔬 の分解表を読みます。

**🎯 書くもの**: `shortener/models.py` の2か所です。

1. 上の方の `# ✍️ 第5回 穴①: この下の行の、さらに下に import を1行` の2行下（`from django.db import models` の次の行）に、`django.utils` の `timezone` を読み込む1行。書いたら、`# ✍️ 第5回 穴①` のコメント行は消してください
2. `save` の中の `# ✍️ 第5回 穴①: ここを書く（1行）` の代わりに、今の時刻を取り、秒の小数を 0 にして、`now` という名前を付ける1行

**🔬 1行ずつ分解**（打つ前に読む）

```python
from django.utils import timezone
```

```python
        now = timezone.now().replace(microsecond=0)
```

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `django.utils.timezone` | タイムゾーン（Django の道具） | Django の、タイムゾーン付きで日時を扱う道具の置き場所 | ― |
| `timezone.now()` | ナウ（`django.utils.timezone.now`） | **今の時刻**を、UTC のタイムゾーン付きで返す。`auto_now` も中でこれを呼んでいる | Python の `datetime.now()` は、タイムゾーンが付かない（どこの時刻か分からない）ので、Django では使わない |
| `.replace(microsecond=0)` | リプレイス（`datetime.replace`） | 日時の一部だけを取り替えた、**新しい日時**を作る。ここでは「マイクロ秒（秒の小数）」を 0 にする。四捨五入ではなく、切り捨て | 書かないと、小数が付いたまま保存される |
| `now =` | 代入 | 取った時刻に `now` という名前を付ける。この1回の保存の中では、ずっとこの値を使う | ― |

**✍️ 自分で書く**: 上の2行を、分解表を見ながら手で打ちます。

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
 from typing import Any
 
-# ✍️ 第5回 穴①: この下の行の、さらに下に import を1行（django.utils の timezone）
 from django.db import models
+from django.utils import timezone
 
```

```diff
         """保存のたびに、今の時刻を「秒まで」で入れる。作るときは、作った日時にも同じ時刻を入れる。"""
-        # ✍️ 第5回 穴①: ここを書く（1行）
+        now = timezone.now().replace(microsecond=0)  # 時計を読むのは1回だけ。秒の小数は切り捨てる
         # ✍️ 第5回 穴②: ここを書く（3行）
         super().save(*args, **kwargs)
```

</details>

**▶️ 確かめる**: まだ `now` をどこにも入れていないので、画面は 500 のままです（Zed に、`now` が「使われていない」という ruff の波線 `F841` も出ます。穴②で使うと消えます）。そこで、**道具だけを取り出して**、直接動かしてみます。

```sh
# projects/url-shortening-service/ で
uv run python manage.py shell
```

`>>>` が出たら、1行ずつ打ちます。

```python
>>> from django.utils import timezone
>>> n = timezone.now()
>>> n
>>> n.replace(microsecond=0)
>>> n
```

次のように出ます（時刻は打ったときのもの）。

```
datetime.datetime(2026, 12, 16, 12, 34, 7, 385599, tzinfo=datetime.timezone.utc)
datetime.datetime(2026, 12, 16, 12, 34, 7, tzinfo=datetime.timezone.utc)
datetime.datetime(2026, 12, 16, 12, 34, 7, 385599, tzinfo=datetime.timezone.utc)
```

- 1行目: `timezone.now()` は、秒（`7`）の後ろに **`385599`**（マイクロ秒）まで持っています。`tzinfo=…utc` は「UTC の時刻」という印です。
- 2行目: `.replace(microsecond=0)` の結果は、マイクロ秒が消えています（0 のときは表示されません）。
- 3行目: **元の `n` は変わっていません。** `.replace` は元を書き換えるのではなく、**新しい日時を作って返す**からです。だから、`now = …` と名前を付けて受け取る必要があります。

終わったら `exit()` で抜けます。

**🔎 答えの見つけ方**: 「この値は、どこまで細かいのか」「この関数は元を書き換えるのか、新しいものを返すのか」は、今のように **`manage.py shell` で打って、前後を見比べる**のが確実です。

**📖 しくみ**

- **何をしているか**: 保存の直前に、今の時刻を**1回だけ**読み、秒の小数を切り捨てた値を `now` として持っておきます。穴②で、この1つの値を2つの列に入れます。
- **なぜ必要か**: 第4回までは、`auto_now_add` と `auto_now` が、それぞれ別々に時計を読んでいました（③ の 🤔）。時計を読む回数を**1回にすれば**、2つの列は必ず同じ値になります。また、要件の「秒まで（小数なし）」に合わせるために、保存する前に小数を落とします。保存する値そのものを秒までにしておけば、JSON にするときも、あとで読み出すときも、小数は出てきません。
- **どういう原理で動くか**: `timezone.now()` は、パソコンの時計から今の時刻を読み、Django の設定（`USE_TZ = True`）に従って、UTC のタイムゾーン付きの `datetime` を返します。`datetime` は、年・月・日・時・分・秒・マイクロ秒・タイムゾーンの組です。`.replace(microsecond=0)` は、この組のうちマイクロ秒だけを 0 にした新しい組を作ります。Python の `datetime` は「作ったら中身を変えられない」（イミュータブル）ので、取り替えたいときは、いつも新しいものを作ります。

---

### チャンク②: 穴② — 2つの日時に入れる（`shortener/models.py` の `save`）

**🤔 先に考える**: `save()` は、新しく作るとき（INSERT）だけでなく、すでにある行を変えるとき（UPDATE）にも呼ばれます。2つの列のうち、**変えるときには触ってはいけない**のはどちらですか？ **A. `created_at`（作った日時）** / **B. `updated_at`（最後に変えた日時）**

<details><summary>答え</summary>

**A. `created_at`** です。「作った日時」は、作った瞬間に1回だけ決まり、あとで変えてはいけません。一方、「最後に変えた日時」は、保存のたびに今の時刻に変えます。これは、第4回まで使っていた `auto_now_add`（作るときだけ）と `auto_now`（保存のたびに）の違いと同じです。それを、自分で書き直します。

</details>

**🎯 書くもの**: `save` の中の `# ✍️ 第5回 穴②: ここを書く（3行）` の代わりに、次の3行を書きます。

1. もし、この行が**まだ DB に無い**（新しく作る）なら
2. `created_at` に `now` を入れる
3. （作るときも変えるときも）`updated_at` に `now` を入れる

**✍️ 自分で書く**（穴うめ）: `___` を埋めます。

```python
        if self._state.adding:  # まだ DB に無い（新しく作る）とき
            self.___ = now
        self.___ = now
```

| 空欄 | 何を見れば埋められるか |
| --- | --- |
| 2行目の `self.___` | 作るときだけ入れる列（🤔 の答え） |
| 3行目の `self.___` | 保存のたびに入れる列。`if` の外（字下げが浅い）なので、作るときも変えるときも動く |

> 📇 **`self._state.adding`** — 正式名称: **`Model._state.adding`**（Django のモデルの状態）
> かみくだくと: 「この1件は、**まだ DB に保存されていない**（これから INSERT する）」なら `True`、「DB から読み出したもの・一度保存したもの」なら `False` になる印です。
> 似た言葉との違い: `self.pk is None`（主キーがまだ無い）で見分ける書き方もありますが、主キーを自分で決める表では使えません。`_state.adding` は、Django が「新しく作るのか」を記録している印そのものなので、どんな表でも使えます。名前が `_` で始まっていますが、Django のドキュメントに載っている、使ってよいものです。
> 根拠: https://docs.djangoproject.com/ja/5.2/ref/models/instances/#django.db.models.Model._state

<details><summary>ヒント1: 使う部品の名前</summary>

`created_at`、`updated_at`

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
         now = timezone.now().replace(microsecond=0)  # 時計を読むのは1回だけ。秒の小数は切り捨てる
-        # ✍️ 第5回 穴②: ここを書く（3行）
+        if self._state.adding:  # まだ DB に無い（新しく作る）とき
+            self.created_at = now
+        self.updated_at = now
         super().save(*args, **kwargs)
```

</details>

**▶️ 確かめる**: 保存して、画面で**まだ使っていない URL**（例: `https://example.com/l05/c`）を入れて「短くする」を押します。

- **画面**: 結果が出ます（500 が直りました）。「作った日時」は、まだ `2026-12-16T12:40:05Z` の形（UTC のまま）です。これは穴③で直します。
- **Network タブ**: `POST` の Response で、`createdAt` と `updatedAt` が**小数なしで、同じ値**です。
- **ターミナル2**: `INSERT` の行の2つの日時が、小数なしで同じです。

テストも動かしてみましょう。

```sh
# projects/url-shortening-service/ で
uv run pytest
```

→ **18 passed** と出れば、Django の側はできあがりです（第5回で足したテスト2つも通ります）。

> 💡 第5回で足したテストのうち、`test_秒の変わり目をまたいでも作った日時と最後に変えた日時は同じ` は、**時計を読むたびに時刻が進む、にせものの時計**（1回目は `12:00:00.999999`、2回目は `12:00:01.000001`）に差し替えて試しています。もし時計を2回読んでいたら、小数を切り捨てても `12:00:00` と `12:00:01` に分かれて、このテストは落ちます。「時計を1回だけ読む」ことを確かめるテストです。

**🔎 答えの見つけ方**: `IntegrityError: … cannot be null` が出たら、「その列に、だれが値を入れるはずだったか」を考えます。今回は、`auto_now_add` を外したので、入れる役が `save()` に移りました。**エラーに出た列の名前で、`models.py` を検索**すると、入れる役の行が見つかります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `if self._state.adding:` | 状態を調べる | 新しく作るときだけ、下の行を実行する | `if` を外すと、変えるたびに「作った日時」も変わってしまう |
| `self.created_at = now` | 代入 | 作った日時に、穴①の `now` を入れる | 無いと、`created_at` が空のまま INSERT され、`IntegrityError`（今見たエラー） |
| `self.updated_at = now` | 代入 | 最後に変えた日時に、**同じ** `now` を入れる | ここで `timezone.now()` をもう一度呼ぶと、時計を2回読むことになり、ずれる |
| `super().save(*args, **kwargs)` | 親の save を呼ぶ | 値を入れ終えたので、Django の本来の保存（INSERT / UPDATE）をする | 無いと、何も保存されない |

**📖 しくみ**

- **何をしているか**: 保存の直前に、穴①の `now` を、新しく作るときは `created_at` と `updated_at` の両方に、変えるときは `updated_at` だけに入れています。そのあとで、Django の本来の保存を呼んでいます。
- **なぜ必要か**: `auto_now_add` と `auto_now` は便利ですが、それぞれが別々に時計を読むので、作った直後の2つの値がずれます。また、秒の小数を落とす設定もありません。「同じ値」「小数なし」という要件を守るには、値を入れる役を自分で引き受ける必要があります。
- **どういう原理で動くか**: `api.py` の `ShortURL.objects.create(url=…, short_code=…)` は、中で `ShortURL(url=…, short_code=…)` を作り、その `.save()` を呼びます。この時点で `_state.adding` は `True` です。上書きした `save()` が先に動いて `created_at` と `updated_at` に同じ `now` を入れ、`super().save()` が INSERT の SQL を作って MySQL に送ります。保存が終わると、Django は `_state.adding` を `False` にします。あとで同じ行を変えて `save()` すると、`if` の中には入らず、`updated_at` だけが新しい時刻になります。Ninja は、保存された `ShortURL` の `created_at`（マイクロ秒が 0 の UTC の `datetime`）を JSON にするとき、小数の無い `2026-12-16T12:40:05Z` の形で書き出します。

---

### チャンク③: 穴③ — 日本時間で出す（`frontend/src/App.tsx`）

ここは React（JavaScript）の書き方です。第3回までに、`fetch` や三項演算子を書いてきました。今回の部品（`new Date`・`toLocaleString`）は初めてですが、1行だけなので、**日本語の説明（🎯）とヒントを見て書きます**。

**🤔 先に考える**: API は `"2026-12-16T12:40:05Z"`（UTC）を返します。これを日本時間に直すのは、**どこ**でやるのがいいと思いますか？ **A. Django で、日本時間にしてから返す** / **B. 画面で、見る人の時刻に直す**

<details><summary>答え</summary>

**B** です。API が返すのは、だれが見ても同じ意味になる UTC にしておき、**見る人に合わせて直すのは画面の仕事**にします。そうすれば、海外の人が同じ API を使っても、その人のパソコンの時刻で正しく出せます。ブラウザは、パソコンに設定されたタイムゾーン（日本なら日本時間）を知っているので、直すのは簡単です。要件でも「日本時間（`+09:00`）の形にはしない」と決めてあります。

</details>

**🎯 書くもの**: `# ✍️ 第5回 穴③` のすぐ下の行（`<p>作った日時: {result.createdAt}</p>`）の、`{result.createdAt}` の部分を、次のものに書き換えます。書き終えたら、`# ✍️ 第5回 穴③` のコメント行は消してください。

- `result.createdAt`（文字列）から、JavaScript の日時（`Date`）を作る
- それを、日本の書き方（`"ja-JP"`）の文字列にする

<details><summary>ヒント1: 使う部品の名前</summary>

`new Date(文字列)`、`.toLocaleString("ja-JP")`

</details>

<details><summary>ヒント2: 骨組み</summary>

```tsx
                    <p>作った日時: {new Date(___).toLocaleString(___)}</p>
```

</details>

<details><summary>答え合わせ（差分。前後2行つき）</summary>

```diff
                     <p>元の URL: {result.url}</p>
-                    {/* ✍️ 第5回 穴③: この下の行の {result.createdAt} を、日本時間の読みやすい形にする */}
-                    <p>作った日時: {result.createdAt}</p>
+                    <p>
+                        作った日時:{" "}
+                        {new Date(result.createdAt).toLocaleString("ja-JP")}
+                    </p>
                 </div>
```

1行で書いても、保存すると Zed が上のように折り返して整形します。`{" "}` は、折り返したときに「作った日時:」と日時の間の空白が消えないように、Prettier が足す印です。どちらも同じ意味です。

</details>

**▶️ 確かめる**: 保存して、まだ使っていない URL（例: `https://example.com/l05/d`）で押します。

- 「作った日時: **2026/12/16 21:45:12**」のように、日本時間で、`T` も `Z` も無い形で出る
- Network タブの Response の `createdAt` は、これまでどおり UTC（`…T12:45:12Z`）。**画面と9時間ずれている**

型チェックも動かしておきます。

```sh
# projects/url-shortening-service/frontend/ で
npx tsc -b
```

→ 何も出なければ OK です。

**🔎 答えの見つけ方**: 画面に `Invalid Date` と出たら、`new Date(…)` に渡した文字列が日時として読めていません。Console タブで `new Date("2026-12-16T12:45:12Z")` と打って、どう読まれるかを試すと、原因が分かります。

**🔬 1行ずつ分解**

| 部品 | 読み方（正式名称） | 意味 | 無いと / 変えるとどうなる |
| --- | --- | --- | --- |
| `new Date(result.createdAt)` | デイト（JavaScript の `Date`） | 文字列 `"2026-12-16T12:45:12Z"` を読んで、JavaScript の日時を作る。`Z` があるので「UTC の 12:45」と分かる | `Z` が無い文字列だと、ブラウザによって読み方が変わることがある。要件で `Z` を付けると決めたのは、このため |
| `.toLocaleString("ja-JP")` | ロケール文字列（`Date.toLocaleString`） | 日時を、見る人のパソコンのタイムゾーンに直し、日本の書き方（`2026/12/16 21:45:12`）の文字列にする | `"en-US"` にすると `12/16/2026, 9:45:12 PM`（アメリカの書き方） |

**📖 しくみ**

- **何をしているか**: API から届いた UTC の日時の文字列を、ブラウザの中で日時（`Date`）に変え、見る人のタイムゾーンと日本の書き方で、文字列にして出しています。
- **なぜ必要か**: UTC の `2026-12-16T12:45:12Z` は、プログラムには正確でも、人には読みにくく、日本時間に直す計算（+9時間）も必要です。画面で直しておけば、利用者は自分の時刻のまま読めます。
- **どういう原理で動くか**: `new Date("…Z")` は、文字列を読んで「1970年1月1日 0時（UTC）から何ミリ秒たったか」という1つの数として覚えます。この数は、世界のどこで見ても同じ瞬間を指します。`toLocaleString("ja-JP")` は、その数を、パソコンに設定されたタイムゾーン（日本なら UTC+9）の年・月・日・時・分・秒に直し、`"ja-JP"`（日本語・日本）の並べ方（年/月/日 時:分:秒）で文字列にします。

---

### 🧪 壊してみる（チャンク②の `if` で）

`shortener/models.py` の穴②の3行を、次のように**時計を2回読む**形に変えて保存します（`if` の中と外で、それぞれ `timezone.now()` を呼ぶ）。

```python
        if self._state.adding:
            self.created_at = timezone.now().replace(microsecond=0)
        self.updated_at = timezone.now().replace(microsecond=0)
```

**予想**: `uv run pytest` を動かすと、どうなると思いますか？ **A. 全部通る** / **B. 落ちるテストがある**

<details><summary>結果</summary>

**B** です。`test_秒の変わり目をまたいでも作った日時と最後に変えた日時は同じ` が落ちます。

```
AssertionError: assert '2026-12-16T12:00:01Z' == '2026-12-16T12:00:00Z'
```

にせものの時計が、1回目に `12:00:00.999999`、2回目に `12:00:01.000001` を返すので、小数を切り捨てても、`created_at` は `12:00:00`、`updated_at` は `12:00:01` になります。**小数を切り捨てるだけでは、ずれは防げません。** 秒の変わり目（`.999999` と `.000001` の間）は、1秒に1回、必ずやってきます。ずれを防いでいたのは、「時計を1回だけ読む」ことの方でした。

なお、画面から試すと、たいていは同じ値になります。秒の変わり目に当たるのは、とてもまれだからです。**まれにしか起きない失敗は、画面を触るだけでは見つからない**ので、にせものの時計でわざと起こすテストを書いておきます。

</details>

確かめたら、`now` を使う元の3行に**戻して保存**してください。

---

## ⑤ 画面で確かめる

穴を3つとも埋めたら、② で見本を触ったときと同じことを、自分で書いたコードで確かめます。

1. まだ使っていない URL で押す → 「作った日時」が**日本時間**で、`T`・`Z`・小数が無い形で出る
2. Network タブの Response → `createdAt` と `updatedAt` が **`…T12:00:00Z` の形で、同じ値**
3. ターミナル2の `INSERT` → 2つの日時が、小数なしで同じ
4. 同じ URL でもう一度押す → 「登録済みの URL です」と、**1と同じ「作った日時」**（第2回の動きが壊れていない）
5. `abc` で押す → 赤い枠で理由（第3回の動きが壊れていない）
6. テストと型チェックを動かす

```sh
# projects/url-shortening-service/ で
uv run pytest            # → 18 passed
cd frontend && npx tsc -b   # → 何も出なければ OK
```

7. 見本と見比べる → 違いが**コメントだけ**なら完成です

```sh
# リポジトリ直下で
git diff l05-sample -- projects/url-shortening-service/shortener/models.py projects/url-shortening-service/frontend/src/App.tsx
```

> ℹ️ 第4回までに作った行は、日時に小数が付いたまま DB に残っています。それらの URL をもう一度送ると（200 で返るとき）、Response の日時に小数が付いて見えます。今回の変更は「これから保存するもの」だけに効くからです。気になる場合は、DBeaver で古い行を消してかまいません（このアプリのデータは練習用です）。

---

## ✏️ 自分で地図を描く

今回も、**箱の数だけ**を決めた地図です。各 `＿＿＿` に「何が・何を」を一言ずつ書き込みます。

```
api.py の create(…) ──▶ ShortURL の save()
                          │
                          ├─ ＿＿＿（穴①: 時計を何回読む？ 小数はどうする？）
                          ├─ ＿＿＿ のときだけ ─▶ created_at = now（穴②）
                          ├─ updated_at = now（穴②: 作るときも、変えるときも）
                          └─ ＿＿＿（Django の本来の保存）──▶ INSERT（2つの日時は同じ）
ブラウザ ◀── {"createdAt": "…Z", …} ──── Ninja
   └─ ＿＿＿（穴③: UTC をどうやって日本時間に？）
```

<details><summary>答え合わせ</summary>

1. `timezone.now().replace(microsecond=0)` で、時計を1回だけ読み、秒の小数を切り捨てる
2. `self._state.adding`（まだ DB に無い、新しく作る）
3. `super().save(*args, **kwargs)`
4. `new Date(result.createdAt).toLocaleString("ja-JP")`

</details>

## 📝 ひとこと

「〜だと思っていたけど、実は〜」を1行書いて、`docs/notes.md` の表に足してください。

> 例: `auto_now_add` と `auto_now` は同じ時刻を入れてくれると思っていたけど、実はそれぞれが別々に時計を読んでいて、ずれることがあった。

## ✅ できるようになったこと

- [ ] `auto_now_add` と `auto_now` で、作った直後の2つの日時がずれる理由を説明できる
- [ ] `save()` を上書きして、保存の直前に自分で値を入れる書き方と、`_state.adding` で「作るとき」だけを見分ける理由を説明できる
- [ ] API は UTC（`Z`）で返し、画面で見る人の時刻に直す理由を説明できる

## ⏭️ 次の問い（第6回）

受け入れ条件のうち、残っているのは「長さ」「勝手な項目」「短縮コードの重複」です。このうち、**長さ**と**勝手な項目**は、実は**もう正しく動いています**。

- 2049文字の URL を送ると、第3回の `url_validator` が 400 で断る（`URLValidator` には、最初から「2048文字まで」という決まりが入っている）
- `{"url": "…", "shortCode": "mine"}` を送っても、`shortCode` は無視されて、ランダムなコードになる

→ **「もう動いている」ことを、どうやって確かめ、これからも壊れないようにすればいいでしょう？ そして、2048文字ちょうどの URL は、本当に通るでしょうか？** 次の回は、この問いから始めます。

## 🩺 詰まったら

次の3つの問いの、どれから聞くかを選んでください。

| 問い | 見る場所 |
| --- | --- |
| **Q1. 動いてる？** | ターミナル2（runserver）とターミナル3（`npm run dev`）が止まっていないか。`docker compose ps` で `db` が `running` か。runserver の起動時に `You have 1 unapplied migration(s)` と出ていたら、🛠️ 準備の `migrate` を忘れている |
| **Q2. 何て言ってる？** | ターミナル2の**最後の1行**。Chrome の DevTools の **Console** タブの赤い行 |
| **Q3. 呼んだら返事は来る？** | Network タブの Status の列（`201` 新しく作った / `200` 登録済み / `400` 送ったものがダメ / `500` Django の中でこわれた → Q2 へ。`cannot be null` なら穴①②） |
