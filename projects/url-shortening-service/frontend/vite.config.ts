import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// https://vite.dev/config/
// 本編の画面（5173）と同時に動かせるよう、ポートは package.json の dev で 5174 にしている
export default defineConfig({
    plugins: [react()],
});
