import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'));

function readConfigTemplate(section) {
    return JSON.parse(
        readFileSync(new URL(`../../config/${section}.config.default.json`, import.meta.url), 'utf8')
    );
}

export default defineConfig({
    plugins: [react(), tailwindcss()],
    clearScreen: false,
    server: {
        port: 3000,
        strictPort: true,
        watch: {
            ignored: ['**/src-tauri/**'],
        },
    },
    define: {
        APP_VERSION: JSON.stringify(version),
        DEFAULT_AEMET_ENCLOSURE_CONFIG: readConfigTemplate('aemet_enclosure'),
        DEFAULT_TUM_ENCLOSURE_CONFIG: readConfigTemplate('tum_enclosure'),
        DEFAULT_HELIOS_CONFIG: readConfigTemplate('helios'),
        DEFAULT_UPLOAD_CONFIG: readConfigTemplate('upload'),
    },
    build: {
        // Match the desktop WebView versions supported by Tailwind CSS.
        target: ['chrome111', 'safari16.4'],
        minify: !process.env.TAURI_ENV_DEBUG,
        sourcemap: !!process.env.TAURI_ENV_DEBUG,
        chunkSizeWarningLimit: 1024,
    },
});
