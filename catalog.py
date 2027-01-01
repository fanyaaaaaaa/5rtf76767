from dataclasses import dataclass


@dataclass(frozen=True)
class Brand:
    slug: str
    name: str
    variants: tuple[tuple[str, int], ...]  # (цвет, цена ₽)


BRANDS: tuple[Brand, ...] = (
    Brand("chapman", "Chapman", (
        ("Red", 195), ("Blue", 195), ("Gold", 200), ("Green", 200), ("Brown", 205),
    )),
    Brand("marlboro", "Marlboro", (
        ("Red", 245), ("Gold", 245), ("Blue", 250), ("Silver", 250), ("White", 255),
    )),
    Brand("parliament", "Parliament", (
        ("Red", 275), ("Blue", 275), ("Aqua Blue", 280), ("Silver Blue", 280), ("Night Blue", 285),
    )),
    Brand("winston", "Winston", (
        ("Red", 215), ("Blue", 215), ("Silver", 220), ("White", 220), ("Classic", 225),
    )),
    Brand("kent", "Kent", (
        ("Red", 235), ("Blue", 235), ("Silver", 240), ("White", 240), ("Black", 245),
    )),
    Brand("camel", "Camel", (
        ("Yellow", 225), ("Blue", 225), ("Red", 230), ("Silver", 230), ("Black", 235),
    )),
    Brand("pm", "Philip Morris", (
        ("Red", 205), ("Blue", 205), ("Gold", 210), ("Silver", 210), ("White", 215),
    )),
    Brand("ld", "LD", (
        ("Red", 155), ("Blue", 155), ("Silver", 160), ("Gold", 160), ("White", 165),
    )),
    Brand("rothmans", "Rothmans", (
        ("Red", 210), ("Blue", 210), ("Silver", 215), ("Gold", 215), ("White", 220),
    )),
    Brand("chesterfield", "Chesterfield", (
        ("Red", 185), ("Blue", 185), ("Silver", 190), ("Gold", 190), ("Original", 195),
    )),
    Brand("bond", "Bond Street", (
        ("Red", 170), ("Blue", 170), ("Silver", 175), ("Gold", 175), ("White", 180),
    )),
    Brand("dunhill", "Dunhill", (
        ("Red", 295), ("Blue", 295), ("Silver", 300), ("Gold", 300), ("White", 305),
    )),
    Brand("vogue", "Vogue", (
        ("Blue", 255), ("Lilas", 260), ("Menthe", 260),
    )),
    Brand("glamour", "Glamour", (
        ("Blue", 205), ("Pink", 210), ("Violet", 210),
    )),
)

_BY_SLUG = {b.slug: b for b in BRANDS}


def get_brand(slug: str) -> Brand | None:
    return _BY_SLUG.get(slug)


def product_id(slug: str, index: int) -> str:
    return f"{slug}:{index}"


def parse_product(pid: str) -> tuple[Brand, int, str, int] | None:
    if ":" not in pid:
        return None
    slug, _, rest = pid.partition(":")
    if not rest.isdigit():
        return None
    idx = int(rest)
    brand = get_brand(slug)
    if brand is None or idx < 0 or idx >= len(brand.variants):
        return None
    color, price = brand.variants[idx]
    return brand, idx, color, price


def product_title(pid: str) -> str:
    parsed = parse_product(pid)
    if not parsed:
        return pid
    brand, _, color, _ = parsed
    return f"{brand.name} {color}"
