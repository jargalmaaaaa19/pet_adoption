# Лаборатори 9: Гадаад сан ба алдааны боловсруулалт

`lab9` нь Flask ашигласан амьтны зарлалын жижиг JSON API юм. Зар SQLite өгөгдлийн санд хадгалагдаж, CRUD үйлчилгээ нь оролтыг шалгаж, алдаатай өгөгдлийн үед гүйлгээг буцаана.

## Орчныг бэлтгэх

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Хөгжүүлэлтийн хэрэгслүүд шаардлагатай бол:

```bash
python -m pip install -r requirements-dev.txt
```

## Ажиллуулах

```bash
python -m lab9
```

Сервер `http://127.0.0.1:5000` хаягт ажиллана. `FLASK_DEBUG=1` тохиргоог зөвхөн хөгжүүлэлтийн үед хэрэглэнэ. SQLite сан `lab9/instance/pets.sqlite3`, алдааны лог `lab9/instance/logs/pet_adoption.log` файлд үүснэ. Эдгээр файлыг Git-д оруулахгүй.

## API жишээ

```http
POST /api/pets
Content-Type: application/json

{"name":"Банхар","species":"Нохой","age":2}
```

- `GET /api/pets` — бүх зарлал
- `GET /api/pets/1` — ID-аар зарлал авах
- `POST /api/pets` — зарлал үүсгэх
- `PUT` эсвэл `PATCH /api/pets/1` — зарлал шинэчлэх
- `DELETE /api/pets/1` — зарлал устгах

API алдаанууд `error`, `status_code`, `details` талбартай JSON буцаана. Веб хүсэлтэд 400, 404, 500 алдааг Монгол хэлээр тайлбарласан хуудсууд харагдана. Дотоод серверийн дэлгэрэнгүйг хэрэглэгчид ил гаргахгүй; серверийн алдааг өдөр тутмын эргэлттэй лог файлд хадгална.

## Exception-ууд

- `AppError` нь алдааны үндсэн анги бөгөөд хэрэглэгчид үзүүлэх мессеж, HTTP төлөв, нэмэлт мэдээлэл агуулна.
- `ValidationError` буруу талбар, нэр, төрөл, нас болон JSON өгөгдөлд HTTP 400 буцаана.
- `NotFoundError` байхгүй амьтны зарлал дээр HTTP 404 буцаана.
- `DatabaseError` хадгалалтын асуудлыг нуун, ойлгомжтой мессежээр HTTP 500 буцаана. Бичих үйлдэл бүтэлгүйтвэл SQLite гүйлгээг буцаана.

Flask суулгалт ба алдаа боловсруулагчийн бүртгэлийн үндсийг [Flask-ийн албан ёсны заавар](https://flask.palletsprojects.com/en/stable/errorhandling/) дагана.
