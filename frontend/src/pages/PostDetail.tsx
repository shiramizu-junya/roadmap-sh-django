import { ArrowLeft } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { ErrorAlert, Loading } from "@/components/PageState";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { dateTime } from "@/lib/format";
import { getJson } from "../api/client";
import type { components } from "../api/schema";

type Post = components["schemas"]["PostOut"];

function PostDetail() {
    const { postId } = useParams(); // URL の /posts/:postId の部分（文字列）
    const [post, setPost] = useState<Post | null>(null);
    const [error, setError] = useState("");

    useEffect(() => {
        getJson<Post>(`/posts/${postId}`)
            .then((data) => setPost(data))
            .catch((e: unknown) => setError(String(e)));
    }, [postId]);

    if (error)
        return <ErrorAlert title="読み込めませんでした" message={error} />;
    if (post === null) return <Loading rows={1} />;

    return (
        <article className="mx-auto max-w-3xl">
            <Button asChild variant="ghost" size="sm" className="mb-4 -ml-2">
                <Link to="/">
                    <ArrowLeft />
                    記事一覧へ
                </Link>
            </Button>
            <Card>
                <CardContent className="space-y-4">
                    <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant="secondary">
                            {post.category?.name ?? "カテゴリなし"}
                        </Badge>
                        {post.tags.map((tag) => (
                            <Badge key={tag.id} variant="outline">
                                #{tag.name}
                            </Badge>
                        ))}
                    </div>
                    <h1 className="text-3xl font-bold tracking-tight">
                        {post.title}
                    </h1>
                    <p className="text-sm text-muted-foreground">
                        {dateTime(post.created_at)}
                    </p>
                    <Separator />
                    <p className="leading-8 whitespace-pre-wrap">{post.body}</p>
                </CardContent>
            </Card>
        </article>
    );
}

export default PostDetail;
