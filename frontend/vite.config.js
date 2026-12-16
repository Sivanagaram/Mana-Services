import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Where the local FastAPI backend runs (dev only). Default port 8010 (8000 is often used by other apps).
// To use another port:
//   PowerShell:  $env:MANA_BACKEND_URL = "http://127.0.0.1:8020"; npm run dev
const backend = process.env.MANA_BACKEND_URL || 'http://127.0.0.1:8010'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': backend,
      '/uploads': backend,
    },
  },
})
