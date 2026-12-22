# MX: oauth — OAuth 2.0 と OpenID Connect（作り直し版）

本編アプリ（blog・accounts と React の画面）に、**「Keycloak でログイン」**を足しながら学ぶ。
作り方は `docs/_prompt.md` §0.6（アプリを育てながら学ぶ）に従う。各回は「見本を触る → 裏のやり取りを見る → 穴を埋める」の順。

**前の版との関係**: 前の `oauth-1`（2026-11-30、`mx-session-auth` ブランチの `docs/ext/oauth.md`）は、Django のコードを書かずに Keycloak の設定と curl だけで終わり、「何を作っているのか分からなかった」。この版は、その反省から作り直したもの（2026-12-19）。Keycloak の設定（`compose.yaml`・`keycloak/realm.json`）だけ、前の版から引き継いだ。

## 決めたこと（2026-12-19、読み手が選んだ）

| 項目 | 決めたこと | 理由 |
| --- | --- | --- |
| 題材 | 本編アプリ | JWT・Basic・セッションのログインがすでにあり、並べて比べられる |
| ログインの窓口（認可サーバー） | Keycloak（手元のコンテナ） | 中身・ログ・設定がすべて見える。外のアカウントが要らない |
| 書き方 | 手で書き、最終回でライブラリ（Authlib など）と読み比べる | 流れの1歩1歩が見える。新しいライブラリは足さない（PyJWT と cryptography は入っている） |
| ログインのあと | Django がセッションの Cookie を出す（session-auth の続き） | 身分証（トークン）をブラウザに置かない。画面と API は vite の proxy で同じ住所（localhost:5173）にする |
| CSRF（session-auth-3 の残り） | `web-security` で扱う | Web セキュリティの話題なので |

## 全7回

roadmap.sh/backend の **OAuth**（紫: おすすめ）と **OpenID**（灰色: いつ学んでもよい）を扱う。仕組みごと新しい技術なので、§0.6.6 の「基礎の回 → 応用の回」に分ける。

| 回 | 種類 | 画面でできるようになること | 新しく学ぶこと |
| --- | --- | --- | --- |
| 第1回 | 基礎（OAuth） | 「Keycloak でログイン」を押すと、Keycloak で合言葉を打ち、**引換券（code）を持って戻ってくる** | 3人の登場人物・リダイレクト・認可リクエスト・redirect_uri の登録 |
| 第2回 | 応用 | 戻ってきたら、画面に「kc-hanako でログイン中」と出る | code を身分証（アクセストークン）に引き換える（サーバーどうしの通信・client_secret） |
| 第3回 | 応用 | 他人の code を押し付けられても、ログインしない | `state`（行きと帰りが同じ人か） |
| 第4回 | 応用 | 途中で code を盗まれても、使えない | PKCE（`code_verifier` と `code_challenge`） |
| 第5回 | 基礎（OpenID Connect） | 戻ってきたら、画面に ID トークンの中身が出る | 認可と認証の違い・ID トークン（JWT）・`scope=openid` |
| 第6回 | 応用 | にせの ID トークンでは、ログインできない | 署名・`iss`・`aud`・`exp`・`nonce` を確かめ、`sub` で利用者を結びつける |
| 第7回 | 応用・まとめ | ログアウトすると Keycloak からも出る。2つ目のログインは合言葉なしで入れる（SSO） | ログアウト・SSO・ライブラリとの読み比べ・🧾 5つの問いのまとめ |

**同じ題材を何日も続けない**（§0.6.5）。疲れたら、第2回・第4回・第6回のあとで、別の題材を挟んでよい。

## コミットとタグ

- ブランチ: `mx-oauth`
- 各回: `見本: oauth 第N回 …`（タグ `oauth-0N-sample`）→ `穴: oauth 第N回 …`（タグ `oauth-0N-holes`）→ `教材: oauth 第N回 …`
- 教材: `docs/ext/oauth/0N-<名前>.md`
- テスト: `tests/test_oauth.py`

## 教材

- [第1回: 「Keycloak でログイン」を押すと、引換券（code）を持って戻ってくる](01-keycloak-login.md)
- [第2回: Keycloak から戻ると、「kc-hanako でログイン中」と出る](02-token-exchange.md)
- [第3回: 他人のログインの続き（code）を押し付けられても、ログインしない](03-state.md)（流れの図: [03-state-flow.html](03-state-flow.html)。ブラウザで開き、ボタンで1歩ずつ進める）
