FROM nginx:stable-alpine

COPY lab4/demoPetListings.js /usr/share/nginx/html/demoPetListings.js
COPY lab4/petFilters.js /usr/share/nginx/html/petFilters.js
COPY lab4/petListingPrice.js /usr/share/nginx/html/petListingPrice.js
COPY lab4/index.html /usr/share/nginx/html/index.html

EXPOSE 80
