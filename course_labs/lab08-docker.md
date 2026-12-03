# Лаборатори 8 — Dockerfile ба Compose

`Dockerfile` нь `lab4/index.html`, `demoPetListings.js`, `petFilters.js`-г Nginx static web server-т оруулж image үүсгэнэ.

```bash
docker --version
docker build -t pet-adoption:1.0 .
docker run --rm -p 3000:80 pet-adoption:1.0
```

`http://localhost:3000`-д демо харагдана. `docker logs <container-id>`-аар лог харна. Мөн Compose:

```bash
docker compose up --build
```

`lab4/index.html`-д жижиг өөрчлөлт хийж дахин build хийгээд, Nginx base layer кэшнээс ашиглагдаж зөвхөн статик файлын copy шинэчлэгдэж байгааг ажиглана. Апп нь энэ demo хувилбарт серверийн өгөгдлийн сан ашиглахгүй.
