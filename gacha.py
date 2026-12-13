import random
from datetime import datetime, timedelta, timezone

# Москва круглый год использует UTC+3. Фиксированный часовой пояс
# работает и на Windows без установки дополнительной базы часовых поясов.
MSK = timezone(timedelta(hours=3), "MSK")

RARITY_CHANCES = {
    "Обычный": 40,
    "Необычный": 25,
    "Редкий": 18,
    "Эпический": 12,
    "Легендарный": 5,
}

DUPLICATE_COMPENSATION = {
    "Обычный": {"money": 100, "reputation": 5},
    "Необычный": {"money": 200, "reputation": 10},
    "Редкий": {"money": 350, "reputation": 20},
    "Эпический": {"money": 500, "reputation": 35},
    "Легендарный": {"money": 800, "reputation": 60},
}

ITEMS = [
    {"id": "air_freshener", "name": "Ароматизатор «Ёлочка»", "rarity": "Обычный", "stat": "speed", "bonus": 1},
    {"id": "dice_keychain", "name": "Брелок «Кубики» на зеркало заднего вида", "rarity": "Обычный", "stat": "speed", "bonus": 2},
    {"id": "head_massager", "name": "Массажер под голову", "rarity": "Обычный", "stat": "handling", "bonus": 1},
    {"id": "dashboard_dog", "name": "Собачка на приборную панель", "rarity": "Обычный", "stat": "handling", "bonus": 2},
    {"id": "bimbo_steering_cover", "name": "Пуховая бимбо-оплетка на руль", "rarity": "Необычный", "stat": "handling", "bonus": 3},
    {"id": "dashboard_icons", "name": "Иконки на приборную панель", "rarity": "Необычный", "stat": "durability", "bonus": 10},
    {"id": "full_tint", "name": "Тонировка в ноль всех стекол", "rarity": "Редкий", "stat": "speed", "bonus": 4},
    {"id": "rose_gear_shift", "name": "Рычаг переключения передач с розочкой в эпоксидке", "rarity": "Редкий", "stat": "handling", "bonus": 4},
    {"id": "doll_tow_hitch", "name": "Голова куклы на фаркоп", "rarity": "Редкий", "stat": "durability", "bonus": 20},
    {"id": "underbody_neon", "name": "Неоновая подсветка для днища", "rarity": "Эпический", "stat": "speed", "bonus": 5, "random_color": True},
    {"id": "officials_badge", "name": "Корочка госслужб под лобовое стекло", "rarity": "Эпический", "stat": "handling", "bonus": 5},
    {"id": "fsb_plate_mount", "name": "Крепеж для номеров с надписью «ФСБ»", "rarity": "Эпический", "stat": "durability", "bonus": 40},
    {"id": "sqwoz_aux", "name": "AUX от SqwozBab", "rarity": "Легендарный", "stat": "speed", "bonus": 3},
    {"id": "sticker_sela_dala", "name": "Наклейка «Села - дала»", "rarity": "Легендарный", "stat": "durability", "bonus": 30},
    {"id": "wd40", "name": "Баллончик WD-40", "rarity": "Легендарный", "stat": "durability", "bonus": 50},
]

NEON_COLORS = ["красный", "синий", "зелёный", "фиолетовый", "розовый", "голубой", "оранжевый"]


def _next_reset_text(now):
    next_midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return next_midnight.strftime("%d.%m.%Y %H:%M МСК")


def spin_gacha(player, save_callback):
    now = datetime.now(MSK)
    today = now.date().isoformat()
    if player.get("last_gacha_date") == today:
        return (
            "Сегодня Вы уже использовали бесплатную попытку.\n"
            f"Следующая попытка будет доступна: {_next_reset_text(now)}"
        )

    rarity_names = list(RARITY_CHANCES)
    rarity_weights = list(RARITY_CHANCES.values())
    rarity = random.choices(rarity_names, weights=rarity_weights, k=1)[0]
    pool = [item for item in ITEMS if item["rarity"] == rarity]
    item = random.choice(pool)

    inventory = player.setdefault("inventory", {})
    player["last_gacha_date"] = today

    if item["id"] in inventory:
        compensation = DUPLICATE_COMPENSATION[rarity]
        player["money"] = player.get("money", 0) + compensation["money"]
        player["reputation"] = player.get("reputation", 0) + compensation["reputation"]
        save_callback(player)
        return (
            "РУЛЕТКА — ПОВТОРНЫЙ ПРЕДМЕТ\n\n"
            f"Выпал предмет: {item['name']}\n"
            f"Редкость: {rarity}\n\n"
            "Предмет уже есть в инвентаре, поэтому Вам начислена компенсация:\n"
            f"Деньги: +{compensation['money']}\n"
            f"Репутация: +{compensation['reputation']}\n\n"
            f"Баланс: {player['money']} $\n"
            f"Репутация: {player['reputation']}"
        )

    stored = {"quantity": 1}
    if item.get("random_color"):
        stored["color"] = random.choice(NEON_COLORS)
    inventory[item["id"]] = stored
    save_callback(player)

    bonus_text = {
        "speed": "скорость",
        "handling": "управляемость",
        "durability": "прочность",
    }[item["stat"]]
    color_line = f"\nЦвет подсветки: {stored['color']}" if "color" in stored else ""
    return (
        "РУЛЕТКА — НОВЫЙ ПРЕДМЕТ!\n\n"
        f"Предмет: {item['name']}\n"
        f"Редкость: {rarity}\n"
        f"Бонус: +{item['bonus']} к характеристике «{bonus_text}»"
        f"{color_line}\n\n"
        f"Следующая бесплатная попытка: {_next_reset_text(now)}"
    )


def inventory_menu(player):
    inventory = player.get("inventory", {})
    owned_items = [
        (item, inventory.get(item["id"]))
        for item in ITEMS
        if inventory.get(item["id"])
    ]
    if not owned_items:
        return (
            "ИНВЕНТАРЬ\n\n"
            "Пока пусто. Бесплатная рулетка доступна раз в день — напишите «рулетка»."
        )

    stat_names = {
        "speed": "скорость",
        "handling": "управляемость",
        "durability": "прочность",
    }
    result = "ИНВЕНТАРЬ\n\n"
    for number, (item, stored) in enumerate(owned_items, start=1):
        quantity = stored.get("quantity", 1) if isinstance(stored, dict) else 1
        stat_name = stat_names.get(item["stat"], item["stat"])
        sale_price = DUPLICATE_COMPENSATION[item["rarity"]]["money"] // 2
        result += f"{number}. {item['name']} ×{quantity}\n"
        result += f"  Редкость: {item['rarity']}\n"
        result += f"  Бонус: +{item['bonus']} ({stat_name})\n"
        result += f"  Цена продажи за 1 шт.: {sale_price} $\n"
        if isinstance(stored, dict) and stored.get("color"):
            result += f"  Цвет: {stored['color']}\n"
        result += "\n"

    result += (
        "Чтобы продать один предмет, напишите: продать НОМЕР\n"
        "Продажа приносит 50% денежной компенсации за дубликат."
    )
    return result.rstrip()


def sell_inventory_item(player, number, save_callback):
    """Продаёт одну единицу предмета из инвентаря за половину компенсации дубликата."""
    try:
        item_number = int(str(number).strip())
    except (TypeError, ValueError):
        return "Укажите номер предмета. Например: продать 1"

    inventory = player.setdefault("inventory", {})
    owned_items = [
        item for item in ITEMS
        if inventory.get(item["id"])
    ]
    if item_number < 1 or item_number > len(owned_items):
        return "Предмета с таким номером нет в инвентаре. Напишите «инвентарь», чтобы увидеть список."

    item = owned_items[item_number - 1]
    stored = inventory.get(item["id"])
    quantity = stored.get("quantity", 1) if isinstance(stored, dict) else 1
    if quantity < 1:
        inventory.pop(item["id"], None)
        return "Этого предмета больше нет в инвентаре."

    sale_price = DUPLICATE_COMPENSATION[item["rarity"]]["money"] // 2
    player["money"] = int(player.get("money", 0)) + sale_price

    if quantity <= 1:
        inventory.pop(item["id"], None)
    else:
        stored["quantity"] = quantity - 1

    save_callback(player)
    return (
        "ПРЕДМЕТ ПРОДАН!\n\n"
        f"Предмет: {item['name']}\n"
        f"Получено: +{sale_price} $\n"
        f"Остаток: {player['money']} $"
    )
