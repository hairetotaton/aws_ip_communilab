# CommuniLab Admin Dashboard Dockerfile
FROM nginx:alpine

# 관리자 페이지 복사
COPY index.html /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/nginx.conf

# 포트 노출
EXPOSE 80

# Nginx 시작
CMD ["nginx", "-g", "daemon off;"]