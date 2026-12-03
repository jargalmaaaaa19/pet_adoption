FROM nginx:stable-alpine

COPY app/catalog/demoPetListings.js /usr/share/nginx/html/demoPetListings.js
COPY app/catalog/petFilters.js /usr/share/nginx/html/petFilters.js
COPY app/catalog/petListingPrice.js /usr/share/nginx/html/petListingPrice.js
COPY app/catalog/index.html /usr/share/nginx/html/index.html

EXPOSE 80
