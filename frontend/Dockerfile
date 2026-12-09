FROM ubuntu:latest
LABEL authors="liping"

ENTRYPOINT ["top", "-b"]


# Stage 1: Build React application
FROM node:22.23.3-bookworm-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./

RUN npm ci

COPY . .

RUN npm run build


# Stage 2: Serve production assets
FROM nginx:stable-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
