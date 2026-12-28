import { LogOut, Package } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ErrorAlert, Loading, PageHeader } from "@/components/PageState";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
    Card,
    CardAction,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
} from "@/components/ui/card";
import { dateTime, yen } from "@/lib/format";
import { cn } from "@/lib/utils";
import { getJsonWithAuth, logout } from "../api/client";
import type { components } from "../api/schema";

type Order = components["schemas"]["OrderOut"];
type Status = components["schemas"]["Status"];

// 注文の状態の、画面に出す名前。Status の3つのどれかが抜けると、型のエラーになる
const STATUS_LABEL: Record<Status, string> = {
    placed: "確定",
    shipped: "発送済み",
    completed: "完了",
};

// 状態ごとの札の色（確定 = 灰・発送済み = 青・完了 = 緑）
const STATUS_COLOR: Record<Status, string> = {
    placed: "bg-secondary text-secondary-foreground",
    shipped: "bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300",
    completed:
        "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300",
};

function OrderList() {
    const navigate = useNavigate();
    const [orders, setOrders] = useState<Order[] | null>(null);
    const [error, setError] = useState("");
    const [checkedAt, setCheckedAt] = useState("");

    useEffect(() => {
        // 注文履歴を聞いて、画面に入れる
        function load() {
            getJsonWithAuth<Order[]>("/orders")
                .then((data) => {
                    setOrders(data);
                    setCheckedAt(new Date().toLocaleTimeString("ja-JP"));
                })
                .catch((e: unknown) => setError(String(e)));
        }
        load(); // 開いたらすぐ1回
        const timer = setInterval(load, 5000); // そのあと5秒ごと
        return () => clearInterval(timer); // 画面が消えるとき（別のページへ移るとき）に止める
    }, []);

    function handleLogout() {
        logout();
        navigate("/login");
    }

    if (error) {
        return (
            <ErrorAlert title="読み込めませんでした" message={error}>
                <Link to="/login" className="underline">
                    ログインする
                </Link>
            </ErrorAlert>
        );
    }
    if (orders === null) return <Loading />;

    return (
        <div className="mx-auto max-w-3xl">
            <PageHeader
                title="注文履歴"
                description={`${orders.length} 件の注文・${checkedAt} に確認`}
                action={
                    <Button variant="outline" size="sm" onClick={handleLogout}>
                        <LogOut />
                        ログアウト
                    </Button>
                }
            />
            {orders.length === 0 && (
                <Card>
                    <CardContent className="flex flex-col items-center gap-3 py-10 text-muted-foreground">
                        <Package className="size-10" />
                        <p>まだ注文はありません</p>
                    </CardContent>
                </Card>
            )}
            <div className="space-y-4">
                {orders.map((order) => (
                    <Card key={order.id}>
                        <CardHeader>
                            <CardTitle>注文 {order.id}</CardTitle>
                            <CardDescription>
                                {dateTime(order.created_at)}
                            </CardDescription>
                            <CardAction>
                                <Badge
                                    className={cn(
                                        "text-sm",
                                        STATUS_COLOR[order.status],
                                    )}
                                >
                                    {STATUS_LABEL[order.status]}
                                </Badge>
                            </CardAction>
                        </CardHeader>
                        <CardContent>
                            <ul className="divide-y text-sm">
                                {order.items.map((item) => (
                                    <li
                                        key={item.product_id}
                                        className="flex justify-between py-2"
                                    >
                                        <span>
                                            {item.name} × {item.quantity}
                                        </span>
                                        <span className="text-muted-foreground">
                                            {yen(
                                                Number(item.price) *
                                                    item.quantity,
                                            )}
                                        </span>
                                    </li>
                                ))}
                            </ul>
                            <div className="mt-2 flex justify-between border-t pt-3 font-semibold">
                                <span>合計</span>
                                <span>{yen(order.total)}</span>
                            </div>
                        </CardContent>
                    </Card>
                ))}
            </div>
        </div>
    );
}

export default OrderList;
