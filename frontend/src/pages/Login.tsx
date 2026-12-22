import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { login } from "../api/client";

function Login() {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams(); // アドレスの ? のあと（Keycloak から戻ったときの印を読む）
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [oauthUser, setOauthUser] = useState(""); // Keycloak でログインした人の名前

    // Keycloak から戻ってログインできたら（?oauth=loggedin）、いまだれでログイン中かを Django に聞く
    useEffect(() => {
        if (searchParams.get("oauth") !== "loggedin") return;
        // API_URL（127.0.0.1:8000）ではなく、同じ住所（/api）に聞く。ログインの Cookie は、この住所にだけ付く
        fetch("/api/auth/oauth/me")
            .then((res) => res.json())
            .then((me: { username: string }) => setOauthUser(me.username));
    }, [searchParams]);

    function handleSubmit(e: SubmitEvent<HTMLFormElement>) {
        e.preventDefault(); // フォームの既定の送信（ページの読み込み直し）を止める
        login(username, password)
            .then(() => navigate("/orders")) // ログインできたら注文履歴へ
            .catch((e: unknown) => setError(String(e)));
    }

    return (
        <main>
            <h1>ログイン</h1>
            {error && <p>ログインできませんでした: {error}</p>}
            {oauthUser && <p>{oauthUser} でログイン中（Keycloak）</p>}
            {searchParams.get("oauth") === "failed" && (
                <p>Keycloak でのログインに失敗しました</p>
            )}
            {/* 行きと帰りの番号（state）が合わない = このブラウザが始めたログインではない */}
            {searchParams.get("oauth") === "state_mismatch" && (
                <p>
                    このブラウザで始めたログインではないため、ログインしませんでした
                </p>
            )}
            <form onSubmit={handleSubmit}>
                <p>
                    <label>
                        ユーザー名{" "}
                        <input
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                        />
                    </label>
                </p>
                <p>
                    <label>
                        パスワード{" "}
                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                        />
                    </label>
                </p>
                <button type="submit">ログイン</button>
            </form>
            <p>
                または <a href="/api/auth/oauth/login">Keycloak でログイン</a>
            </p>
        </main>
    );
}

export default Login;
