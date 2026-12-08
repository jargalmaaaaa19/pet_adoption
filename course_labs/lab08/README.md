# Лаборатори 8 — Dockerfile ба Compose

`Dockerfile` нь `app/catalog/index.html`, `demoPetListings.js`, `petFilters.js`-г Nginx static web server-т оруулж image үүсгэнэ.

```bash
docker --version
docker build -t pet-adoption:1.0 .
docker run --rm -p 3000:80 pet-adoption:1.0
```

`http://localhost:3000`-д демо харагдана. `docker logs <container-id>`-аар лог харна. Мөн Compose:

```bash
docker compose up --build
```

`app/catalog/index.html`-д жижиг өөрчлөлт хийж дахин build хийгээд, Nginx base layer кэшнээс ашиглагдаж зөвхөн статик файлын copy шинэчлэгдэж байгааг ажиглана. Апп нь энэ demo хувилбарт серверийн өгөгдлийн сан ашиглахгүй.

## Ажиллуулсан нотолгоо

[Lab runtime evidence](../../.github/workflows/lab-evidence.yml) workflow-ийн `lab08-09-runtime-evidence` artifact дотор `lab08/app.png`, `lab08/build-cache.png`, build-ийн эх гаралт байна.

### Каталог ба build cache

[app.png](evidence/app.png) · [build-cache.png](evidence/build-cache.png) · [rebuild.txt](evidence/rebuild.txt)

[Runtime run №6](https://github.com/jargalmaaaaa19/pet_adoption/actions/runs/47960966120) · commit `3413c5d`
