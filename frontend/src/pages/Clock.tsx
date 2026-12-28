import { useEffect, useState } from "react";
import { PageHeader } from "@/components/PageState";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { API_URL } from "../api/client";

function Clock() {
    const [now, setNow] = useState("--:--:--");
    const [connected, setConnected] = useState(false);

    useEffect(() => {
        const source = new EventSource(`${API_URL}/clock/stream`); // 道を開く
        source.onopen = () => setConnected(true); // つながったとき
        source.onmessage = (event) => setNow(event.data); // 1通届くたび
        source.onerror = () => setConnected(false); // 切れたとき（ブラウザが自分でつなぎ直す）
        return () => source.close(); // 画面が消えるときに、道を閉じる
    }, []);

    return (
        <div className="mx-auto max-w-3xl">
            <PageHeader
                title="Django の時計"
                description="この時刻は、ブラウザではなく Django が送っています"
                action={
                    <Badge variant={connected ? "default" : "secondary"}>
                        {connected ? "つながっている" : "切れている"}
                    </Badge>
                }
            />
            <Card>
                <CardContent className="py-10 text-center font-mono text-5xl">
                    {now}
                </CardContent>
            </Card>
        </div>
    );
}

export default Clock;
