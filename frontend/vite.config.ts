import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // /api で始まるリクエストを、Django（8000）へ取り次ぐ（OAuth で使う）。
    // ブラウザから見ると、画面も API も同じ住所（localhost:5173）になる
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
