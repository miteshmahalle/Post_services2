# Stage 1: React build
FROM node:22-alpine AS build

WORKDIR /app

COPY package*.json ./

RUN npm ci

COPY . .

ARG REACT_APP_API_URL=/api
ENV REACT_APP_API_URL=${REACT_APP_API_URL}

RUN npm run build


# Stage 2: Lightweight Node runtime
FROM node:22-alpine AS runtime

WORKDIR /app

ENV NODE_ENV=production

RUN npm install -g serve \
    && chown -R node:node /app

COPY --from=build --chown=node:node /app/build ./build

USER node

EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]