# ==============================================================================
# TenderForge Frontend - Production Multi-Stage Dockerfile
# ==============================================================================
# Build context: workspace root (docker-compose sets context: .)
# The frontend source lives under frontend/ relative to that context.

# Stage 1: Node build
FROM node:22-alpine AS builder

WORKDIR /app

# Copy package manifests first so dependency install is cached independently
# from source changes.
COPY frontend/package.json frontend/package-lock.json ./

# Reproducible install — fails if package-lock.json is out of sync
RUN npm ci --prefer-offline

# Copy the rest of the frontend source
COPY frontend/ ./

# Produce the production bundle under /app/dist
RUN npm run build

# Stage 2: Nginx runtime — only the compiled artefacts are copied in
FROM nginx:1.27-alpine AS runtime

# Copy compiled assets from the build stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Nginx configuration is kept under docker/ at the workspace root
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
