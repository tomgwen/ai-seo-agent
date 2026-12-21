import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // 固定用 5173：後端的 CORS 只允許這個網址，port 跑掉就會被擋
  server: { port: 5173, strictPort: true },
})
