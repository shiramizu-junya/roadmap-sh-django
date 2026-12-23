import { CircleCheck, ShoppingCart, Star } from "lucide-react";
import { useEffect, useState } from "react";
import { ErrorAlert, Loading, PageHeader } from "@/components/PageState";
import { Alert, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
    CardTitle,
} from "@/components/ui/card";
import { yen } from "@/lib/format";
import { getJson, postJsonWithAuth } from "../api/client";
import type { components } from "../api/schema";

// 1件の商品。Ninja の ProductOut から自動で作った型を使う
type Product = components["schemas"]["ProductOut"];
type CartItemOut = components["schemas"]["CartItemOut"];

function ProductList() {
    const [products, setProducts] = useState<Product[] | null>(null);
    const [error, setError] = useState("");
    const [message, setMessage] = useState(""); // カートに入れた結果
    const [addError, setAddError] = useState(""); // カートに入れられなかった理由

    useEffect(() => {
        getJson<Product[]>("/products")
            .then((data) => setProducts(data))
            .catch((e: unknown) => setError(String(e)));
    }, []);

    function handleAdd(product: Product) {
        postJsonWithAuth<CartItemOut>("/cart/items", {
            product_id: product.id,
            quantity: 1,
        })
            .then((item) => {
                setAddError("");
                setMessage(
                    `「${item.name}」をカートに入れました（${item.quantity}個）`,
                );
            })
            .catch((e: unknown) => {
                setMessage("");
                setAddError(String(e));
            });
    }

    if (error)
        return <ErrorAlert title="読み込めませんでした" message={error} />;
    if (products === null) return <Loading />;

    return (
        <>
            <PageHeader
                title="商品一覧"
                description={`${products.length} 件の商品`}
            />
            {message && (
                <Alert className="mb-4">
                    <CircleCheck />
                    <AlertTitle>{message}</AlertTitle>
                </Alert>
            )}
            {addError && (
                <ErrorAlert
                    title="カートに入れられませんでした"
                    message={addError}
                />
            )}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {products.map((p) => (
                    <Card key={p.id} className="flex flex-col">
                        <CardHeader>
                            <CardTitle>{p.name}</CardTitle>
                            <CardDescription className="flex items-center gap-1">
                                {p.rating_avg === null ? (
                                    "レビューなし"
                                ) : (
                                    <>
                                        <Star className="size-3.5 fill-amber-400 text-amber-400" />
                                        {p.rating_avg.toFixed(1)}（
                                        {p.review_count}件）
                                    </>
                                )}
                            </CardDescription>
                        </CardHeader>
                        <CardContent className="flex flex-1 items-end justify-between">
                            <span className="text-2xl font-semibold">
                                {yen(p.price)}
                            </span>
                            {p.stock === 0 ? (
                                <Badge variant="destructive">売り切れ</Badge>
                            ) : (
                                <Badge variant="outline">在庫 {p.stock}</Badge>
                            )}
                        </CardContent>
                        <CardFooter>
                            <Button
                                className="w-full"
                                disabled={p.stock === 0}
                                onClick={() => handleAdd(p)}
                            >
                                <ShoppingCart />
                                {p.stock === 0 ? "売り切れ" : "カートに入れる"}
                            </Button>
                        </CardFooter>
                    </Card>
                ))}
            </div>
        </>
    );
}

export default ProductList;
