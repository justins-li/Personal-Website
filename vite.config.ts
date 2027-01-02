import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  // Relative, so the built site works both at a domain's root and under /Personal-Website/ on GitHub Pages.
  base: './',
  plugins: [react()],
})
