# Build one standalone Next.js workspace app per image.
FROM node:22-alpine AS dependencies
RUN apk add --no-cache libc6-compat
WORKDIR /workspace
COPY package.json package-lock.json ./
COPY frontend/apps/captive/package.json frontend/apps/captive/package.json
COPY frontend/apps/customer/package.json frontend/apps/customer/package.json
COPY frontend/apps/isp-admin/package.json frontend/apps/isp-admin/package.json
COPY frontend/apps/public/package.json frontend/apps/public/package.json
COPY frontend/apps/superadmin/package.json frontend/apps/superadmin/package.json
COPY frontend/packages/ui/package.json frontend/packages/ui/package.json
RUN npm ci --no-audit --no-fund --prefer-offline --maxsockets=1 --fetch-retries=10 --fetch-retry-mintimeout=20000 --fetch-retry-maxtimeout=120000 --fetch-timeout=600000

FROM dependencies AS builder
WORKDIR /workspace
COPY . .
ARG APP
ARG APP_PORT
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_ENVIRONMENT=local
ENV NEXT_TELEMETRY_DISABLED=1 \
    NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} \
    NEXT_PUBLIC_ENVIRONMENT=${NEXT_PUBLIC_ENVIRONMENT}
RUN npm run build --workspace @nou/${APP} -- --webpack

FROM node:22-alpine AS runtime
RUN apk add --no-cache libc6-compat
ARG APP
WORKDIR /app
ENV NODE_ENV=production \
    HOSTNAME=0.0.0.0 \
    NEXT_TELEMETRY_DISABLED=1
ARG APP_PORT
ENV PORT=${APP_PORT}
COPY --from=builder --chown=node:node /workspace/frontend/apps/${APP}/.next/standalone/ ./
COPY --from=builder --chown=node:node /workspace/frontend/apps/${APP}/.next/static ./frontend/apps/${APP}/.next/static
COPY --from=builder --chown=node:node /workspace/frontend/apps/${APP}/public ./frontend/apps/${APP}/public
USER node
EXPOSE ${APP_PORT}
CMD ["node", "frontend/apps/${APP}/server.js"]
