import json
import os
import uuid
from datetime import datetime, timezone

import main as game


ORDERS_FILE = "cosmetic_orders.json"
PENDING_PRICE_FILE = "cosmetic_pending_price.json"

COSMETIC_ITEMS = [
    {
        "id": "tsurikawa",
        "name": "Цурикава",
        "price": 300,
        "description": (
            "Небольшой аксессуар — кольцо на ремешке, которое можно подвесить "
            "снаружи под бампером на буксировочной петле или разместить в салоне."
        ),
    },
    {
        "id": "raptor",
        "name": "Покрытие «Раптор»",
        "price": 500,
        "description": (
            "Защитное полиуретановое покрытие с матовой шероховатой поверхностью. "
            "Можно выбрать любой цвет."
        ),
    },
    {
        "id": "angel_eyes",
        "name": "Ангельские глазки",
        "price": 500,
        "description": (
            "Круглые светодиодные кольца внутри фар, создающие мягкое свечение."
        ),
    },
]

AEROGRAPHY = {
    "id": "custom_aerography",
    "name": "Кастомная аэрография",
    "minimum_price": 1000,
    "description": (
        "Индивидуальная аэрография: от небольшой картинки до масштабного "
        "проекта. Дизайн и стоимость согласуются с администрацией."
    ),
}

# Временный ввод цены до создания заявки.
PENDING_PRICE = {}

# Очередь сообщений, которые vk_bot.py должен отправить в личные сообщения.
OUTGOING_MESSAGES = []


def _load_pending_price():
    if not os.path.exists(PENDING_PRICE_FILE):
        return {}
    try:
        with open(PENDING_PRICE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            return {}
        return {int(key): value for key, value in data.items()}
    except (OSError, json.JSONDecodeError, ValueError):
        return {}


def _save_pending_price():
    temp_file = PENDING_PRICE_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(
            {str(key): value for key, value in PENDING_PRICE.items()},
            file,
            ensure_ascii=False,
            indent=4,
        )
    os.replace(temp_file, PENDING_PRICE_FILE)


PENDING_PRICE.update(_load_pending_price())


def _load_orders():
    if not os.path.exists(ORDERS_FILE):
        return {}
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_orders(orders):
    temp_file = ORDERS_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(orders, file, ensure_ascii=False, indent=4)
    os.replace(temp_file, ORDERS_FILE)


def _queue_message(vk_user_id, message):
    """Ставит в очередь личное сообщение игроку или администратору."""
    OUTGOING_MESSAGES.append({
        "user_id": int(vk_user_id),
        "message": str(message),
    })


def _queue_conversation_message(peer_id, message):
    """Ставит в очередь объявление в беседу, где была оформлена покупка."""
    if peer_id is None:
        return
    OUTGOING_MESSAGES.append({
        "peer_id": int(peer_id),
        "message": str(message),
    })


def pop_outgoing_messages():
    """Возвращает и очищает очередь личных сообщений для отправки через VK."""
    messages = list(OUTGOING_MESSAGES)
    OUTGOING_MESSAGES.clear()
    return messages


def shop_menu():
    lines = ["МАГАЗИН КОСМЕТИКИ", ""]
    for index, item in enumerate(COSMETIC_ITEMS, start=1):
        lines.append(f"{index}. {item['name']} — {item['price']} $")
        lines.append(item["description"])
        lines.append("")
    lines.append("4. Кастомная аэрография — от 1000 $")
    lines.append(AEROGRAPHY["description"])
    lines.append("")
    lines.append("Чтобы купить обычный предмет, просто отправьте его номер: 1, 2 или 3.")
    lines.append(
        "Для аэрографии выберите пункт 4, затем введите согласованную с администрацией цену."
    )
    lines.append("")
    lines.append("Вы можете сразу отправить следующий номер. Чтобы выйти из магазина, напишите «назад».")
    return "\n".join(lines)


def buy_fixed_item(vk_user_id, player, number, save_callback, peer_id=None):
    try:
        index = int(number) - 1
    except (TypeError, ValueError):
        return "Укажите номер предмета от 1 до 4."

    if index == 3:
        PENDING_PRICE[int(vk_user_id)] = player["id"]
        _save_pending_price()
        return (
            "КАСТОМНАЯ АЭРОГРАФИЯ\n\n"
            "Обсудите стоимость с администрацией, затем введите согласованную цену.\n"
            "Минимальная стоимость — 1000 $.\n\n"
            "Отправьте только сумму числом."
        )

    if index < 0 or index >= len(COSMETIC_ITEMS):
        return "Предмета с таким номером нет. Открой «магазин», чтобы увидеть каталог."

    item = COSMETIC_ITEMS[index]
    owned = player.setdefault("cosmetics", {})
    if item["id"] in owned:
        return f"У вас уже есть предмет «{item['name']}»."

    price = item["price"]
    balance = int(player.get("money", 0))
    if balance < price:
        return (
            f"Недостаточно денег. «{item['name']}» стоит {price} $.\n"
            f"Ваш баланс: {balance} $."
        )

    player["money"] = balance - price
    owned[item["id"]] = {
        "name": item["name"],
        "quantity": 1,
        "price": price,
        "purchased_at": datetime.now(timezone.utc).isoformat(),
    }
    save_callback(player)

    _queue_conversation_message(
        peer_id,
        (
            "ПОКУПКА КОСМЕТИКИ!\n\n"
            f"Игрок: {player.get('name', 'Без имени')}\n"
            f"Предмет: {item['name']}\n"
            f"Стоимость: {price} $\n\n"
            "Покупка успешно совершена!"
        ),
    )

    return (
        "ПОКУПКА УСПЕШНА!\n\n"
        f"Предмет: {item['name']}\n"
        f"Стоимость: {price} $\n"
        f"Остаток денег: {player['money']} $\n\n"
        "Предмет добавлен в раздел косметики инвентаря. Характеристики не изменяются."
    )


def process_price_input(vk_user_id, text, player, save_callback, admins, peer_id=None):
    """Обрабатывает цену аэрографии, если игрок находится на шаге её ввода."""
    user_id = int(vk_user_id)
    expected_player_id = PENDING_PRICE.get(user_id)
    if expected_player_id is None:
        return None

    if player is None or player.get("id") != expected_player_id:
        PENDING_PRICE.pop(user_id, None)
        _save_pending_price()
        return "Активный персонаж изменился. Открой магазин и начни покупку аэрографии заново."

    value = str(text).strip()
    if value.lower() in ("отмена", "отменить"):
        PENDING_PRICE.pop(user_id, None)
        _save_pending_price()
        return "Покупка аэрографии отменена. Деньги не списаны."

    try:
        price = int(value)
    except ValueError:
        return "Введите согласованную сумму целым числом или напишите «отмена»."

    if price < AEROGRAPHY["minimum_price"]:
        return "Минимальная стоимость аэрографии — 1000 $. Введите другую сумму или напишите «отмена»."

    if price > 1_000_000:
        return "Максимальная сумма заявки — 1 000 000 $. Введите другую сумму или напишите «отмена»."

    if player.get("money", 0) < price:
        return (
            f"У вас недостаточно денег для этой покупки. Цена: {price} $; "
            f"ваш баланс: {player.get('money', 0)} $. Деньги пока не списывались."
        )

    try:
        admin_ids = sorted({int(admin_id) for admin_id in admins if int(admin_id) > 0})
    except (TypeError, ValueError):
        admin_ids = []

    if not admin_ids:
        return "Сейчас не удалось определить администрацию. Заявка не создана, деньги не списаны."

    orders = _load_orders()
    order_id = uuid.uuid4().hex[:8].upper()
    order = {
        "id": order_id,
        "status": "pending",
        "vk_user_id": user_id,
        "player_id": player["id"],
        "player_name": player.get("name", "Без имени"),
        "price": price,
        "peer_id": int(peer_id) if peer_id is not None and int(peer_id) != user_id else None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "reviewed_by": None,
        "reviewed_at": None,
    }
    orders[order_id] = order
    _save_orders(orders)
    PENDING_PRICE.pop(user_id, None)
    _save_pending_price()

    notice = (
        "ЗАЯВКА НА КАСТОМНУЮ АЭРОГРАФИЮ\n\n"
        f"Номер заявки: {order_id}\n"
        f"Игрок: {order['player_name']}\n"
        f"VK ID игрока: {user_id}\n"
        f"Персонаж ID: {player['id']}\n"
        f"Предложенная цена: {price} $\n\n"
        f"Подтвердить: да {order_id}\n"
        f"Отклонить: нет {order_id}\n"
        "Также можно ответить просто «да» или «нет», если заявка ожидает решения только одна."
    )
    for admin_id in admin_ids:
        _queue_message(admin_id, notice)

    save_callback(player)
    return (
        "ЗАЯВКА ОТПРАВЛЕНА АДМИНИСТРАЦИИ\n\n"
        f"Номер заявки: {order_id}\n"
        f"Предложенная цена: {price} $\n\n"
        "Деньги пока не списаны. Покупка состоится только после подтверждения администрацией."
    )


def pending_orders_text():
    orders = _load_orders()
    pending = [order for order in orders.values() if order.get("status") == "pending"]
    if not pending:
        return "Ожидающих заявок на аэрографию нет."
    lines = ["ОЖИДАЮЩИЕ ЗАЯВКИ НА АЭРОГРАФИЮ", ""]
    for order in pending:
        lines.append(
            f"№ {order['id']} — {order.get('player_name', 'Без имени')}, "
            f"{order.get('price', 0)} $"
        )
    lines.append("")
    lines.append("Ответь: да НОМЕР или нет НОМЕР.")
    return "\n".join(lines)


def process_admin_reply(vk_admin_id, text, is_admin_callback, save_callback):
    """Подтверждает или отклоняет заявку. Вызывать только в личных сообщениях."""
    if not is_admin_callback(vk_admin_id):
        return None

    command = str(text).strip().lower()
    if command in ("заявки аэрография", "аэрография заявки"):
        return pending_orders_text()

    parts = command.split()
    if not parts or parts[0] not in ("да", "нет"):
        return None

    orders = _load_orders()
    pending = [order for order in orders.values() if order.get("status") == "pending"]

    if len(parts) >= 2:
        order_id = parts[1].upper()
        order = orders.get(order_id)
        if order is None or order.get("status") != "pending":
            return "Ожидающая заявка с таким номером не найдена."
    else:
        if len(pending) == 0:
            return None
        if len(pending) > 1:
            return "Ожидающих заявок несколько. Укажите номер: да НОМЕР или нет НОМЕР."
        order = pending[0]
        order_id = order["id"]

    if parts[0] == "нет":
        order["status"] = "rejected"
        order["reviewed_by"] = int(vk_admin_id)
        order["reviewed_at"] = datetime.now(timezone.utc).isoformat()
        _save_orders(orders)
        _queue_message(
            order["vk_user_id"],
            (
                "ЗАЯВКА НА АЭРОГРАФИЮ ОТКЛОНЕНА\n\n"
                f"Номер заявки: {order_id}\n"
                "Покупка отменена. Деньги не списаны."
            ),
        )
        return f"Заявка {order_id} отклонена. Игрок уведомлён, деньги не списывались."

    player = game.PLAYERS.get(order.get("player_id"))
    if player is None:
        return "Персонаж из этой заявки не найден. Заявка оставлена ожидающей решения."

    cosmetics = player.setdefault("cosmetics", {})
    if AEROGRAPHY["id"] in cosmetics:
        order["status"] = "approved"
        order["reviewed_by"] = int(vk_admin_id)
        order["reviewed_at"] = datetime.now(timezone.utc).isoformat()
        _save_orders(orders)
        return f"У персонажа уже есть аэрография. Заявка {order_id} закрыта без повторного списания."

    price = int(order.get("price", 0))
    balance = int(player.get("money", 0))
    if balance < price:
        order["status"] = "failed_insufficient_funds"
        order["reviewed_by"] = int(vk_admin_id)
        order["reviewed_at"] = datetime.now(timezone.utc).isoformat()
        _save_orders(orders)
        _queue_message(
            order["vk_user_id"],
            (
                "ПОКУПКА АЭРОГРАФИИ НЕ СОСТОЯЛАСЬ\n\n"
                f"Заявка: {order_id}\n"
                f"На момент подтверждения на балансе недостаточно средств: нужно {price} $.\n"
                "Деньги не списаны, предмет не добавлен."
            ),
        )
        return f"Заявка {order_id}: у игрока недостаточно денег. Покупка не выполнена."

    player["money"] = balance - price
    cosmetics[AEROGRAPHY["id"]] = {
        "name": AEROGRAPHY["name"],
        "quantity": 1,
        "price": price,
        "purchased_at": datetime.now(timezone.utc).isoformat(),
        "order_id": order_id,
    }
    save_callback(player)

    order["status"] = "approved"
    order["reviewed_by"] = int(vk_admin_id)
    order["reviewed_at"] = datetime.now(timezone.utc).isoformat()
    _save_orders(orders)

    _queue_message(
        order["vk_user_id"],
        (
            "ПОКУПКА АЭРОГРАФИИ ПОДТВЕРЖДЕНА!\n\n"
            f"Заявка: {order_id}\n"
            f"Стоимость: {price} $\n"
            f"Остаток денег: {player['money']} $\n\n"
            "Кастомная аэрография добавлена в твою косметику."
        ),
    )

    _queue_conversation_message(
        order.get("peer_id"),
        (
            "ПОКУПКА КОСМЕТИКИ!\n\n"
            f"Игрок: {player.get('name', order.get('player_name', 'Без имени'))}\n"
            f"Предмет: {AEROGRAPHY['name']}\n"
            f"Стоимость: {price} $\n\n"
            "Покупка успешно совершена!"
        ),
    )
    return (
        f"Заявка {order_id} подтверждена. С персонажа {player.get('name', 'Без имени')} "
        f"списано {price} $. Игрок уведомлён."
    )


def cosmetics_inventory_text(player, start_number=1):
    cosmetics = player.get("cosmetics", {})
    owned_items = []
    for item in COSMETIC_ITEMS:
        stored = cosmetics.get(item["id"])
        if stored:
            owned_items.append((item["id"], stored, item["price"]))
    stored_aerography = cosmetics.get(AEROGRAPHY["id"])
    if stored_aerography:
        owned_items.append((AEROGRAPHY["id"], stored_aerography, AEROGRAPHY["minimum_price"]))

    if not owned_items:
        return "КОСМЕТИКА\n\nПока нет косметических предметов."

    lines = ["КОСМЕТИКА", ""]
    for number, (item_id, stored, default_price) in enumerate(owned_items, start=start_number):
        name = stored.get("name", "Косметический предмет")
        quantity = int(stored.get("quantity", 1))
        original_price = int(stored.get("price", default_price))
        sale_price = original_price // 2
        lines.append(f"{number}. {name} ×{quantity}")
        lines.append(f"  Цена продажи за 1 шт.: {sale_price} $")

    lines.append("")
    lines.append("Чтобы установить предмет, напишите: установить косметику НОМЕР")
    lines.append("Чтобы снять предмет: снять косметику НОМЕР")
    lines.append("Продажа приносит 50% от стоимости покупки.")
    return "\n".join(lines).rstrip()

def sell_cosmetic_item(player, number, save_callback, start_number=1):
    """Продаёт одну единицу косметики за 50% её фактической цены покупки."""
    try:
        item_number = int(str(number).strip())
    except (TypeError, ValueError):
        return "Укажите номер предмета. Например: продать 1"

    cosmetics = player.setdefault("cosmetics", {})
    owned_items = []
    for item in COSMETIC_ITEMS:
        stored = cosmetics.get(item["id"])
        if stored:
            owned_items.append((item["id"], stored, item["price"]))
    stored_aerography = cosmetics.get(AEROGRAPHY["id"])
    if stored_aerography:
        owned_items.append((AEROGRAPHY["id"], stored_aerography, AEROGRAPHY["minimum_price"]))

    relative_number = item_number - int(start_number) + 1
    if relative_number < 1 or relative_number > len(owned_items):
        return "Косметического предмета с таким номером нет. Напишите «инвентарь», чтобы увидеть список."

    item_id, stored, default_price = owned_items[relative_number - 1]
    quantity = int(stored.get("quantity", 1))
    if quantity < 1:
        cosmetics.pop(item_id, None)
        return "Этого косметического предмета больше нет в инвентаре."

    original_price = int(stored.get("price", default_price))
    sale_price = original_price // 2
    player["money"] = int(player.get("money", 0)) + sale_price

    if quantity <= 1:
        cosmetics.pop(item_id, None)
    else:
        stored["quantity"] = quantity - 1

    save_callback(player)
    return (
        "КОСМЕТИЧЕСКИЙ ПРЕДМЕТ ПРОДАН!\n\n"
        f"Предмет: {stored.get('name', 'Косметический предмет')}\n"
        f"Получено: +{sale_price} $\n"
        f"Остаток: {player['money']} $"
    )

def equip_cosmetic_vk(player, item_number, car_number=None):
    """Устанавливает косметику на выбранную машину."""
    try:
        item_index = int(str(item_number).strip()) - 1
    except (TypeError, ValueError):
        return "Укажите номер предмета. Например: установить косметику 1"

    cosmetics = player.setdefault("cosmetics", {})
    owned_items = []
    for item in COSMETIC_ITEMS:
        if item["id"] in cosmetics:
            owned_items.append(item)
    if AEROGRAPHY["id"] in cosmetics:
        owned_items.append(AEROGRAPHY)

    if item_index < 0 or item_index >= len(owned_items):
        return "Косметического предмета с таким номером нет."

    item = owned_items[item_index]
    
    cars = player.get("cars", [])
    if car_number is None:
        car_index = player.get("active_car")
    else:
        try:
            car_index = int(str(car_number).strip()) - 1
        except (TypeError, ValueError):
            return "Укажите корректный номер машины."

    if not isinstance(car_index, int) or not (0 <= car_index < len(cars)):
        return "Сначала выберите активную машину или укажите её номер."

    car = cars[car_index]
    equipped = car.setdefault("equipped_cosmetics", [])
    
    if item["id"] in equipped:
        return "Этот предмет уже установлен на выбранную машину."

    equipped.append(item["id"])
    
    import main as game
    game.save_player(player)

    return (
        "КОСМЕТИКА УСТАНОВЛЕНА!\n\n"
        f"Машина: {car['name']}\n"
        f"Установлено: {item['name']}\n\n"
        "Теперь этот элемент красуется на вашем автомобиле!"
    )


def unequip_cosmetic_vk(player, item_number, car_number=None):
    """Снимает косметику с выбранной машины."""
    try:
        item_index = int(str(item_number).strip()) - 1
    except (TypeError, ValueError):
        return "Укажите номер предмета. Например: снять косметику 1"

    cars = player.get("cars", [])
    if car_number is None:
        car_index = player.get("active_car")
    else:
        try:
            car_index = int(str(car_number).strip()) - 1
        except (TypeError, ValueError):
            return "Укажите корректный номер машины."

    if not isinstance(car_index, int) or not (0 <= car_index < len(cars)):
        return "Сначала выберите активную машину или укажите её номер."

    car = cars[car_index]
    equipped = car.get("equipped_cosmetics", [])
    
    if item_index < 0 or item_index >= len(equipped):
        return "На этой машине нет такого предмета."

    item_id = equipped.pop(item_index)

    import main as game
    game.save_player(player)

    return (
        "КОСМЕТИКА СНЯТА!\n\n"
        f"Машина: {car['name']}\n"
        "Предмет возвращён в инвентарь."
    )