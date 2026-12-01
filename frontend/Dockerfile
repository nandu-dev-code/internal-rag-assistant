FROM node:20-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html

ENV PORT=80
ENV BACKEND_URL=http://backend:8000

RUN rm -f /etc/nginx/conf.d/default.conf && \
    mkdir -p /etc/nginx/templates && \
    printf 'server {\n\
    listen ${PORT};\n\
    client_max_body_size 30M;\n\
    location / {\n\
        root /usr/share/nginx/html;\n\
        index index.html index.htm;\n\
        try_files $uri $uri/ /index.html;\n\
    }\n\
    location /api {\n\
        proxy_pass ${BACKEND_URL};\n\
        proxy_ssl_server_name on;\n\
        proxy_set_header Host $proxy_host;\n\
        proxy_set_header X-Real-IP $remote_addr;\n\
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n\
        proxy_set_header X-Forwarded-Proto $scheme;\n\
    }\n\
}\n' > /etc/nginx/templates/default.conf.template

EXPOSE 80

CMD ["/bin/sh", "-c", "if [ -n \"$BACKEND_HOSTPORT\" ]; then export BACKEND_URL=\"http://${BACKEND_HOSTPORT}\"; fi; exec /docker-entrypoint.sh nginx -g 'daemon off;'"]
