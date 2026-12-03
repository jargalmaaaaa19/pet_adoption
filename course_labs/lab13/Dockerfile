FROM node:24-alpine

WORKDIR /app
COPY app/catalog/index.html app/catalog/demoPetListings.js app/catalog/petFilters.js app/catalog/petListingPrice.js app/catalog/
COPY course_labs/lab13/server.mjs course_labs/lab13/server.mjs
USER node
EXPOSE 8080
CMD ["node", "course_labs/lab13/server.mjs"]
