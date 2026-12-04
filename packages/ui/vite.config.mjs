import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

function readConfigTemplate(section) {
    return JSON.parse(
        readFileSync(new URL(`../../config/${section}.config.default.json`, import.meta.url), 'utf8')
    );
}

// https://vitejs.dev/config/
export default defineConfig({
    plugins: [react()],
    define: {
        APP_VERSION: JSON.stringify(process.env.npm_package_version),
        DEFAULT_AEMET_ENCLOSURE_CONFIG: readConfigTemplate('aemet_enclosure'),
        DEFAULT_TUM_ENCLOSURE_CONFIG: readConfigTemplate('tum_enclosure'),
        DEFAULT_HELIOS_CONFIG: readConfigTemplate('helios'),
        DEFAULT_UPLOAD_CONFIG: readConfigTemplate('upload'),
    },
    build: {
        chunkSizeWarningLimit: 1024,
    },
});
