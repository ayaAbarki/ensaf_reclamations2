import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// En développement, Vite redirige /api vers Flask : le navigateur ne voit
// qu'une seule origine (localhost:5173), donc pas besoin de CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:5000',
    },
  },
})
