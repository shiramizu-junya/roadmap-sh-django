import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// https://vite.dev/config/
export default defineConfig({
    plugins: [react(), tailwindcss()],
    resolve: {
        // "@/components/ui/button" のように、src からの道のりで import できるようにする（shadcn/ui が使う）
        alias: { "@": path.resolve(import.meta.dirname, "./src") },
    },
});
