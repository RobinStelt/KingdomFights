# ---------------------------------------------------------------------------
# Age of Kingdoms - Container
#
# Zwei Stufen, damit das fertige Image nur das enthaelt, was der Server
# ausliefert: build.js bundelt index.html + src/*.js und kopiert assets/
# (rund 80 MB Sprites) nach public/. Die Quellen selbst muessen zur Laufzeit
# nicht mit -- deshalb wandert nur public/ in die zweite Stufe.
# ---------------------------------------------------------------------------
FROM node:20-alpine AS builder
WORKDIR /app

# Erst die Manifeste, damit der npm-Layer nur bei Dependency-Aenderungen faellt.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY index.html build.js ./
COPY src/ ./src/
COPY assets/ ./assets/
# build/webp/ haelt die WebP-Zwillinge der Sprites; sind sie da, schickt
# build.js die (rund ein Drittel der PNG-Groesse), sonst die PNGs. Der Ordner
# muss existieren -- notfalls "mkdir build/webp", dann gehen die PNGs raus.
COPY build/ ./build/
RUN node build.js

# ---------------------------------------------------------------------------
FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production PORT=8130

COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/public ./public
COPY package.json ./
COPY server/ ./server/

USER node
EXPOSE 8130

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD wget -qO- "http://127.0.0.1:${PORT}/" >/dev/null || exit 1

CMD ["node", "server/server.js"]
