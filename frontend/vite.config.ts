import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': 'http://127.0.0.1:8030' } },
  build: {
    chunkSizeWarningLimit: 800,
    rollupOptions: {
      // Постоянные имена файлов: в репозитории не копятся старые сборки
      output: { entryFileNames: 'assets/app.js', chunkFileNames: 'assets/[name].js', assetFileNames: 'assets/app[extname]' },
    },
  },
})
