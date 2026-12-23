import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  // Relative paths work both at <user>.github.io/skulpturer/ and on a custom domain
  base: './',
  plugins: [react()],
})
