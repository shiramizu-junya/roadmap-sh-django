import { useEffect, useState } from "react";
import { Link } from "react-router";
import { ErrorAlert, Loading, PageHeader } from "@/components/PageState";
import { Badge } from "@/components/ui/badge";
import {
    Card,
    CardDescription,
    CardHeader,
    CardTitle,
} from "@/components/ui/card";
import { dateTime } from "@/lib/format";
import { getJson } from "../api/client";
import type { components } from "../api/schema";

// 記事の一覧。@paginate なので {"items": [...], "count": 全件数} の形（2-12）
type PagedPosts = components["schemas"]["PagedPostOut"];

function PostList() {
    const [page, setPage] = useState<PagedPosts | null>(null);
    const [error, setError] = useState("");

    useEffect(() => {
        getJson<PagedPosts>("/posts")
            .then((data) => setPage(data))
            .catch((e: unknown) => setError(String(e)));
    }, []);

    if (error)
        return <ErrorAlert title="読み込めませんでした" message={error} />;
    if (page === null) return <Loading />;

    return (
        <>
            <PageHeader
                title="記事一覧"
                description={`${page.count} 件の記事`}
            />
            <div className="grid gap-4 sm:grid-cols-2">
                {page.items.map((post) => (
                    <Link
                        key={post.id}
                        to={`/posts/${post.id}`}
                        className="group"
                    >
                        <Card className="h-full transition-shadow group-hover:shadow-md">
                            <CardHeader>
                                <div className="mb-1 flex flex-wrap gap-1.5">
                                    {post.category && (
                                        <Badge variant="secondary">
                                            {post.category.name}
                                        </Badge>
                                    )}
                                    {post.tags.map((tag) => (
                                        <Badge key={tag.id} variant="outline">
                                            #{tag.name}
                                        </Badge>
                                    ))}
                                </div>
                                <CardTitle className="group-hover:underline">
                                    {post.title}
                                </CardTitle>
                                <CardDescription>
                                    {dateTime(post.created_at)}
                                </CardDescription>
                            </CardHeader>
                        </Card>
                    </Link>
                ))}
            </div>
        </>
    );
}

export default PostList;
