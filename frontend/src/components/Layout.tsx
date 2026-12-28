import type { ReactNode } from "react";
import { NavLink } from "react-router";
import { cn } from "@/lib/utils";

// 上のメニュー。今いるページのリンクは色を濃くする
const LINKS = [
    { to: "/", label: "記事", end: true },
    { to: "/products", label: "商品", end: false },
    { to: "/cart", label: "カート", end: false },
    { to: "/orders", label: "注文履歴", end: false },
    { to: "/clock", label: "時計", end: false },
];

function Layout({ children }: { children: ReactNode }) {
    return (
        <div className="min-h-svh bg-muted/40">
            <header className="sticky top-0 z-10 border-b bg-background/80 backdrop-blur">
                <div className="mx-auto flex h-14 max-w-5xl items-center gap-6 px-4">
                    <NavLink to="/" className="font-semibold tracking-tight">
                        roadmap-sh-django
                    </NavLink>
                    <nav className="flex flex-1 items-center gap-1 text-sm">
                        {LINKS.map((link) => (
                            <NavLink
                                key={link.to}
                                to={link.to}
                                end={link.end}
                                className={({ isActive }) =>
                                    cn(
                                        "rounded-md px-3 py-1.5 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground",
                                        isActive &&
                                            "bg-muted font-medium text-foreground",
                                    )
                                }
                            >
                                {link.label}
                            </NavLink>
                        ))}
                    </nav>
                    <NavLink
                        to="/login"
                        className="text-sm text-muted-foreground hover:text-foreground"
                    >
                        ログイン
                    </NavLink>
                </div>
            </header>
            <main className="mx-auto max-w-5xl px-4 py-8">{children}</main>
        </div>
    );
}

export default Layout;
