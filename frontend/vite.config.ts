import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // API の CORS が許可している番号。使用中でも別の番号にせず、起動を失敗させる
    port: 5173,
    strictPort: true,
  },
})
