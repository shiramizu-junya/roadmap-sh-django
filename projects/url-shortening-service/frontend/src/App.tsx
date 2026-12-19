import { useState } from "react";

// API の住所。Django の runserver を 8001 番で動かしている
const API_URL = "http://localhost:8001";

// POST /shorten が返す本文の形（Django の ShortURLOut と同じ）
type ShortURL = {
    id: number;
    url: string;
    shortCode: string;
    createdAt: string;
    updatedAt: string;
};

function App() {
    const [url, setUrl] = useState("");
    const [result, setResult] = useState<ShortURL | null>(null);
    const [status, setStatus] = useState<number | null>(null); // 返事の番号（201 か 200）
    const [error, setError] = useState<string | null>(null); // 断られたときの理由（400 の detail）。穴③ で使う

    async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
        event.preventDefault(); // フォームの既定の動き（ページの再読み込み）を止める
        const res = await fetch(`${API_URL}/shorten`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url }),
        });
        setStatus(res.status);
        const body = await res.json();
        setResult(res.ok ? body : null);
        setError(res.ok ? null : body.detail);
    }

    return (
        <main>
            <h1>URL 短縮</h1>
            <form onSubmit={handleSubmit}>
                <input
                    type="text"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    placeholder="https://example.com/very/long/path"
                />
                <button type="submit">短くする</button>
            </form>

            {error && <p className="error">{error}</p>}

            {result && (
                <div className="result">
                    <p>
                        {status === 201
                            ? "新しく作りました"
                            : "登録済みの URL です（前と同じコード）"}
                    </p>
                    <p>
                        短縮コード: <strong>{result.shortCode}</strong>
                    </p>
                    <p>元の URL: {result.url}</p>
                    <p>
                        作った日時:{" "}
                        {new Date(result.createdAt).toLocaleString("ja-JP")}
                    </p>
                </div>
            )}
        </main>
    );
}

export default App;
