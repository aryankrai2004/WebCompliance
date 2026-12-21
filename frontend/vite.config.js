import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
function extractHostname(rawUrl) {
    if (!rawUrl || !rawUrl.trim())
        return null;
    try {
        return new URL(rawUrl.trim()).hostname.toLowerCase();
    }
    catch {
        return null;
    }
}
export default defineConfig(({ mode }) => {
    const rootEnv = loadEnv(mode, '..', '');
    const frontendEnv = loadEnv(mode, '.', '');
    const env = { ...rootEnv, ...frontendEnv };
    const allowedHosts = new Set(['localhost', '127.0.0.1']);
    const frontendHost = extractHostname(env.FRONTEND_URL);
    if (frontendHost)
        allowedHosts.add(frontendHost);
    for (const item of (env.VITE_ALLOWED_HOSTS || '').split(',')) {
        const cleaned = item.trim().toLowerCase();
        if (cleaned)
            allowedHosts.add(cleaned);
    }
    for (const origin of (env.CORS_ALLOWED_ORIGINS || env.CORS_ORIGINS || '').split(',')) {
        const host = extractHostname(origin);
        if (host)
            allowedHosts.add(host);
    }
    if ((env.ALLOW_DYNAMIC_NGROK_ORIGINS || '').toLowerCase() === 'true') {
        allowedHosts.add('.ngrok-free.dev');
        allowedHosts.add('.ngrok-free.app');
        allowedHosts.add('.ngrok.io');
        allowedHosts.add('.ngrok.app');
    }
    const backendTarget = env.VITE_BACKEND_PROXY_TARGET || 'http://127.0.0.1:8000';
    return {
        plugins: [react()],
        server: {
            host: env.VITE_DEV_HOST || '0.0.0.0',
            port: 5173,
            cors: false,
            allowedHosts: Array.from(allowedHosts),
            proxy: {
                '/api': {
                    target: backendTarget,
                    changeOrigin: true,
                    xfwd: true,
                },
            },
        },
    };
});
