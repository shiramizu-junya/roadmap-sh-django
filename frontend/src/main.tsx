import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App.tsx";

// OS がダークモードなら、shadcn/ui のダークの色を使う（html に dark を付ける）
const dark = window.matchMedia("(prefers-color-scheme: dark)");
document.documentElement.classList.toggle("dark", dark.matches);
dark.addEventListener("change", (e) =>
    document.documentElement.classList.toggle("dark", e.matches),
);

createRoot(document.getElementById("root")!).render(
    <StrictMode>
        <App />
    </StrictMode>,
);
