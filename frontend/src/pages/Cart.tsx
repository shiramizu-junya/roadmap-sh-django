import { ShoppingCart } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ErrorAlert, Loading, PageHeader } from "@/components/PageState";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { yen } from "@/lib/format";
import { getJsonWithAuth, postJsonWithAuth } from "../api/client";
import type { components } from "../api/schema";

type CartOut = components["schemas"]["CartOut"];
type OrderOut = components["schemas"]["OrderOut"];

function Cart() {
    const navigate = useNavigate();
    const [cart, setCart] = useState<CartOut | null>(null);
    const [loadError, setLoadError] = useState("");
    const [orderError, setOrderError] = useState("");
    const [sending, setSending] = useState(false); // 注文を送っている間は true

    useEffect(() => {
        getJsonWithAuth<CartOut>("/cart")
            .then((data) => setCart(data))
            .catch((e: unknown) => setLoadError(String(e)));
    }, []);

    function handleOrder() {
        setSending(true);
        postJsonWithAuth<OrderOut>("/orders")
            .then(() => navigate("/orders")) // 確定したら注文履歴へ
            .catch((e: unknown) => {
                setOrderError(String(e));
                setSending(false);
            });
    }

    if (loadError)
        return (
            <ErrorAlert title="読み込めませんでした" message={loadError}>
                <Link to="/login" className="underline">
                    ログインする
                </Link>
            </ErrorAlert>
        );
    if (cart === null) return <Loading rows={1} />;

    return (
        <div className="mx-auto max-w-2xl">
            <PageHeader title="カート" />
            {orderError && (
                <ErrorAlert title="注文できませんでした" message={orderError} />
            )}
            {cart.items.length === 0 ? (
                <Card>
                    <CardContent className="flex flex-col items-center gap-3 py-10 text-muted-foreground">
                        <ShoppingCart className="size-10" />
                        <p>カートは空です</p>
                        <Button asChild variant="outline">
                            <Link to="/products">商品を見る</Link>
                        </Button>
                    </CardContent>
                </Card>
            ) : (
                <Card>
                    <CardContent>
                        <ul className="divide-y">
                            {cart.items.map((item) => (
                                <li
                                    key={item.product_id}
                                    className="flex items-center justify-between py-3"
                                >
                                    <div>
                                        <p className="font-medium">
                                            {item.name}
                                        </p>
                                        <p className="text-sm text-muted-foreground">
                                            {yen(item.price)} × {item.quantity}
                                        </p>
                                    </div>
                                    <span>
                                        {yen(
                                            Number(item.price) * item.quantity,
                                        )}
                                    </span>
                                </li>
                            ))}
                        </ul>
                        <Separator className="my-2" />
                        <div className="flex items-center justify-between pt-2 text-lg font-semibold">
                            <span>合計</span>
                            <span>{yen(cart.total)}</span>
                        </div>
                    </CardContent>
                    <CardFooter>
                        <Button
                            className="w-full"
                            size="lg"
                            disabled={sending}
                            onClick={handleOrder}
                        >
                            {sending ? "注文しています…" : "注文を確定する"}
                        </Button>
                    </CardFooter>
                </Card>
            )}
        </div>
    );
}

export default Cart;
