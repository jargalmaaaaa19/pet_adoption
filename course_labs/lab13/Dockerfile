FROM node:24-alpine

WORKDIR /app
COPY lab4/index.html lab4/demoPetListings.js lab4/petFilters.js lab4/petListingPrice.js lab4/
COPY course_labs/lab13/server.mjs course_labs/lab13/server.mjs
USER node
EXPOSE 8080
CMD ["node", "course_labs/lab13/server.mjs"]
