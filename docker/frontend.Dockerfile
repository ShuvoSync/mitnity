# The website (Next.js). docker-compose.yml uses "dev", the live server uses "live".
# It needs frontend/ and design/, so build it from the main folder.
FROM docker.io/library/node:24-bookworm-slim AS base
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app/frontend

# For your own computer: shows changes in frontend/src at once
FROM base AS dev
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY design /app/design/
COPY frontend ./
EXPOSE 3000
CMD ["npm", "run", "dev"]

FROM dev AS build
RUN npm run build

# For the live server: only the finished website, and not as root
FROM base AS live
ENV NODE_ENV=production HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/frontend/.next/standalone ./
COPY --from=build --chown=node:node /app/frontend/.next/static ./.next/static
COPY --from=build --chown=node:node /app/frontend/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
