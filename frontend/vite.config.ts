import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // API の CORS が許可している番号。使用中でも別の番号にせず、起動を失敗させる
    port: 5173,
    strictPort: true,
  },
})
