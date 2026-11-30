import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Le proxy évite d'écrire l'URL complète de l'API dans le code et supprime
// les soucis de CORS en développement : /api/... -> Django :8000
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      // Photos de profil et autres fichiers servis par Django (MEDIA_URL).
      '/media': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
