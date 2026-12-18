import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
const BACKEND_TARGET = 'http://127.0.0.1:8100'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    proxy: {
      '/equipment': BACKEND_TARGET,
      '/alarms': BACKEND_TARGET,
      '/sensor-data': BACKEND_TARGET,
      '/lots': BACKEND_TARGET,
      '/maintenance': BACKEND_TARGET,
      '/agent': BACKEND_TARGET,
      '/health': BACKEND_TARGET,
    },
  },
})