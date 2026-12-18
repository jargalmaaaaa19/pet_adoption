FROM python:3.12-alpine
WORKDIR /app
RUN addgroup -S pet && adduser -S pet -G pet && mkdir /data && chown pet:pet /data
COPY backend/ ./backend/
COPY frontend/ ./frontend/
ENV PET_HOST=0.0.0.0 PET_DB=/data/pet-adoption.sqlite PYTHONDONTWRITEBYTECODE=1
USER pet
EXPOSE 3000
CMD ["python", "-m", "backend.server"]
