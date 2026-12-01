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
    resolver ${DNS_RESOLVER} valid=30s ipv6=off;\n\
    location / {\n\
        root /usr/share/nginx/html;\n\
        index index.html index.htm;\n\
        try_files $uri $uri/ /index.html;\n\
    }\n\
    location /api {\n\
        set $backend_upstream "${BACKEND_URL}";\n\
        proxy_pass $backend_upstream;\n\
        proxy_ssl_server_name on;\n\
        proxy_set_header Host $proxy_host;\n\
        proxy_set_header X-Real-IP $remote_addr;\n\
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n\
        proxy_set_header X-Forwarded-Proto $scheme;\n\
    }\n\
}\n' > /etc/nginx/templates/default.conf.template

EXPOSE 80

CMD ["/bin/sh", "-c", "export DNS_RESOLVER=$(awk '/^nameserver [0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+/{print $2}' /etc/resolv.conf | tr '\\n' ' '); if [ -z \"$DNS_RESOLVER\" ]; then export DNS_RESOLVER='8.8.8.8 1.1.1.1'; fi; if [ -n \"$BACKEND_HOSTPORT\" ] && [ \"$BACKEND_URL\" = \"http://backend:8000\" ]; then export BACKEND_URL=\"http://${BACKEND_HOSTPORT}\"; fi; exec /docker-entrypoint.sh nginx -g 'daemon off;'"]
