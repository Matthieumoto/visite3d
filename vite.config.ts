import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// base: './' => le build fonctionne à la racine, dans un sous-domaine
// ou dans un sous-dossier du serveur (ex. https://site.fr/visite3d/) sans rien changer.
export default defineConfig({
  base: './',
  plugins: [react()],
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts', 'scripts/**/*.test.mjs'],
    coverage: { provider: 'v8', include: ['src/layout/**', 'src/three/walk/**', 'src/three/render/**'], reporter: ['text-summary', 'text'] },
  },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      output: {
        manualChunks: (id: string) => (id.includes('node_modules/three') ? 'three' : undefined),
      },
    },
  },
});
