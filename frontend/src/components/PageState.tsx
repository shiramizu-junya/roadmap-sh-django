import { CircleAlert } from "lucide-react";
import type { ReactNode } from "react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";

// ページの見出し。右側にボタンなどを置ける
export function PageHeader({
    title,
    description,
    action,
}: {
    title: string;
    description?: string;
    action?: ReactNode;
}) {
    return (
        <div className="mb-6 flex items-end justify-between gap-4">
            <div>
                <h1 className="text-2xl font-semibold tracking-tight">
                    {title}
                </h1>
                {description && (
                    <p className="mt-1 text-sm text-muted-foreground">
                        {description}
                    </p>
                )}
            </div>
            {action}
        </div>
    );
}

// 読み込み中。カードの形の灰色の箱を並べる
export function Loading({ rows = 3 }: { rows?: number }) {
    return (
        <div className="space-y-3" aria-label="読み込み中">
            {Array.from({ length: rows }, (_, i) => (
                <Skeleton key={i} className="h-24 w-full rounded-xl" />
            ))}
        </div>
    );
}

// 失敗したときの赤い枠
export function ErrorAlert({
    title,
    message,
    children,
}: {
    title: string;
    message: string;
    children?: ReactNode;
}) {
    return (
        <Alert variant="destructive" className="mb-4">
            <CircleAlert />
            <AlertTitle>{title}</AlertTitle>
            <AlertDescription>
                <p>{message}</p>
                {children}
            </AlertDescription>
        </Alert>
    );
}
