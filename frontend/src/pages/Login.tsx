import { useState } from "react";
import type { SubmitEvent } from "react";
import { useNavigate } from "react-router";
import { ErrorAlert } from "@/components/PageState";
import { Button } from "@/components/ui/button";
import {
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { login } from "../api/client";

function Login() {
    const navigate = useNavigate();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");

    function handleSubmit(e: SubmitEvent<HTMLFormElement>) {
        e.preventDefault(); // フォームの既定の送信（ページの読み込み直し）を止める
        login(username, password)
            .then(() => navigate("/orders")) // ログインできたら注文履歴へ
            .catch((e: unknown) => setError(String(e)));
    }

    return (
        <div className="mx-auto mt-8 max-w-sm">
            <Card>
                <CardHeader>
                    <CardTitle className="text-xl">ログイン</CardTitle>
                    <CardDescription>
                        ユーザー名とパスワードを入れてください
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    {error && (
                        <ErrorAlert
                            title="ログインできませんでした"
                            message={error}
                        />
                    )}
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div className="space-y-2">
                            <Label htmlFor="username">ユーザー名</Label>
                            <Input
                                id="username"
                                autoComplete="username"
                                value={username}
                                onChange={(e) => setUsername(e.target.value)}
                            />
                        </div>
                        <div className="space-y-2">
                            <Label htmlFor="password">パスワード</Label>
                            <Input
                                id="password"
                                type="password"
                                autoComplete="current-password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                            />
                        </div>
                        <Button type="submit" className="w-full">
                            ログイン
                        </Button>
                    </form>
                </CardContent>
            </Card>
        </div>
    );
}

export default Login;
