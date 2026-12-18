from datetime import datetime, timezone
from random import Random


LOCATIONS = (
    "Баянзүрх", "Баянгол", "Сүхбаатар", "Хан-Уул", "Чингэлтэй",
    "Сонгинохайрхан", "Дархан", "Эрдэнэт", "Зуунмод",
)
NAMES = {
    "dog": ("Тайга", "Хасар", "Бамбар", "Очир", "Салхи", "Хурд",
            "Хүслэн", "Дөлгөөн", "Тэмүүжин", "Найр", "Тэнгэр", "Шонхор"),
    "cat": ("Сувд", "Зулаа", "Номин", "Эгшиг", "Марал", "Од",
            "Сарнай", "Амин", "Торго", "Сувдан", "Бяцхан", "Халиун"),
}
BREEDS = {
    "dog": ("Холимог", "Голден ретривер", "Монгол банхар", "Лабрадор", "Хаски"),
    "cat": ("Холимог", "Богино үст", "Урт үст", "Табби", "Шар муур"),
}
PHOTOS = {
    "dog": ("boroo.jpg", "sondor.jpg", "bombii.jpg", "aztai.jpg"),
    "cat": ("tsaskhan.jpg", "misheel.jpg", "namuun.jpg", "suuder.jpg"),
}
PHOTO_FILENAMES = frozenset(filename for photos in PHOTOS.values() for filename in photos)
DESCRIPTIONS = {
    "adopt": ("Гэрийн орчинд дассан, шинэ эзэн хайж байгаа.",
              "Тоглох дуртай, хүмүүстэй амархан дасдаг."),
    "lost": ("Гэрийнхээ ойролцоо хамгийн сүүлд харагдсан.",
             "Гадуур салхилж явахдаа эзнээсээ төөрсөн."),
    "found": ("Ойр орчмоос олж, түр асарч байгаа.",
              "Олдсон амьтны эзнийг хайж байгаа."),
}


def demo_listings(now):
    random = Random(224)
    entries = [
        (species, name, location)
        for species, names in NAMES.items()
        for name in names
        for location in LOCATIONS
    ]
    random.shuffle(entries)
    kinds = ("adopt", "adopt", "lost", "found")
    for index, (species, name, location) in enumerate(entries):
        kind = kinds[index % len(kinds)]
        breed = random.choice(BREEDS[species])
        age = random.choice((None, 1, 2, 3, 4, 5, 6, 7, 8, 10))
        if kind == "adopt" and age is None:
            age = 1
        created_at = now - index * 3600
        event_date = ""
        if kind in ("lost", "found"):
            event_date = datetime.fromtimestamp(created_at, timezone.utc).date().isoformat()
        description = random.choice(DESCRIPTIONS[kind])
        photo = random.choice(PHOTOS[species])
        yield (name, kind, species, breed, age, location, event_date, description, photo, created_at)
