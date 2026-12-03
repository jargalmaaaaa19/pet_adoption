FROM nginx:stable-alpine

COPY lab4/index.html /usr/share/nginx/html/index.html
COPY lab4/demoPetListings.js /usr/share/nginx/html/demoPetListings.js
COPY lab4/petFilters.js /usr/share/nginx/html/petFilters.js

EXPOSE 80
