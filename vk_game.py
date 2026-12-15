
import json
import os
import uuid

import main as game
import races
import gangs
import cosmetics
import teams

VK_USERS_FILE = "vk_users.json"
VK_USERS = {}
PENDING_CREATION = {}
PENDING_TEAM_JOIN = {}  
MENU_STATE = {}
FAQ_URL = "https://vk.ru/@needforformula-gaid-po-botu-i-to"
CASTES = {"1": "Сальхов", "2": "Аксель"}
GANGS = {
    "1": "Полуживая торпеда",
    "2": "Свистящий ремень ГРМ",
    "3": "Отъебнувшая граната"
}


#          СОХРАНЕНИЕ VK-ПОЛЬЗОВАТЕЛЕЙ
def load_vk_users():
    global VK_USERS
    if os.path.exists(VK_USERS_FILE):
        try:
            with open(VK_USERS_FILE, "r", encoding="utf-8") as file:
                VK_USERS = json.load(file)
        except (json.JSONDecodeError, OSError):
            VK_USERS = {}
    else:
        VK_USERS = {}

    # Старые аккаунты могли содержать несколько персонажей.
    # Оставляем привязку только к активному персонажу (или первому),
    # не удаляя сами игровые записи и их данные.
    changed = False
    for account in VK_USERS.values():
        if not isinstance(account, dict):
            continue
        character_ids = account.get("characters", [])
        if not isinstance(character_ids, list):
            character_ids = []

        active_id = account.get("active_character")
        if active_id not in character_ids:
            active_id = character_ids[0] if character_ids else None

        normalized_ids = [active_id] if active_id else []
        if account.get("characters") != normalized_ids:
            account["characters"] = normalized_ids
            changed = True
        if account.get("active_character") != active_id:
            account["active_character"] = active_id
            changed = True

    if changed:
        save_vk_users()


def save_vk_users():
    with open(VK_USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(VK_USERS, file, ensure_ascii=False, indent=4)


def get_vk_account(vk_user_id):
    user_id = str(vk_user_id)
    if user_id not in VK_USERS:
        VK_USERS[user_id] = {"characters": [], "active_character": None}
        save_vk_users()
    return VK_USERS[user_id]


#          ПОЛУЧЕНИЕ ПЕРСОНАЖЕЙ
def get_user_characters(vk_user_id):
    account = get_vk_account(vk_user_id)
    characters = []
    for character_id in account["characters"]:
        player = game.PLAYERS.get(character_id)
        if player:
            characters.append(player)
    return characters


def get_active_character(vk_user_id):
    account = get_vk_account(vk_user_id)
    character_id = account.get("active_character")
    if not character_id:
        return None
    return game.PLAYERS.get(character_id)


#          СОЗДАНИЕ ПЕРСОНАЖА
def create_character(vk_user_id, name, caste):
    # За одним VK ID может быть закреплён только один персонаж.
    account = get_vk_account(vk_user_id)
    existing_characters = get_user_characters(vk_user_id)
    if existing_characters:
        return None

    player = {
        "id": uuid.uuid4().hex,
        "name": name,
        "caste": caste,
        "reputation": 0,
        "inventory": {},
        "last_gacha_date": None,
        "level": 1,
        "exp": 0,
        "hp": 100,
        "money": 800,
        "strength": 1,
        "agility": 1,
        "stamina": 1,
        "cars": [],
        "active_car": None,
        "active_race_id": None,
    }
    game.save_player(player)
    account["characters"] = [player["id"]]
    account["active_character"] = player["id"]
    save_vk_users()
    return player


#          СПИСОК ПЕРСОНАЖЕЙ
def characters_menu(vk_user_id, peer_id=None):
    all_players = list(game.PLAYERS.values()) if isinstance(game.PLAYERS, dict) else []
    
    if not all_players:
        return "В игре пока нет созданных персонажей."

    result = "ВСЕ ПЕРСОНАЖИ В ИГРЕ\n\n"
    for index, p in enumerate(all_players, start=1):
        marker = " [ВАШ]" if p.get("id") == get_vk_account(vk_user_id).get("active_character") else ""
        result += (
            f"{index}. {p.get('name', 'Без имени')}{marker}\n"
            f"Лига: {p.get('caste', 'Сальхов')}\n"
            f"Уровень: {p.get('level', 1)}\n\n"
        )
        
    result += "Правило: один игрок может иметь только одного активного персонажа."
    return result


#          ПРОФИЛЬ
def profile_menu(vk_user_id):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа.\nНапишите «создать», чтобы начать игру."

    caste = player.get("caste", "Сальхов")
    if caste == "Сальхов":
        import teams
        team = teams.get_player_team(player["id"])
        organization_line = (
            f"Команда: {team.get('name', 'Без названия')}\n"
            if team else "Не состоит в команде\n"
        )
    else:
        gang = gangs.get_player_gang(player["id"])
        organization_line = (
            f"Банда: {gang.get('name', 'Без названия')}\n"
            if gang else "Не состоит в банде\n"
        )

    active_car = player.get("active_car")
    if (isinstance(active_car, int) and not isinstance(active_car, bool)
            and 0 <= active_car < len(player["cars"])):
        active_car_name = player["cars"][active_car]["name"]
    else:
        active_car_name = "Нет"

    return (
        "ПРОФИЛЬ\n"
        f"Имя: {player['name']}\n"
        f"Лига: {caste}\n"
        f"{organization_line}"
        f"Уровень: {player['level']}\n"
        f"Опыт: {player['exp']} / 400\n"
        f"Деньги: {player['money']}\n"
        f"Репутация: {player.get('reputation', 0)}\n\n"
        f"Гараж: {len(player['cars'])} машин\n"
        f"Активная машина: {active_car_name}\n\n"
        "1. Инвентарь\n"
        "2. Экипировка\n"
        "0. Назад"
    )


#             ГАРАЖ VK
def garage_menu(vk_user_id):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа. Напишите «создать»."

    cars = player.get("cars", [])
    if not cars:
        return "ГАРАЖ\n\nУ вас пока нет машин.\nЗагляните в автосалон, чтобы купить автомобиль."

    result = "ГАРАЖ\n"
    for index, car in enumerate(cars, start=1):
        active = " [АКТИВНАЯ]" if player.get("active_car") == index - 1 else ""
        stats = game.get_effective_car_stats(car)
        condition = ""
        if stats["durability"] <= 0:
            condition = " [СЛОМАНА]"
        elif stats["durability"] < 10:
            condition = " [НУЖЕН РЕМОНТ]"
        equipped_count = len(car.get("equipped_items", [])) if isinstance(car.get("equipped_items", []), list) else 0
        equipped_cosmetics = car.get("equipped_cosmetics", [])
        cosmetics_str = ""
        if equipped_cosmetics:
            cosmetics_str = "\nКосметика: " + ", ".join(
                [item["name"] for item in cosmetics.COSMETIC_ITEMS if item["id"] in equipped_cosmetics] + 
                ([cosmetics.AEROGRAPHY["name"]] if cosmetics.AEROGRAPHY["id"] in equipped_cosmetics else [])
            )
        result += (f"{index}. {car['name']}{active}{condition}{cosmetics_str}\n"
                   f"Уровень: {car['level']}\n"
                   f"Опыт: {car['exp']} / 400\n"
                   f"Скорость: {stats['speed']}/13\n"
                   f"Управляемость: {stats['handling']}/13\n"
                   f"Прочность: {stats['durability']}/200\n"
                   f"Установлено предметов: {equipped_count}\n\n")
        

    return result + (
        "Чтобы выбрать машину, напишите: выбрать машину 1\n"
        "Чтобы посмотреть оборудование: экипировка 1\n"
        "Чтобы продать машину, напишите: продать машину 1"
    )

#             АВТОСАЛОН VK
def car_shop_menu(vk_user_id):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа. Напишите «создать»."

    available_cars = game.get_cars_for_caste(player.get("caste", "Сальхов"))
    result = f"АВТОСАЛОН — {player.get('caste', 'Сальхов')}\n\n"

    for index, car in enumerate(available_cars, start=1):
        result += (f"{index}. {car['name']}\n"
                   f"Цена: {car['price']} $\n"
                   f"Скорость: {car['speed']}/13\n"
                   f"Управляемость: {car['handling']}/13\n"
                   f"Прочность: {car['durability']}/200\n\n")

    return result + (f"Ваши деньги: {player['money']} $\n\n"
                     "Чтобы купить машину, напишите:\nкупить машину 1")


#          ПОКУПКА МАШИНЫ VK
def buy_car_vk(vk_user_id, number):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа."

    try:
        index = int(number) - 1
    except ValueError:
        return "Укажите номер машины. Например: купить машину 1"

    available_cars = game.get_cars_for_caste(player.get("caste", "Сальхов"))
    if index < 0 or index >= len(available_cars):
        return "Машины с таким номером нет."

    selected_car = available_cars[index]
    if any(car["name"] == selected_car["name"] for car in player["cars"]):
        return "У вас уже есть такая машина!"

    if player["money"] < selected_car["price"]:
        return "Недостаточно денег!"

    player["money"] -= selected_car["price"]
    new_car = selected_car.copy()
    new_car["car_id"] = uuid.uuid4().hex
    new_car["equipped_items"] = []
    new_car["level"] = 1
    new_car["exp"] = 0
    player["cars"].append(new_car)

    if player["active_car"] is None:
        player["active_car"] = len(player["cars"]) - 1

    game.save_player(player)

    return ("ПОКУПКА УСПЕШНА!\n\n"
            f"Вы приобрели: {new_car['name']}\n"
            f"Цена: {new_car['price']} $\n"
            f"Остаток денег: {player['money']} $\n\n"
            "Машина добавлена в ваш гараж!")


#          РЕМОНТ VK
def repair_menu_vk(vk_user_id, amount=None):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа. Сначала выберите персонажа."

    cars = player.get("cars", [])
    active_index = player.get("active_car")

    if (
        not isinstance(active_index, int)
        or isinstance(active_index, bool)
        or not (0 <= active_index < len(cars))
    ):
        return "Сначала приобретите автомобиль и выберите его активным."

    car = cars[active_index]
    stats = game.get_effective_car_stats(car)
    durability = stats["durability"]
    missing = 200 - durability

    if missing <= 0:
        return f"Машина {car['name']} полностью исправна. Прочность: 200/200. Ремонт не требуется."

    active_race_id = player.get("active_race_id")
    waiting_race = None
    race_list = None

    if active_race_id:
        race_list = races.load_races()
        active_race = races.find_race(race_list, active_race_id)

        if active_race and active_race.get("status") == "running":
            return "Нельзя ремонтировать машину во время гонки. Дождитесь её завершения."

        if active_race and active_race.get("status") == "waiting":
            waiting_race = active_race

    repair_costs = {
        1: 7,
        10: 60,
        30: 175,
        50: 255
    }

    if amount is None:
        result = (
            "РЕМОНТ АКТИВНОЙ МАШИНЫ\n\n"
            f"Машина: {car['name']}\n"
            f"Прочность: {durability}/200\n"
            f"Доступно восстановить: {missing}\n"
            f"Ваши деньги: {player.get('money', 0)} $\n\n"
            "Доступные варианты ремонта:\n"
        )

        for points, cost in repair_costs.items():
            if points <= missing:
                result += f"+{points} прочности — {cost} $\n"

        return result + "\nМожно также указать любое количество от 1 до 100."

    try:
        points = int(str(amount).strip())
    except (TypeError, ValueError):
        return "Укажите целое число от 1 до 100. Например: ремонт 30"

    if points < 1 or points > 100:
        return "Можно восстановить от 1 до 100 единиц прочности за один ремонт."

    if points > missing:
        return (
            f"Нельзя восстановить +{points}: у машины осталось место "
            f"только для +{missing}. Напишите «ремонт», чтобы увидеть варианты."
        )

    cost = repair_costs.get(points, points * 7)

    if player.get("money", 0) < cost:
        return (
            f"Недостаточно денег. Ремонт на +{points} прочности "
            f"стоит {cost} $. У вас {player.get('money', 0)} $."
        )

    player["money"] -= cost
    equipment_bonus = game.get_car_equipment_bonuses(car)["durability"]
    base_limit = max(0, 200 - equipment_bonus)
    car["durability"] = min(base_limit, car.get("durability", 100) + points)
    new_durability = game.get_effective_car_stats(car)["durability"]

    if waiting_race is not None:
        race_participant = next(
            (
                p for p in waiting_race.get("participants", [])
                if p.get("player_id") == player["id"]
            ),
            None
        )

        if race_participant is not None:
            race_car = race_participant.setdefault("car", {})
            # Обновляем гоночную копию только если ремонтируется именно та машина,
            # на которой персонаж записан в ожидающую гонку.
            if race_car.get("car_id") == car.get("car_id"):
                race_car["durability"] = new_durability
                race_car["_base_durability"] = car["durability"]
                race_car["_last_effective_durability"] = new_durability
                races.save_races(race_list)

    game.save_player(player)

    return (
        "РЕМОНТ ВЫПОЛНЕН!\n\n"
        f"Машина: {car['name']}\n"
        f"Восстановлено: +{points} прочности\n"
        f"Новая прочность: {new_durability}/200\n"
        f"Стоимость: {cost} $\n"
        f"Остаток денег: {player['money']} $"
    )


#          ЭКИПИРОВКА АВТОМОБИЛЕЙ VK
def _car_equipment_locked(player):
    """Не разрешает менять экипировку, пока машина записана в ожидающую/идущую гонку."""
    race_id = player.get("active_race_id")
    if not race_id:
        return False
    race_list = races.load_races()
    active_race = races.find_race(race_list, race_id)
    return bool(active_race and active_race.get("status") in ("waiting", "running"))


def equipment_menu_vk(vk_user_id, car_number=None):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа."
    cars = player.get("cars", [])
    if not cars:
        return "У вас пока нет машин. Сначала приобретите автомобиль."

    if car_number is None:
        index = player.get("active_car")
        if not isinstance(index, int) or isinstance(index, bool) or not (0 <= index < len(cars)):
            return "Сначала выберите активную машину или напишите «экипировка 1»."
    else:
        try:
            index = int(car_number) - 1
        except (TypeError, ValueError):
            return "Укажите номер машины. Например: экипировка 1"
        if index < 0 or index >= len(cars):
            return "Машины с таким номером нет."

    import gacha
    car = cars[index]
    catalog = {item["id"]: item for item in gacha.ITEMS}
    equipped = car.get("equipped_items", [])
    if not isinstance(equipped, list):
        equipped = []
    bonuses = game.get_effective_car_stats(car)
    result = (
        f"ЭКИПИРОВКА — {car['name']}\n"
        f"Характеристики с бонусами: скорость {bonuses['speed']}/13, "
        f"управляемость {bonuses['handling']}/13, прочность {bonuses['durability']}/200\n\n"
        "УСТАНОВЛЕНО НА МАШИНЕ:\n"
    )
    if equipped:
        item_numbers = {item["id"]: number for number, item in enumerate(gacha.ITEMS, start=1)}
        for entry in equipped:
            item = catalog.get(entry.get("item_id")) if isinstance(entry, dict) else None
            if not item:
                continue
            item_number = item_numbers.get(item["id"], "?")
            color = f"; цвет: {entry['color']}" if entry.get("color") else ""
            result += f"• {item_number}. {item['name']}{color}\n"
    else:
        result += "Пока ничего не установлено.\n"

    result += "\nПРЕДМЕТЫ В ИНВЕНТАРЕ:\n"
    inventory = player.get("inventory", {})
    available = []
    for number, item in enumerate(gacha.ITEMS, start=1):
        stored = inventory.get(item["id"])
        if not stored:
            continue
        quantity = stored.get("quantity", 1) if isinstance(stored, dict) else 1
        color = stored.get("color") if isinstance(stored, dict) else None
        color_text = f"; цвет: {color}" if color else ""
        available.append((number, item, quantity, color_text))
        result += f"{number}. {item['name']} ×{quantity}{color_text}\n"
    if not available:
        result += "Нет предметов для установки. Получите их в ежедневной гаче.\n"

    result += (
        "\nКОМАНДЫ:\n"
        "установить НОМЕР_ПРЕДМЕТА\n"
        "снять НОМЕР_ПРЕДМЕТА\n\n"
        "Номер предмета — число перед его названием в списке выше. "
        "Предмет остаётся на выбранной машине, даже если вы смените активный автомобиль."
    )
    if _car_equipment_locked(player):
        result += "\n\nИзменять экипировку нельзя, пока вы участвуете в ожидающей или текущей гонке."
    return result


def equip_car_item_vk(vk_user_id, item_number, car_number=None):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа."
    if _car_equipment_locked(player):
        return "Нельзя менять экипировку, пока вы участвуете в ожидающей или текущей гонке."
    cars = player.get("cars", [])
    if car_number is None:
        car_index = player.get("active_car")
        if not isinstance(car_index, int) or isinstance(car_index, bool) or not (0 <= car_index < len(cars)):
            return "Сначала выберите активную машину."
    else:
        try:
            car_index = int(car_number) - 1
        except (TypeError, ValueError):
            return "Укажите корректный номер машины."
        if not (0 <= car_index < len(cars)):
            return "Машины с таким номером нет."
    try:
        item_index = int(item_number) - 1
    except (TypeError, ValueError):
        return "Формат команды: установить предмет НОМЕР_ПРЕДМЕТА"
    import gacha
    if not (0 <= item_index < len(gacha.ITEMS)):
        return "Предмета с таким номером нет. Посмотрите список командой «экипировка»."
    item = gacha.ITEMS[item_index]
    inventory = player.setdefault("inventory", {})
    stored = inventory.get(item["id"])
    if not stored:
        return "Этого предмета нет в вашем инвентаре."
    car = cars[car_index]
    stats_before = game.get_effective_car_stats(car)
    equipped = car.setdefault("equipped_items", [])
    if any(isinstance(entry, dict) and entry.get("item_id") == item["id"] for entry in equipped):
        return "Этот предмет уже установлен на выбранную машину."
    quantity = stored.get("quantity", 1) if isinstance(stored, dict) else 1
    if quantity <= 1:
        inventory.pop(item["id"], None)
    else:
        stored["quantity"] = quantity - 1
    entry = {"item_id": item["id"]}
    if isinstance(stored, dict) and stored.get("color"):
        entry["color"] = stored["color"]
    if item.get("stat") == "durability":
        already_applied = game.get_car_equipment_bonuses(car)["durability"]
        current_base = max(0, min(200, int(car.get("durability", 100))))
        entry["durability_bonus_applied"] = min(
            int(item.get("bonus", 0)),
            max(0, 200 - current_base - already_applied),
        )
    equipped.append(entry)
    game.save_player(player)
    stats = game.get_effective_car_stats(car)
    bonus_name = {"speed": "скорости", "handling": "управляемости", "durability": "прочности"}[item["stat"]]
    stat_limit = 200 if item["stat"] == "durability" else 13
    actual_bonus = max(0, stats[item["stat"]] - stats_before[item["stat"]])
    color_line = f"\nЦвет: {entry['color']}" if entry.get("color") else ""
    return (
        "ПРЕДМЕТ УСТАНОВЛЕН!\n\n"
        f"Машина: {car['name']}\n"
        f"Предмет: {item['name']}{color_line}\n"
        f"Бонус предмета: +{item['bonus']} к {bonus_name}.\n"
        f"Фактически добавлено с учётом ограничения {stat_limit}: +{actual_bonus}.\n\n"
        f"Текущие характеристики: скорость {stats['speed']}/13, "
        f"управляемость {stats['handling']}/13, прочность {stats['durability']}/200.\n"
        "Предмет закреплён за этой машиной."
    )


def unequip_car_item_vk(vk_user_id, item_number, car_number=None):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа."
    if _car_equipment_locked(player):
        return "Нельзя менять экипировку, пока вы участвуете в ожидающей или текущей гонке."
    cars = player.get("cars", [])
    if car_number is None:
        car_index = player.get("active_car")
        if not isinstance(car_index, int) or isinstance(car_index, bool) or not (0 <= car_index < len(cars)):
            return "Сначала выберите активную машину."
    else:
        try:
            car_index = int(car_number) - 1
        except (TypeError, ValueError):
            return "Укажите корректный номер машины."
        if not (0 <= car_index < len(cars)):
            return "Машины с таким номером нет."
    try:
        item_index = int(item_number) - 1
    except (TypeError, ValueError):
        return "Формат команды: снять предмет НОМЕР_ПРЕДМЕТА"
    import gacha
    if not (0 <= item_index < len(gacha.ITEMS)):
        return "Предмета с таким номером нет."
    item = gacha.ITEMS[item_index]
    car = cars[car_index]
    equipped = car.setdefault("equipped_items", [])
    entry_index = next((i for i, entry in enumerate(equipped) if isinstance(entry, dict) and entry.get("item_id") == item["id"]), None)
    if entry_index is None:
        return "Этот предмет не установлен на выбранной машине."
    entry = equipped.pop(entry_index)
    inventory = player.setdefault("inventory", {})
    stored = inventory.get(item["id"])
    if not isinstance(stored, dict):
        stored = {"quantity": 0}
        inventory[item["id"]] = stored
    stored["quantity"] = stored.get("quantity", 1) + 1
    if entry.get("color"):
        stored["color"] = entry["color"]
    game.save_player(player)
    stats = game.get_effective_car_stats(car)
    return (
        "ПРЕДМЕТ СНЯТ!\n\n"
        f"Машина: {car['name']}\n"
        f"Предмет: {item['name']}\n"
        "Предмет возвращён в инвентарь.\n\n"
        f"Текущие характеристики: скорость {stats['speed']}/13, "
        f"управляемость {stats['handling']}/13, прочность {stats['durability']}/200."
    )



#          ВЫБОР АКТИВНОЙ МАШИНЫ VK
def select_active_car_vk(vk_user_id, number):
    player = get_active_character(vk_user_id)
    if not player:
        return "У вас нет активного персонажа."

    cars = player.get("cars", [])
    if not cars:
        return "У вас пока нет машин."

    try:
        index = int(number) - 1
    except ValueError:
        return "Укажите номер машины. Например: выбрать машину 1"

    if index < 0 or index >= len(cars):
        return "Машины с таким номером нет."

    player["active_car"] = index
    game.save_player(player)

    stats = game.get_effective_car_stats(cars[index])
    return ("Активная машина изменена!\n\n"
            f"Теперь используется: {cars[index]['name']}\n"
            f"Скорость: {stats['speed']}/13\n"
            f"Управляемость: {stats['handling']}/13\n"
            f"Прочность: {stats['durability']}/200")


#          ГЛАВНОЕ МЕНЮ
def main_menu():
    return (
        "ГЛАВНОЕ МЕНЮ\n\n"
        "1. Профиль\n"
        "2. Гараж\n"
        "3. Автосалон\n"
        "4. Гонки\n"
        "5. Ежедневная рулетка\n"
        "6. Альянсы\n"
        "7. Магазин\n"
        "8. FAQ\n\n"
        "ЛИГИ\n\n"
        "Сальхов — дневные гонщики, участвующие в легальных гонках.\n"
        "Аксель — ночные гонщики, участвующие в нелегальных гонках."
    )


def garage_submenu():
    return (
        "ГАРАЖ\n\n"
        "1. Мои машины\n"
        "2. Выбрать активную машину\n"
        "3. Ремонт машины\n"
        "4. Экипировка автомобиля\n"
        "5. Продать машину\n"
        "0. Назад"
    )


def races_submenu():
    return (
        "ГОНКИ\n\n"
        "1. Список гонок\n"
        "2. Создать гонку\n"
        "3. Начать гонку\n"
        "4. Состояние гонки\n"
        "5. Удалить активную гонку\n"
        "0. Назад"
    )


def _is_gang_leader(player):
    """Проверяет, является ли персонаж действующим лидером своей банды."""
    if player is None:
        return False
    gang = gangs.get_player_gang(player.get("id"))
    return gang is not None and gang.get("leader") == player.get("id")


def _is_gang_member(player):
    """Проверяет, состоит ли персонаж в банде."""
    if player is None:
        return False
    return gangs.get_player_gang(player.get("id")) is not None


def _can_open_leadership_menu(vk_user_id):
    """Меню лидерских действий доступно участникам банды."""
    return _is_gang_member(get_active_character(vk_user_id))


def alliances_submenu(vk_user_id=None):
    lines = ["АЛЬЯНСЫ", "", "1. Команды", "2. Банды"]
    if vk_user_id is not None and _can_open_leadership_menu(vk_user_id):
        lines.append("3. Действия с бандой")
    lines.append("0. Назад")
    return "\n".join(lines)


def teams_submenu():
    return (
        "КОМАНДЫ\n\n"
        "1. Список команд\n"
        "2. Моя команда\n"
        "3. Вступить в команду\n"
        "4. Покинуть команду\n\n"
        "Доступны только пять официальных команд.\n"
        "Чтобы вступить, напишите: вступить в команду Название\n\n"
        "0. Назад"
    )


def gangs_submenu():
    return (
        "БАНДЫ\n\n"
        "1. Список банд\n"
        "2. Моя банда\n"
        "3. Создать банду\n"
        "4. Вступить в банду\n"
        "5. Выйти из банды\n"
        "6. Сложить полномочия (лидеру)\n"
        "7. Остановить голосование (лидеру)\n"
        "0. Назад"
    )


def leadership_submenu(vk_user_id):
    return (
        "ЛИДЕРСКОЕ МЕНЮ\n\n"
        "1. Банды\n"
        "0. Назад"
    )


def leadership_actions_submenu(vk_user_id):
    player = get_active_character(vk_user_id)
    is_leader = _is_gang_leader(player)
    gang = gangs.get_player_gang(player["id"]) if player else None
    
    lines = ["ДЕЙСТВИЯ С БАНДОЙ", ""]
    next_number = 1

    # Если идет активный вызов лидера — показываем кнопку отмены
    if gang and gang.get("leadership_challenge_active"):
        lines.append(f"{next_number}. Отменить вызов лидера")
        next_number += 1
    else:
        # Обычные кнопки, если вызова нет
        if is_leader:
            lines.append(f"{next_number}. Сложить полномочия")
            next_number += 1
            lines.append(f"{next_number}. Расформировать банду")
            next_number += 1
        else:
            lines.append(f"{next_number}. Вызвать лидера")
            next_number += 1

    lines.extend([
        f"{next_number}. Голосовать",
        f"{next_number + 1}. Выдвинуться",
        f"{next_number + 2}. Завершить выдвижение",
        "0. Назад",
    ])
    return "\n".join(lines)

def _menu_player(vk_user_id):
    player = get_active_character(vk_user_id)
    if player is None:
        return None, "Сначала создайте или выберите персонажа."
    return player, None


def _show_menu(vk_user_id, menu_name):
    """Возвращает текст указанного меню и сохраняет его активным."""
    if menu_name == "leadership" and not _can_open_leadership_menu(vk_user_id):
        MENU_STATE.pop(vk_user_id, None)
        return "Лидерское меню доступно только участникам банды."

    if menu_name == "leadership_gangs" and not _is_gang_member(get_active_character(vk_user_id)):
        MENU_STATE.pop(vk_user_id, None)
        return "Лидерские действия доступны только участникам банды."

    MENU_STATE[vk_user_id] = menu_name

    if menu_name == "main":
        return main_menu()

    if menu_name == "profile":
        return profile_menu(vk_user_id)

    if menu_name == "cosmetics_shop":
        return cosmetics.shop_menu()

    if menu_name == "garage":
        return garage_submenu()

    if menu_name == "races":
        return races_submenu()

    if menu_name == "alliances":
        return alliances_submenu(vk_user_id)

    if menu_name == "teams":
        return teams_submenu()

    if menu_name == "gangs":
        return gangs_submenu()

    if menu_name == "leadership":
        return leadership_submenu(vk_user_id)

    if menu_name == "leadership_gangs":
        return leadership_actions_submenu(vk_user_id)

    MENU_STATE.pop(vk_user_id, None)
    return main_menu()


def _go_back(vk_user_id):
    """Возвращает на предыдущий уровень меню."""
    if vk_user_id in cosmetics.PENDING_PRICE:
        cosmetics.PENDING_PRICE.pop(vk_user_id, None)
        MENU_STATE.pop(vk_user_id, None)
        return "Покупка аэрографии отменена. Деньги не списаны."

    current_menu = MENU_STATE.get(vk_user_id)

    parent_menus = {
        "profile": "main",
        "garage": "main",
        "races": "main",
        "alliances": "main",
        "teams": "alliances",
        "gangs": "alliances",
        "leadership": "alliances",
        "leadership_gangs": "leadership",
        "cosmetics_shop": "main",
    }

    parent_menu = parent_menus.get(current_menu, "main")
    return _show_menu(vk_user_id, parent_menu)


def _run_menu_choice(vk_user_id, menu_name, choice, peer_id=None):
    """Обрабатывает цифровой выбор внутри текущего подменю."""

    if choice == "0":
        return _go_back(vk_user_id)

    player = get_active_character(vk_user_id)

    #          МАГАЗИН КОСМЕТИКИ
    
    if menu_name == "cosmetics_shop":
        if choice in ("1", "2", "3", "4"):
            if player is None:
                MENU_STATE.pop(vk_user_id, None)
                return "Сначала создайте или выберите персонажа."

            # Не закрываем магазин после выбора: игрок может сразу отправить
            # следующую цифру и продолжить покупки.
            result = cosmetics.buy_fixed_item(
                vk_user_id,
                player,
                choice,
                game.save_player,
                peer_id=peer_id
            )

            # Для аэрографии сначала ожидается ввод согласованной цены.
            if vk_user_id in cosmetics.PENDING_PRICE:
                return result

            return (
                result
                + "\n\n"
                + cosmetics.shop_menu()
                + "\n\nВы можете сразу отправить следующий номер. "
                  "Чтобы выйти из магазина, напишите «назад»."
            )

        return "Неверный номер. Выберите пункт от 1 до 4 или напишите «назад»."

    if menu_name == "main":
        if choice == "1":
            MENU_STATE[vk_user_id] = "profile"
            return profile_menu(vk_user_id)

        if choice == "2":
            MENU_STATE[vk_user_id] = "garage"
            return garage_submenu()

        if choice == "3":
            MENU_STATE.pop(vk_user_id, None)
            return car_shop_menu(vk_user_id)

        if choice == "4":
            MENU_STATE[vk_user_id] = "races"
            return races_submenu()

        if choice == "5":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "рулетка")

        if choice == "6":
            MENU_STATE[vk_user_id] = "alliances"
            return alliances_submenu(vk_user_id)

        if choice == "7":
            MENU_STATE[vk_user_id] = "cosmetics_shop"
            return cosmetics.shop_menu()

        if choice == "8":
            MENU_STATE.pop(vk_user_id, None)
            return faq_response()

        return "Неверный номер. Выберите пункт от 1 до 8."

    if menu_name == "profile":
        if choice == "1":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "инвентарь")

        if choice == "2":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "экипировка")

        return "В профиле доступны пункты 1 — Инвентарь и 2 — Экипировка."

    if menu_name == "garage":
        if choice == "1":
            MENU_STATE.pop(vk_user_id, None)
            return garage_menu(vk_user_id)

        if choice == "2":
            MENU_STATE.pop(vk_user_id, None)
            if player is None:
                return "Сначала создайте или выберите персонажа."
            cars = player.get("cars", [])
            if not cars:
                return "У вас пока нет машин."
            return garage_menu(vk_user_id) + "\n\nЧтобы выбрать активную машину, напишите: выбрать машину 1"

        if choice == "3":
            MENU_STATE.pop(vk_user_id, None)
            return repair_menu_vk(vk_user_id)

        if choice == "4":
            MENU_STATE.pop(vk_user_id, None)
            return equipment_menu_vk(vk_user_id)

        if choice == "5":
            MENU_STATE.pop(vk_user_id, None)
            if player is None: return "Сначала выберите персонажа."
            return garage_menu(vk_user_id) + "\n\nЧтобы продать машину, напишите: продать машину НОМЕР"

        return "Неверный номер. Выберите пункт от 1 до 5."

    if menu_name == "races":
        if choice == "1":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "гонки")
        
        if choice == "2":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "создать гонку")
        
        if choice == "3":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "начать гонку")
        
        if choice == "4":
            MENU_STATE.pop(vk_user_id, None)
            return _run_direct_game_action(vk_user_id, "гонка")
            
        if choice == "5":
            MENU_STATE.pop(vk_user_id, None)
            if player is None:
                return "Сначала выберите персонажа."
            return races.delete_race_vk(player)
            
        return "Неверный номер. Выберите пункт от 1 до 5."

    if menu_name == "alliances":
        if choice == "1":
            MENU_STATE[vk_user_id] = "teams"
            return teams_submenu()

        if choice == "2":
            MENU_STATE[vk_user_id] = "gangs"
            return gangs_submenu()

        if choice == "3":
            if not _can_open_leadership_menu(vk_user_id):
                return "Действия с бандой доступны только участникам банды."
            
            # Сразу открываем меню действий, пропуская промежуточное "Лидерское меню"
            
            MENU_STATE[vk_user_id] = "leadership_gangs"
            return leadership_actions_submenu(vk_user_id)

        return "Неверный номер. Выберите доступный пункт меню."

    if menu_name == "teams":
        if player is None:
            return "Сначала создайте или выберите персонажа."

        if player.get("caste") != "Сальхов":
            return "Команды доступны только участникам лиги Сальхов."

        if choice == "1":
            MENU_STATE.pop(vk_user_id, None)
            return teams.list_teams_vk()

        if choice == "2":
            MENU_STATE.pop(vk_user_id, None)
            return teams.team_info_vk(player, game.PLAYERS)

        if choice == "3":
            MENU_STATE.pop(vk_user_id, None)
            return (
                "ВСТУПЛЕНИЕ В КОМАНДУ\n\n"
                "Доступные команды:\n"
                f"{teams.list_teams_vk()}\n\n"
                "Чтобы вступить, скопируйте название и напишите:\n"
                "вступить в команду Название\n"
                "Например: вступить в команду Scuderia Ferrari Racing"
            )

        if choice == "4":
            MENU_STATE.pop(vk_user_id, None)
            return teams.leave_team_vk(player)

        return "Неверный номер. Выберите пункт от 1 до 4."

    if menu_name == "gangs":
        if player is not None and player.get("caste") != "Аксель":
            return "Банды доступны только участникам лиги Аксель."

        if choice == "1":
            MENU_STATE.pop(vk_user_id, None)
            return gangs.list_gangs_vk()

        if player is None:
            return "Сначала создайте или выберите персонажа."

        if choice == "2":
            MENU_STATE.pop(vk_user_id, None)
            return gangs.gang_info_vk(player, game.PLAYERS)

        if choice == "3":
            MENU_STATE.pop(vk_user_id, None)
            existing_gang = gangs.get_player_gang(player["id"])
            if existing_gang:
                if str(existing_gang.get("leader")) == str(player["id"]):
                    return (
                        f"Вы уже лидер банды «{existing_gang['name']}».\n"
                        "Один персонаж — одна действующая банда.\n"
                        "Сначала сложите полномочия (пункт 6), чтобы создать новую."
                    )
                return (
                    f"Вы уже состоите в банде «{existing_gang['name']}».\n"
                    "Один персонаж — одна действующая банда.\n"
                    "Сначала выйдите из неё (пункт 5), чтобы создать свою."
                )
            return "Чтобы создать банду, напишите её название: создать банду Название"

        if choice == "4":
            MENU_STATE.pop(vk_user_id, None)
            existing_gang = gangs.get_player_gang(player["id"])
            if existing_gang:
                return (
                    f"Вы уже состоите в банде «{existing_gang['name']}».\n"
                    "Один персонаж — одна действующая банда.\n"
                    "Сначала выйдите из неё (пункт 5), чтобы вступить в другую."
                )
            return "Чтобы вступить в банду, напишите её название: вступить в банду Название"

        if choice == "5":
            MENU_STATE.pop(vk_user_id, None)
            return gangs.leave_gang_vk(player)

        if choice == "6":
            MENU_STATE.pop(vk_user_id, None)
            return gangs.resign_leader_vk(player)

        if choice == "7":
            MENU_STATE.pop(vk_user_id, None)
            return gangs.cancel_resignation_vote_vk(player)

        return "Неверный номер. Выберите пункт от 0 до 7."
    
    if menu_name == "leadership":
        if not _can_open_leadership_menu(vk_user_id):
            MENU_STATE.pop(vk_user_id, None)
            return "Лидерское меню доступно только участникам банды."

        if _is_gang_member(player) and choice == "1":
            MENU_STATE[vk_user_id] = "leadership_gangs"
            return leadership_actions_submenu(vk_user_id)

        return "Неверный номер. Выберите доступный пункт меню."

    if menu_name == "leadership_gangs":
        if not _is_gang_member(player):
            MENU_STATE.pop(vk_user_id, None)
            return "Лидерские действия доступны только участникам банды."

        actions = {}
        next_number = 1
        is_leader = _is_gang_leader(player)
        gang = gangs.get_player_gang(player["id"])

        # Если вызов активен — первый пункт это отмена
        if gang and gang.get("leadership_challenge_active"):
            actions[str(next_number)] = "отменить вызов"
            next_number += 1
       
        else:
            if _is_gang_leader(player):
                actions[str(next_number)] = "сложить полномочия"
                next_number += 1
                actions[str(next_number)] = "расформировать банду"
                next_number += 1
            else:
                actions[str(next_number)] = "вызвать лидера"
                next_number += 1

        vote_number = str(next_number)
        nomination_number = str(next_number + 1)
        finish_number = str(next_number + 2)

        actions[vote_number] = None
        actions[nomination_number] = "выдвинуться"
        actions[finish_number] = "завершить выдвижение"

        if choice not in actions:
            return "Неверный номер. Выберите доступный пункт меню."

        if choice == vote_number:
            MENU_STATE.pop(vk_user_id, None)
            return "Чтобы проголосовать, напишите «голос 1» или «голос 2»."

        action_name = actions[choice]
        
        if action_name == "отменить вызов":
            MENU_STATE.pop(vk_user_id, None)
            return gangs.cancel_leadership_challenge_vk(player)
            
        if action_name == "расформировать банду":
            MENU_STATE[vk_user_id] = "waiting_gang_disband_confirm"
            return "ВЫ УВЕРЕНЫ?\n\nВы хотите расформировать банду. Это действие нельзя отменить.\nНапишите «да» для подтверждения или «нет» для отмены."

        MENU_STATE.pop(vk_user_id, None)
        return _run_direct_game_action(vk_user_id, action_name)

    return "Состояние меню сброшено. Напишите «меню», чтобы открыть главное меню."


def faq_response():
    if FAQ_URL:
        return f"FAQ\n\nОткрой статью по ссылке: {FAQ_URL}"
    return "Раздел FAQ\n\nСсылка на статью FAQ ещё не добавлена. Когда будет готова, её можно указать в переменной FAQ_URL в начале файла vk_game.py."


def _run_direct_game_action(vk_user_id, command_text):
    """Выполняет игровую команду без повторной обработки меню."""
    player = get_active_character(vk_user_id)

    if command_text == "рулетка":
        if player is None:
            return "Сначала создайте или выберите персонажа."
        import gacha
        return gacha.spin_gacha(player, game.save_player)

    if command_text == "инвентарь":
        if player is None:
            return "Сначала создайте или выберите персонажа."
        import gacha
        return (
            gacha.inventory_menu(player)
            + "\n\n"
            + cosmetics.cosmetics_inventory_text(player)
        )

    if command_text == "экипировка":
        if player is None:
            return "Сначала создайте или выберите персонажа."
        return equipment_menu_vk(vk_user_id)

    if command_text == "гонки":
        if player is None:
            return "Сначала создайте или выберите персонажа."
        return races.list_races_vk(player)

    if command_text == "создать гонку":
        if player is None:
            return "Сначала выберите персонажа."
        return races.create_race_vk(player, game.save_player)

    if command_text == "начать гонку":
        if player is None:
            return "Сначала выберите персонажа."
        return races.start_race_vk(player, game.save_player)

    if command_text == "гонка":
        if player is None:
            return "Сначала выберите персонажа."
        return races.get_race_status_vk(player)

    return "Неизвестное действие меню."


#          АДМИНИСТРАТИВНАЯ СИСТЕМА
OWNER_VK_ID = 1125550202
ADMIN_FILE = "vk_admins.json"
ADMIN_PENDING = {}


def load_admins():
    if not os.path.exists(ADMIN_FILE):
        save_admins([])
        return []

    try:
        with open(ADMIN_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        if isinstance(data, list):
            return [int(value) for value in data]
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        pass

    return []


def save_admins(admins):
    clean_admins = sorted({
        int(value) for value in admins
        if int(value) > 0 and int(value) != OWNER_VK_ID
    })

    with open(ADMIN_FILE, "w", encoding="utf-8") as file:
        json.dump(clean_admins, file, ensure_ascii=False, indent=4)


def is_admin(vk_user_id):
    try:
        user_id = int(vk_user_id)
    except (TypeError, ValueError):
        return False

    return user_id == OWNER_VK_ID or user_id in load_admins()


def admin_menu(vk_user_id):
    result = (
        "АДМИНИСТРАТИВНАЯ ПАНЕЛЬ\n\n"
        "1 — Выдать деньги персонажу\n"
    )

    if int(vk_user_id) == OWNER_VK_ID:
        result += (
            "2 — Назначить администратора\n"
            "3 — Снять администратора\n"
        )

    result += (
        "4 — Удалить персонажа вместе с историей\n"
        "5 — Снять деньги со счёта персонажа\n"
    )
    return result + "\nНапишите «отмена», чтобы закрыть действие."


def admin_start_money(vk_user_id):
    characters = list(game.PLAYERS.values()) if isinstance(game.PLAYERS, dict) else list(game.PLAYERS)

    if not characters:
        ADMIN_PENDING.pop(vk_user_id, None)
        return "В игре пока нет персонажей."

    ADMIN_PENDING[vk_user_id] = {
        "step": "choose_character",
        "characters": characters
    }

    result = "ВЫДАЧА ДЕНЕГ\n\nВыберите персонажа:\n\n"

    for index, player in enumerate(characters, start=1):
        result += f"{index}. {player.get('name', 'Без имени')} — баланс: {player.get('money', 0)}\n"

    return result + "\nНапишите номер персонажа."


def admin_start_withdraw_money(vk_user_id):
    characters = list(game.PLAYERS.values()) if isinstance(game.PLAYERS, dict) else list(game.PLAYERS)

    if not characters:
        ADMIN_PENDING.pop(vk_user_id, None)
        return "В игре пока нет персонажей."

    ADMIN_PENDING[vk_user_id] = {
        "step": "withdraw_choose_character",
        "characters": characters
    }

    result = "СНЯТИЕ ДЕНЕГ\nВыберите персонажа:\n"
    for index, player in enumerate(characters, start=1):
        result += (
            f"{index}. {player.get('name', 'Без имени')} — "
            f"баланс: {player.get('money', 0)}\n"
        )

    return result + "\nНапишите номер персонажа."


def admin_start_delete_character(vk_user_id):
    """Показывает персонажей для удаления, сохраняя их ID."""
    players = list(game.PLAYERS.values()) if isinstance(game.PLAYERS, dict) else []
    players = [
        player for player in players
        if isinstance(player, dict) and player.get("id")
    ]

    if not players:
        ADMIN_PENDING.pop(vk_user_id, None)
        return "В игре пока нет персонажей для удаления."

    player_ids = [player["id"] for player in players]

    ADMIN_PENDING[vk_user_id] = {
        "step": "delete_choose_character",
        "player_ids": player_ids,
    }

    result = "УДАЛЕНИЕ ПЕРСОНАЖА\n\nВыберите персонажа:\n\n"

    for index, player in enumerate(players, start=1):
        result += (
            f"{index}. {player.get('name', 'Без имени')} — "
            f"{player.get('caste', 'Лига не указана')}\n"
        )

    return result + "\nНапишите номер персонажа. Данные пока не удаляются."


def _delete_character_and_history(player_id):
    """Удаляет персонажа и связанные с ним записи."""
    player = game.PLAYERS.get(player_id)
    if player is None:
        return None

    player_name = player.get("name", "Без имени")

    changed = {
        "vk_accounts": False,
        "races": False,
        "gangs": False,
        "teams": False,
        "cosmetics": False,
    }

    # 1. Убираем персонажа из гоночных записей.
    race_list = races.load_races()
    affected_gang_ids = set()

    for race in race_list:
        if not isinstance(race, dict):
            continue

        participants = race.get("participants", [])
        results = race.get("results", [])

        if not isinstance(participants, list):
            participants = []

        if not isinstance(results, list):
            results = []

        participant_ids_before = [
            item.get("player_id") for item in participants
            if isinstance(item, dict) and item.get("player_id")
        ]

        metadata_ids = {
            race.get("creator_id"),
            race.get("challenger_id"),
            race.get("leader_id"),
        }

        candidate_ids = race.get("candidate_ids", [])
        if not isinstance(candidate_ids, list):
            candidate_ids = []

        metadata_ids.update(
            value for value in candidate_ids
            if isinstance(value, str)
        )

        involved = (
            player_id in participant_ids_before
            or any(
                isinstance(item, dict) and item.get("player_id") == player_id
                for item in results
            )
            or player_id in metadata_ids
        )

        if not involved:
            continue

        race_type = race.get("race_type", "normal")
        is_leadership_race = race_type in ("leadership", "leadership_election")

        race["participants"] = [
            item for item in participants
            if not (
                isinstance(item, dict)
                and item.get("player_id") == player_id
            )
        ]

        race["results"] = [
            item for item in results
            if not (
                isinstance(item, dict)
                and item.get("player_id") == player_id
            )
        ]

        if player_id in metadata_ids:
            if race.get("creator_id") == player_id:
                replacement = next(
                    (
                        item for item in race["participants"]
                        if isinstance(item, dict)
                    ),
                    None,
                )

                race["creator_id"] = replacement.get("player_id") if replacement else None
                race["creator_name"] = (
                    replacement.get("player_name", "Неизвестно")
                    if replacement else "Неизвестно"
                )

            if race.get("challenger_id") == player_id:
                race["challenger_id"] = None

            if race.get("leader_id") == player_id:
                race["leader_id"] = None

            if isinstance(race.get("candidate_ids"), list):
                race["candidate_ids"] = [
                    value for value in race["candidate_ids"]
                    if value != player_id
                ]

        if is_leadership_race:
            race["status"] = "cancelled"
            race["round_event"] = None
            race["cancelled_reason"] = "Один из участников удалён администратором."

            if race.get("gang_id") is not None:
                affected_gang_ids.add(race.get("gang_id"))

        elif race.get("status") in ("waiting", "running") and len(race["participants"]) < races.MIN_PARTICIPANTS:
            race["status"] = "cancelled"
            race["round_event"] = None
            race["cancelled_reason"] = "Недостаточно участников после удаления персонажа."

        elif race.get("creator_id") is None and race["participants"]:
            replacement = race["participants"][0]
            race["creator_id"] = replacement.get("player_id")
            race["creator_name"] = replacement.get("player_name", "Неизвестно")

        if race.get("status") == "cancelled":
            other_ids = set(participant_ids_before) | {
                race.get("creator_id"),
                race.get("challenger_id"),
                race.get("leader_id")
            }

            for other_id in other_ids:
                if not other_id or other_id == player_id:
                    continue

                other_player = game.PLAYERS.get(other_id)

                if other_player and other_player.get("active_race_id") == race.get("id"):
                    other_player["active_race_id"] = None
                    game.save_player(other_player)

        changed["races"] = True

    if changed["races"]:
        race_list = [
            race for race in race_list
            if race.get("participants")
        ]
        races.save_races(race_list)

    # 2. Убираем персонажа из банд и лидерских процессов.
    for gang_id, gang in list(gangs.GANGS.items()):
        if not isinstance(gang, dict):
            continue

        members = gang.get("members", [])
        if not isinstance(members, list):
            members = []

        was_member = player_id in members
        was_leader = gang.get("leader") == player_id

        candidates = gang.get("election_candidates", [])
        was_candidate = (
            isinstance(candidates, list)
            and player_id in candidates
        )

        vote = gang.get("resignation_vote")
        was_in_vote = isinstance(vote, dict) and (
            player_id in vote.get("eligible_members", [])
            or player_id in vote.get("votes", {})
        )

        race_cancelled_for_gang = gang_id in affected_gang_ids

        if not (
            was_member
            or was_leader
            or was_candidate
            or was_in_vote
            or race_cancelled_for_gang
        ):
            continue

        gang["members"] = [
            member_id for member_id in members
            if member_id != player_id
        ]

        cooldowns = gang.get("challenge_cooldowns")
        if not isinstance(cooldowns, dict):
            cooldowns = {}
            gang["challenge_cooldowns"] = cooldowns

        cooldowns.pop(player_id, None)

        gang["election_candidates"] = [
            candidate_id for candidate_id in candidates
            if candidate_id != player_id
        ] if isinstance(candidates, list) else []

        if was_in_vote or was_leader:
            gang["resignation_vote"] = None

        if was_leader:
            gang["leader"] = None
            gang["leadership_challenge_active"] = False
            gang["election_race_active"] = False
            gang["election_open"] = bool(gang["members"])
            gang["election_candidates"] = []

        else:
            if race_cancelled_for_gang:
                if gang.get("election_race_active"):
                    gang["election_race_active"] = False
                    gang["election_open"] = bool(
                        gang["members"] and gang.get("leader") is None
                    )

                if gang.get("leadership_challenge_active"):
                    gang["leadership_challenge_active"] = False

            if (
                gang.get("leader") is None
                and gang["members"]
                and (was_candidate or race_cancelled_for_gang)
            ):
                gang["election_open"] = True

        if not gang["members"]:
            gangs.GANGS.pop(gang_id, None)

        changed["gangs"] = True

    if changed["gangs"]:
        gangs.save_gangs()

    # 3. Убираем персонажа из официальной команды.
    import teams

    for team in teams.TEAMS.values():
        members = team.get("members", [])

        if player_id in members:
            team["members"] = [
                member_id for member_id in members
                if member_id != player_id
            ]
            changed["teams"] = True

        if isinstance(team.get("roles"), dict) and player_id in team["roles"]:
            team["roles"].pop(player_id, None)
            changed["teams"] = True

    if changed["teams"]:
        teams.save_teams()

    # 4. Удаляем заявки и незавершённый ввод цены аэрографии.
    import cosmetics

    for vk_id, pending_player_id in list(cosmetics.PENDING_PRICE.items()):
        if pending_player_id == player_id:
            cosmetics.PENDING_PRICE.pop(vk_id, None)
            changed["cosmetics"] = True

    orders = cosmetics._load_orders()

    for order_id, order in list(orders.items()):
        if isinstance(order, dict) and order.get("player_id") == player_id:
            orders.pop(order_id, None)
            changed["cosmetics"] = True

    if changed["cosmetics"]:
        cosmetics._save_orders(orders)

    # 5. Удаляем ID из VK-аккаунтов.
    for vk_id, account in list(VK_USERS.items()):
        if not isinstance(account, dict):
            continue

        character_ids = account.get("characters", [])
        if not isinstance(character_ids, list):
            character_ids = []

        if (
            player_id not in character_ids
            and account.get("active_character") != player_id
        ):
            continue

        remaining_ids = [
            character_id for character_id in character_ids
            if character_id != player_id
        ]

        account["characters"] = remaining_ids

        if account.get("active_character") == player_id:
            account["active_character"] = next(
                (
                    character_id for character_id in remaining_ids
                    if character_id in game.PLAYERS
                    and character_id != player_id
                ),
                None,
            )

        if not remaining_ids:
            VK_USERS.pop(vk_id, None)

        changed["vk_accounts"] = True

    if changed["vk_accounts"]:
        save_vk_users()

    # 6. Сбрасываем административные действия, связанные с персонажем.
    for admin_id, pending in list(ADMIN_PENDING.items()):
        if not isinstance(pending, dict):
            continue

        selected = pending.get("player")

        if isinstance(selected, dict) and selected.get("id") == player_id:
            ADMIN_PENDING.pop(admin_id, None)
            continue

        if pending.get("player_id") == player_id:
            ADMIN_PENDING.pop(admin_id, None)
            continue

        if isinstance(pending.get("player_ids"), list):
            pending["player_ids"] = [
                value for value in pending["player_ids"]
                if value != player_id
            ]

            if not pending["player_ids"]:
                ADMIN_PENDING.pop(admin_id, None)

        if isinstance(pending.get("characters"), list):
            pending["characters"] = [
                item for item in pending["characters"]
                if not (
                    isinstance(item, dict)
                    and item.get("id") == player_id
                )
            ]

            if not pending["characters"]:
                ADMIN_PENDING.pop(admin_id, None)

    # 7. Удаляем персонажа из общего игрового хранилища.
    game.PLAYERS.pop(player_id, None)
    game.save_all_players()

    return {
        "name": player_name,
        "races_changed": changed["races"],
        "gangs_changed": changed["gangs"],
        "teams_changed": changed["teams"],
        "cosmetics_changed": changed["cosmetics"],
    }


def admin_process_message(vk_user_id, text):
    command = text.strip().lower()
    pending = ADMIN_PENDING.get(vk_user_id)

    if command == "отмена":
        ADMIN_PENDING.pop(vk_user_id, None)
        return "Действие отменено."

    if not is_admin(vk_user_id):
        ADMIN_PENDING.pop(vk_user_id, None)
        return "У вас нет доступа к административной панели."

    if pending is None:
        return None

    step = pending["step"]

    if step == "menu":
        if command == "1":
            return admin_start_money(vk_user_id)

        if command == "4":
            return admin_start_delete_character(vk_user_id)

        if command == "5":
            return admin_start_withdraw_money(vk_user_id)

        if command == "2" and int(vk_user_id) == OWNER_VK_ID:
            ADMIN_PENDING[vk_user_id] = {"step": "add_admin"}
            return "Введите числовой VK ID пользователя, которого нужно назначить администратором:"

        if command == "3" and int(vk_user_id) == OWNER_VK_ID:
            admins = load_admins()

            if not admins:
                return "Дополнительных администраторов пока нет."

            ADMIN_PENDING[vk_user_id] = {
                "step": "remove_admin",
                "admins": admins
            }

            result = "СПИСОК АДМИНИСТРАТОРОВ\n\n"

            for index, admin_id in enumerate(admins, start=1):
                result += f"{index}. VK ID: {admin_id}\n"

            return result + "\nВведите номер администратора для удаления."

        return "Неверный выбор. Напишите один из доступных номеров."

    if step == "delete_choose_character":
        try:
            number = int(command)
        except ValueError:
            return "Введите номер персонажа из списка."

        player_ids = pending.get("player_ids", [])

        if number < 1 or number > len(player_ids):
            return "Персонажа с таким номером нет."

        player_id = player_ids[number - 1]
        player = game.PLAYERS.get(player_id)

        if player is None:
            return "Этот персонаж уже не найден. Открой список удаления заново."

        pending["player_id"] = player_id
        pending["step"] = "delete_confirm"

        return (
            "ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ\n\n"
            f"Персонаж: {player.get('name', 'Без имени')}\n"
            f"Лига: {player.get('caste', 'Не указана')}\n\n"
            "Будут удалены персонаж, его участие и результаты гонок, "
            "организационные связи и заявки на косметику.\n"
            "Другие персонажи и их данные останутся без изменений.\n\n"
            "Напишите «да» для окончательного удаления или «нет» для отмены."
        )

    if step == "delete_confirm":
        if command == "нет":
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Удаление отменено. Данные персонажа не изменены."

        if command != "да":
            return "Для подтверждения напишите только «да», для отмены — «нет» или «отмена»."

        player_id = pending.get("player_id")

        if not player_id or player_id not in game.PLAYERS:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Персонаж больше не найден. Удаление не выполнено."

        result = _delete_character_and_history(player_id)
        ADMIN_PENDING.pop(vk_user_id, None)

        if result is None:
            return "Персонаж больше не найден. Удаление не выполнено."

        return (
            "ПЕРСОНАЖ УДАЛЁН\n\n"
            f"Имя: {result['name']}\n"
            "Его запись удалена из игрового хранилища и VK-аккаунтов.\n"
            "Связанные записи гонок, организаций и заявки на косметику очищены."
        )

    if step == "withdraw_choose_character":
        try:
            number = int(command)
        except ValueError:
            return "Введите номер персонажа из списка."

        characters = pending.get("characters", [])
        if number < 1 or number > len(characters):
            return "Персонажа с таким номером нет."

        player = characters[number - 1]
        player_id = player.get("id")
        if not player_id or game.PLAYERS.get(player_id) is not player:
            return "Персонаж больше не найден. Откройте список снятия денег заново."

        pending["player_id"] = player_id
        pending["step"] = "withdraw_enter_amount"
        return (
            f"Выбран персонаж: {player.get('name', 'Без имени')}\n"
            f"Текущий баланс: {player.get('money', 0)}\n\n"
            "Введите сумму для снятия."
        )

    if step == "withdraw_enter_amount":
        try:
            amount = int(command)
        except ValueError:
            return "Сумма должна быть целым числом."

        if amount <= 0:
            return "Сумма должна быть больше нуля."

        player_id = pending.get("player_id")
        player = game.PLAYERS.get(player_id)
        if player is None:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Персонаж больше не найден. Операция отменена."

        balance = int(player.get("money", 0))
        if amount > balance:
            return (
                f"На счёте недостаточно денег. Текущий баланс: {balance}.\n"
                "Введите сумму, не превышающую баланс, или напишите «отмена»."
            )

        pending["amount"] = amount
        pending["step"] = "withdraw_confirm"
        return (
            "ПОДТВЕРЖДЕНИЕ СНЯТИЯ ДЕНЕГ\n\n"
            f"Персонаж: {player.get('name', 'Без имени')}\n"
            f"Будет снято: {amount}\n"
            f"Баланс после снятия: {balance - amount}\n\n"
            "Напишите «да» для подтверждения или «отмена»."
        )

    if step == "withdraw_confirm":
        if command not in ("да", "подтвердить"):
            return "Напишите «да» для подтверждения или «отмена»."

        player_id = pending.get("player_id")
        player = game.PLAYERS.get(player_id)
        amount = pending.get("amount", 0)

        if player is None:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Персонаж больше не найден. Снятие не выполнено."

        balance = int(player.get("money", 0))
        if amount <= 0 or amount > balance:
            ADMIN_PENDING.pop(vk_user_id, None)
            return (
                "Снятие не выполнено: баланс персонажа изменился "
                "и теперь недостаточен для этой операции."
            )

        player["money"] = balance - amount
        game.save_player(player)
        ADMIN_PENDING.pop(vk_user_id, None)
        return (
            "ДЕНЬГИ УСПЕШНО СНЯТЫ\n\n"
            f"Персонаж: {player.get('name', 'Без имени')}\n"
            f"Снято: {amount}\n"
            f"Новый баланс: {player['money']}"
        )

    if step == "choose_character":
        try:
            number = int(command)
        except ValueError:
            return "Введите номер персонажа из списка."

        characters = pending["characters"]

        if number < 1 or number > len(characters):
            return "Персонажа с таким номером нет."

        player = characters[number - 1]
        pending["player"] = player
        pending["step"] = "enter_amount"

        return (
            f"Выбран персонаж: {player.get('name', 'Без имени')}\n"
            f"Текущий баланс: {player.get('money', 0)}\n\n"
            "Введите сумму для выдачи. Максимум: 1 000 000."
        )

    if step == "enter_amount":
        try:
            amount = int(command)
        except ValueError:
            return "Сумма должна быть целым числом."

        if amount <= 0:
            return "Сумма должна быть больше нуля."

        if amount > 1_000_000:
            return "Максимальная разовая выдача — 1 000 000."

        pending["amount"] = amount
        pending["step"] = "confirm"
        player = pending["player"]

        return (
            "ПОДТВЕРЖДЕНИЕ ВЫДАЧИ\n\n"
            f"Персонаж: {player.get('name', 'Без имени')}\n"
            f"Сумма: {amount}\n"
            f"Баланс после выдачи: {player.get('money', 0) + amount}\n\n"
            "Напишите «да» для подтверждения или «отмена»."
        )

    if step == "confirm":
        if command not in ("да", "подтвердить"):
            return "Напишите «да» для подтверждения или «отмена»."

        player = pending["player"]
        amount = pending["amount"]
        player["money"] = player.get("money", 0) + amount

        game.save_player(player)
        ADMIN_PENDING.pop(vk_user_id, None)

        return (
            "ДЕНЬГИ УСПЕШНО ВЫДАНЫ!\n\n"
            f"Персонаж: {player.get('name', 'Без имени')}\n"
            f"Выдано: {amount}\n"
            f"Новый баланс: {player['money']}"
        )

    if step == "add_admin":
        if int(vk_user_id) != OWNER_VK_ID:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Только владелец может назначать администраторов."

        try:
            new_admin = int(command)
        except ValueError:
            return "VK ID должен состоять из цифр."

        if new_admin <= 0:
            return "Некорректный VK ID."

        if new_admin == OWNER_VK_ID:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Владелец уже имеет права администратора."

        admins = load_admins()

        if new_admin in admins:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Этот пользователь уже является администратором."

        admins.append(new_admin)
        save_admins(admins)
        ADMIN_PENDING.pop(vk_user_id, None)

        return f"Пользователь VK ID {new_admin} назначен администратором."

    if step == "remove_admin":
        if int(vk_user_id) != OWNER_VK_ID:
            ADMIN_PENDING.pop(vk_user_id, None)
            return "Только владелец может снимать администраторов."

        try:
            number = int(command)
        except ValueError:
            return "Введите номер администратора из списка."

        admins = pending["admins"]

        if number < 1 or number > len(admins):
            return "Администратора с таким номером нет."

        removed_admin = admins[number - 1]
        admins.remove(removed_admin)
        save_admins(admins)
        ADMIN_PENDING.pop(vk_user_id, None)

        return f"Права администратора сняты с VK ID {removed_admin}."

    ADMIN_PENDING.pop(vk_user_id, None)
    return "Состояние админ-панели сброшено. Напишите «админ», чтобы открыть её снова."


#          ОБРАБОТКА СООБЩЕНИЙ
def handle_message(vk_user_id, message, silent_unknown=False, peer_id=None):
    import teams
    
    text = message.strip()

    if text.startswith("!"):text = text[1:].strip()
    command = text.lower()

    # ==========================================
    # ПРОВЕРКА ВВОДА ЦЕНЫ ЗА АЭРОГРАФИЮ (Должна быть раньше меню!)
    # ==========================================
    if vk_user_id in cosmetics.PENDING_PRICE:
        player = get_active_character(vk_user_id)
        if player is None:
            cosmetics.PENDING_PRICE.pop(vk_user_id, None)
            return "Сначала создайте или выберите персонажа."
            
        price_result = cosmetics.process_price_input(
            vk_user_id,
            text,
            player,
            game.save_player,
            [OWNER_VK_ID] + load_admins(),
            peer_id=peer_id
        )
        
        # Если заявка создана или отменена, закрываем магазин и выводим результат
        if vk_user_id not in cosmetics.PENDING_PRICE:
            MENU_STATE.pop(vk_user_id, None)
            return price_result
            
        # Если игрок ошибся (например, ввел текст), возвращаем ошибку
        return price_result
    # ==========================================

    if vk_user_id in PENDING_TEAM_JOIN:
        team_name = PENDING_TEAM_JOIN.pop(vk_user_id)
        role_input = text.strip()
        command = f"вступить в команду {team_name} на должность {role_input}".lower()
        text = command

        if command == "сложить полномочия":
            player = get_active_character(vk_user_id)
            if player is None: 
                return "Сначала выберите персонажа."
            return gangs.resign_leader_vk(player)

            # ПРОВЕРКА НА ПОДТВЕРЖДЕНИЕ РАСФОРМИРОВАНИЯ БАНДЫ
    if MENU_STATE.get(vk_user_id) == "waiting_gang_disband_confirm":
        if command == "да":
            MENU_STATE.pop(vk_user_id, None)
            player = get_active_character(vk_user_id)
            if player is None:
                return "Сначала создайте или выберите персонажа."
            return gangs.disband_gang_vk(player)
        elif command == "нет":
            MENU_STATE.pop(vk_user_id, None)
            return "Расформирование отменено."
        else:
            return "Пожалуйста, напишите «да» для подтверждения или «нет» для отмены."  

    # ==========================================
    # ПРОВЕРКА ВВОДА ЦЕНЫ ЗА АЭРОГРАФИЮ (Должна быть раньше меню!)
    # ==========================================
    # Если это админ и он отвечает на заявку - перехватываем "да" и "нет"
    if not silent_unknown and is_admin(vk_user_id) and vk_user_id not in ADMIN_PENDING:
        cosmetic_response = cosmetics.process_admin_reply(
            vk_user_id,
            text,
            is_admin,
            game.save_player
        )
        if cosmetic_response is not None:
            return cosmetic_response

    # Теперь проверка на ввод цены
    if vk_user_id in cosmetics.PENDING_PRICE:
        player = get_active_character(vk_user_id)
        if player is None:
            cosmetics.PENDING_PRICE.pop(vk_user_id, None)
            return "Сначала создайте или выберите персонажа."
            
        price_result = cosmetics.process_price_input(
            vk_user_id,
            text,
            player,
            game.save_player,
            [OWNER_VK_ID] + load_admins(),
            peer_id=peer_id
        )
        
    # ==========================================

    if command == "голосовать":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала выберите персонажа."
        return "Чтобы проголосовать, напишите «голос 1» (за уход) или «голос 2» (против ухода)."

    if command == "выдвинуться":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала выберите персонажа."
        return gangs.nominate_for_leader_vk(player)
      
    # Незавершённый шаг админ-панели имеет приоритет.
    if not silent_unknown and is_admin(vk_user_id) and vk_user_id in ADMIN_PENDING:
        return admin_process_message(vk_user_id, text)

    # Открытие главного меню.
    if command in ("меню", "начать", "старт", "привет"):
        MENU_STATE[vk_user_id] = "main"
        return main_menu()

    # Быстрый переход к альянсам.
    if command == "альянсы":
        MENU_STATE[vk_user_id] = "alliances"
        return alliances_submenu(vk_user_id)

    # Команда помощи открывает пункт 8 главного меню (FAQ).
    if command in ("помощь", "faq", "часто задаваемые вопросы"):
        MENU_STATE.pop(vk_user_id, None)
        return faq_response()

    # Возврат назад.
    if command == "назад":
        return _go_back(vk_user_id)

    # Цифровая навигация по меню.
    if vk_user_id in MENU_STATE and command.isdigit():
        return _run_menu_choice(
            vk_user_id,
            MENU_STATE[vk_user_id],
            command,
            peer_id=peer_id
        )

    if vk_user_id in MENU_STATE and not command.isdigit():
        MENU_STATE.pop(vk_user_id, None)

    # Ответы администрации на заявки аэрографии — только в личных сообщениях.
    if not silent_unknown and is_admin(vk_user_id):
        cosmetic_response = cosmetics.process_admin_reply(
            vk_user_id,
            text,
            is_admin,
            game.save_player
        )

        if cosmetic_response is not None:
            return cosmetic_response

    # Админ-панель доступна только в личных сообщениях.
    if not silent_unknown and is_admin(vk_user_id):
        if command in ("админ", "админка", "администрирование"):
            ADMIN_PENDING[vk_user_id] = {"step": "menu"}
            return admin_menu(vk_user_id)

    # Продолжение ввода согласованной цены аэрографии.
    if vk_user_id in cosmetics.PENDING_PRICE:
        player = get_active_character(vk_user_id)

        if player is None:
            cosmetics.PENDING_PRICE.pop(vk_user_id, None)
            return "Сначала создайте или выберите персонажа."

        price_result = cosmetics.process_price_input(
            vk_user_id,
            text,
            player,
            game.save_player,
            [OWNER_VK_ID] + load_admins(),
            peer_id=peer_id
        )

        # После завершения или отмены ввода цены возвращаем каталог,
        # оставляя магазин активным для следующих покупок.
        if (
            vk_user_id not in cosmetics.PENDING_PRICE
            and MENU_STATE.get(vk_user_id) == "cosmetics_shop"
        ):
            return (
                price_result
                + "\n\n"
                + cosmetics.shop_menu()
                + "\n\nВы можете сразу отправить следующий номер. "
                  "Чтобы выйти из магазина, напишите «назад»."
            )

        return price_result

    # Продолжение создания персонажа.
    if vk_user_id in PENDING_CREATION:
        if get_user_characters(vk_user_id):
            PENDING_CREATION.pop(vk_user_id, None)
            return "У вас уже есть персонаж. Создать второго нельзя — с одним VK ID может быть связан только один персонаж."

        creation = PENDING_CREATION[vk_user_id]

        if creation["step"] == "name":
            if not text:
                return "Имя не может быть пустым. Введите имя персонажа:"

            if len(text) > 30:
                return "Имя слишком длинное. Максимум 30 символов."

            creation["name"] = text
            creation["step"] = "caste"

            return (
                "Теперь выберите лигу:\n\n"
                "1 — Сальхов (дневные гонщики, легальные гонки)\n"
                "2 — Аксель (ночные гонщики, нелегальные гонки)"
            )

        if creation["step"] == "caste":
            if command not in CASTES:
                return "Неверный выбор.\n\n1 — Сальхов\n2 — Аксель"

            player = create_character(
                vk_user_id,
                creation["name"],
                CASTES[command]
            )

            del PENDING_CREATION[vk_user_id]

            if player is None:
                return "У вас уже есть персонаж. Создать второго нельзя — с одним VK ID может быть связан только один персонаж."

            return (
                "Персонаж успешно создан!\n\n"
                f"Имя: {player['name']}\n"
                f"Лига: {player.get('caste', 'Сальхов')}\n"
                f"Уровень: {player['level']}\n"
                f"Деньги: {player['money']}\n\n"
                "Теперь вы можете написать «профиль»."
            )

    # Основные команды.
    if command == "создать":
        if get_user_characters(vk_user_id):
            PENDING_CREATION.pop(vk_user_id, None)
            return "У вас уже есть персонаж. Создать второго нельзя — с одним VK ID может быть связан только один персонаж."

        PENDING_CREATION[vk_user_id] = {
            "step": "name",
            "name": None
        }
        return "СОЗДАНИЕ ПЕРСОНАЖА\n\nВведите имя своего персонажа:"

    if command == "персонажи":
        return characters_menu(vk_user_id, peer_id)

    if command == "профиль":
        MENU_STATE[vk_user_id] = "profile"
        return profile_menu(vk_user_id)

    if command in ("магазин", "магазин косметики"):
        MENU_STATE[vk_user_id] = "cosmetics_shop"
        return cosmetics.shop_menu()

    if command.startswith("купить косметику "):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        parts = command.split(maxsplit=2)

        if len(parts) < 3:
            return "Укажите номер товара. Например: купить косметику 1"

        return cosmetics.buy_fixed_item(
            vk_user_id,
            player,
            parts[2],
            game.save_player,
            peer_id=peer_id
        )

    if command in ("рулетка", "крутить рулетку"):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        import gacha
        return gacha.spin_gacha(player, game.save_player)

    if command == "инвентарь":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        import gacha

        gacha_inventory = player.get("inventory", {})
        gacha_count = sum(1 for item in gacha.ITEMS if gacha_inventory.get(item["id"]))
        return (
            gacha.inventory_menu(player)
            + "\n\n"
            + cosmetics.cosmetics_inventory_text(player, start_number=gacha_count + 1)
        )

    if command.startswith("продать ") and not command.startswith("продать машину "):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."

        parts = command.split(maxsplit=1)

        parts = command.split(maxsplit=1)
        if len(parts) != 2 or not parts[1].strip():
            return "Укажите номер предмета. Например: продать 1"

        import gacha
        gacha_inventory = player.get("inventory", {})
        gacha_count = sum(1 for item in gacha.ITEMS if gacha_inventory.get(item["id"]))
        try:
            item_number = int(parts[1].strip())
        except ValueError:
            return "Укажите номер предмета. Например: продать 1"

        if 1 <= item_number <= gacha_count:
            return gacha.sell_inventory_item(player, item_number, game.save_player)

        return cosmetics.sell_cosmetic_item(
            player,
            item_number,
            game.save_player,
            start_number=gacha_count + 1,
        )

    if command.startswith("продать машину "):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выберите персонажа."
        car_num = command.replace("продать машину ", "").strip()
        return game.sell_car_vk(player, car_num)

    if command == "экипировка":
        return equipment_menu_vk(vk_user_id)

    if command.startswith("экипировка "):
        return equipment_menu_vk(vk_user_id, command.split(maxsplit=1)[1])

    # Короткий формат экипировки: установить 1 / снять 1.
    # Цифра обозначает номер предмета, активная машина выбирается автоматически.
    if command.startswith("установить ") and command[len("установить "):].strip().isdigit():
        return equip_car_item_vk(vk_user_id, command[len("установить "):].strip())

    if command.startswith("снять ") and command[len("снять "):].strip().isdigit():
        return unequip_car_item_vk(vk_user_id, command[len("снять "):].strip())

    if command.startswith("установить косметику "):
        parts = command.split(maxsplit=2)
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала создайте или выберите персонажа."
        
        # Если указана машина: установить косметику 1 на машину 2
        if len(parts) == 3 and " на машину " in parts[2]:
            item_num, car_num = parts[2].split(" на машину ", 1)
            return cosmetics.equip_cosmetic_vk(player, item_num, car_num)
        # Иначе ставим на активную: установить косметику 1
        elif len(parts) >= 2:
            item_num = parts[-1]
            return cosmetics.equip_cosmetic_vk(player, item_num)
            
    if command.startswith("снять косметику "):
        parts = command.split(maxsplit=2)
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала создайте или выберите персонажа."
        
        if len(parts) == 3 and " с машины " in parts[2]:
            item_num, car_num = parts[2].split(" с машины ", 1)
            return cosmetics.unequip_cosmetic_vk(player, item_num, car_num)
        elif len(parts) >= 2:
            item_num = parts[-1]
            return cosmetics.unequip_cosmetic_vk(player, item_num)

    # Старые варианты оставлены для совместимости.
    if command.startswith("установить предмет "):
        parts = command.split()
        if len(parts) == 3:
            return equip_car_item_vk(vk_user_id, parts[2])
        if len(parts) == 4:
            return equip_car_item_vk(vk_user_id, parts[3], parts[2])
        return "Формат: установить НОМЕР_ПРЕДМЕТА"

    if command.startswith("снять предмет "):
        parts = command.split()
        if len(parts) == 3:
            return unequip_car_item_vk(vk_user_id, parts[2])
        if len(parts) == 4:
            return unequip_car_item_vk(vk_user_id, parts[3], parts[2])
        return "Формат: снять НОМЕР_ПРЕДМЕТА"

    if command == "гараж":
        return garage_menu(vk_user_id)

    if command == "ремонт":
        return repair_menu_vk(vk_user_id)

    if command.startswith("ремонт "):
        return repair_menu_vk(vk_user_id, command.split(maxsplit=1)[1])

    if command == "автосалон":
        return car_shop_menu(vk_user_id)

    if command.startswith("купить машину "):
        return buy_car_vk(vk_user_id, command.split(maxsplit=2)[2])

    if command.startswith("продать машину "):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выберите персонажа."
            
        car_num = command.replace("продать машину ", "").strip()
        return game.sell_car_vk(player, car_num)

    if command.startswith("выбрать машину "):
        return select_active_car_vk(vk_user_id, command.split(maxsplit=2)[2])

    if command.startswith("выбрать "):
        return "С одним VK ID может быть связан только один персонаж. Переключение между персонажами отключено."

    # Команда «банды» открывает меню раздела, а не список напрямую.

    if command == "список банд":
        return gangs.list_gangs_vk()

    if command == "создать банду":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала создайте или выберите персонажа."
        existing_gang = gangs.get_player_gang(player["id"])
        if existing_gang: return f"Вы уже состоите в банде «{existing_gang['name']}». Сначала выйдите из неё."
        return "Чтобы создать банду, напишите её название: создать банду Название"

    if command == "вступить в банду":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала создайте или выберите персонажа."
        existing_gang = gangs.get_player_gang(player["id"])
        if existing_gang: return f"Вы уже состоите в банде «{existing_gang['name']}». Сначала выйдите из неё."
        return "Чтобы вступить в банду, напишите её название: вступить в банду Название"
    
    if command == "банды":
        player = get_active_character(vk_user_id)

        if player is not None and player.get("caste") != "Аксель":
            return "Банды доступны только участникам лиги Аксель."

        MENU_STATE[vk_user_id] = "gangs"
        return gangs_submenu()

    if command in ("действия с бандой", "лидерские действия"):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
            
        if not _can_open_leadership_menu(vk_user_id):
            return "Эти действия доступны только участникам банды."
            
        MENU_STATE[vk_user_id] = "leadership_gangs"
        return leadership_actions_submenu(vk_user_id)

    if command == "остановить голосование":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала создайте или выберите персонажа."
        return gangs.cancel_resignation_vote_vk(player)

    if command == "список банд":
            return gangs.list_gangs_vk()

    if command == "создать банду":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        # Проверка на банду
        existing_gang = gangs.get_player_gang(player["id"])
        if existing_gang:
            return f"Вы уже состоите в банде «{existing_gang['name']}». Сначала выйдите из неё."
        return "Чтобы создать банду, напишите её название: создать банду Название"

    if command == "вступить в банду":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        # Проверка на банду
        existing_gang = gangs.get_player_gang(player["id"])
        if existing_gang:
            return f"Вы уже состоите в банде «{existing_gang['name']}». Сначала выйдите из неё."
        return "Чтобы вступить в банду, напишите её название: вступить в банду Название"

    if command == "команды":
        player = get_active_character(vk_user_id)

        if player is not None and player.get("caste") != "Сальхов":
            return "Команды доступны только участникам лиги Сальхов."

        # Меняем состояние на меню команд и показываем его
        MENU_STATE[vk_user_id] = "teams"
        return teams_submenu()

    if command.startswith("создать команду "):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        import teams
        return teams.create_team_vk(
            player,
            text[len("создать команду "):].strip()
        )

    if command == "список команд":
        return teams.list_teams_vk()

    if command == "вступить в команду":
        player = get_active_character(vk_user_id)
        if player is None: 
            return "Сначала создайте или выберите персонажа."
        
        import teams
        return (
            "ВСТУПЛЕНИЕ В КОМАНДУ\n\n"
            "Доступные команды:\n"
            f"{teams.list_teams_vk()}\n\n"
            "Чтобы вступить, скопируйте название и напишите:\n"
            "вступить в команду Название\n"
            "Например: вступить в команду Scuderia Ferrari Racing"
        )
    
    if command == "моя команда":
        player = get_active_character(vk_user_id)
        if player is None: 
            return "Сначала создайте или выберите персонажа."
            
        import teams
        # Проверяем, состоит ли игрок в команде
        team = teams.get_player_team(player["id"])
        if team is None:
            return "Вы не состоите ни в одной команде.\nНапишите «команды», чтобы посмотреть список и вступить."
            
        return teams.team_info_vk(player, game.PLAYERS)

    if command.startswith("вступить в команду "):
        player = get_active_character(vk_user_id)
        
        if player is None:
            return "Сначала создайте или выберите персонажа."

        # Если должность не указана, запрашиваем её
        if " на должность " not in command:
            team_name = text[len("вступить в команду "):].strip()
            PENDING_TEAM_JOIN[vk_user_id] = team_name
            
            return (
                f"В команде «{team_name}» есть свободные места.\n\n"
                "Напишите название должности (например: гонщик, механик или СЕО), "
                "или её номер из списка:\n\n"
                "Доступные должности:\n"
                "- Гонщик\n"
                "- Механик\n"
                "- СЕО"
            )

        # Если должность есть в строке — передаем в движок
        import teams
        return teams.join_team_vk(
            player,
            text[len("вступить в команду "):].strip()
        )

    if command == "покинуть команду":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        import teams
        return teams.leave_team_vk(player)

    if command == "распустить команду":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        import teams
        return teams.disband_team_vk(player)

    if command.startswith("создать банду "):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.create_gang_vk(
            player,
            text[len("создать банду "):].strip()
        )

    if command == "покинуть":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.leave_gang_vk(player)

    if command == "моя банда":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.gang_info_vk(player, game.PLAYERS)

    if command.startswith("вступить в банду "):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.join_gang_vk(
            player,
            text[len("вступить в банду "):].strip()
        )

    if command in ("покинуть банду", "выйти из банды"):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.leave_gang_vk(player)

    if command == "вызвать лидера":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        if _is_gang_leader(player):
            return "Действующий лидер не может вызвать самого себя."

        return gangs.challenge_leader_vk(
            player,
            game.PLAYERS,
            game.save_player
        )

    if command == "отменить вызов лидера" or command == "отменить вызов":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        return gangs.cancel_leadership_challenge_vk(player)

    if command == "сложить полномочия":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.start_resignation_vote_vk(player)

    if command in ("голос 1", "голос 2"):
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.vote_resignation_vk(
            player,
            command.split()[1]
        )

    if command == "выдвинуться":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.nominate_for_leader_vk(player)

    if command == "завершить выдвижение":
        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создайте или выберите персонажа."

        return gangs.finish_candidate_nomination_vk(
            player,
            game.PLAYERS,
            game.save_player
        )

        # Гонки.
    if command == "гонки":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        MENU_STATE[vk_user_id] = "races"
        return races_submenu()

    if command.startswith("присоединиться "):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выберите персонажа."
            
        race_input = command.replace("присоединиться ", "").strip()
        
        # Если ввели ID гонки (содержит буквы) - ищем напрямую в races.py
        if not race_input.isdigit():
            import races as r
            race_list = r.load_races()
            race = r.find_race(race_list, race_input)
            if not race:
                return "Гонка с таким ID не найдена."
            
            # Проверяем лигу и пятницу
            race_type = r._normalized_race_type(race)
            caste = player.get("caste", "Сальхов")

            aksel_error = r.check_aksel_cars(player, race_type)
            if aksel_error:
                return aksel_error
            
            if caste == "Сальхов" and race_type == "illegal":
                friday_key = r._friday_slot_key()
                if friday_key is None:
                    return "Вы не можете присоединиться: участник лиги Сальхов может участвовать в ночной (нелегальной) гонке только по пятницам (с 00:00 до 00:00 субботы по МСК)."
                
                if player.get("last_night_race_friday") == friday_key:
                    return "Вы уже участвовали в ночной гонке в эту пятницу. Следующая попытка будет доступна только в следующую пятницу."

            # Проверяем, можно ли вступить (используем внутреннюю функцию races)
            if not r._player_can_join_race(player, race):
                return "Вы не можете присоединиться к этой гонке (возможно, она уже началась или заполнена)."
                
            # Вступаем
            active_car = r.get_active_car(player)
            error = r.car_race_error(active_car)
            if error: return error
            
            race["participants"].append(r.make_participant(player, active_car))
            
            if caste == "Сальхов" and race_type == "illegal":
                player["last_night_race_friday"] = friday_key
                
            r.save_races(race_list)
            r.set_active_race(player, race["id"], game.save_player)
            
            return f"Вы присоединились к гонке!\n\nАвтомобиль: {active_car['name']}\nУчастников: {len(race['participants'])}/{r.MAX_PARTICIPANTS}"

        # Если ввели номер из списка (цифру)
        return races.join_race_vk(
            player,
            race_input,
            game.save_player
        )

    if command.startswith("присоединиться "):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выберите персонажа."
            
        race_input = command.replace("присоединиться ", "").strip()
        
        return races.join_race_vk(
            player,
            race_input,
            game.save_player
        )

    if command == "список гонок":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        return races.list_races_vk(player)        

    if command == "состояние гонки":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        return races.get_race_status_vk(player)

    if command == "удалить гонку":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала создайте или выберите персонажа."
        return races.delete_race_vk(player)

    if command == "создать гонку":
        player = get_active_character(vk_user_id)
        if player is None: 
            return "Сначала создайте или выберите персонажа."
        return races.create_race_vk(player, game.save_player)

    if command in ("рывок", "ровный темп", "осторожный ход"):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выберите персонажа."
            
        # Если active_race_id потерялся, но игрок в гонке, ищем её принудительно
        if not player.get("active_race_id"):
            race_list = races.load_races()
            for race in race_list:
                if race.get("status") == "running":
                    for p in race.get("participants", []):
                        if p.get("player_id") == player["id"]:
                            player["active_race_id"] = race["id"]
                            break
                    if player.get("active_race_id"): 
                        break

        return races.choose_action_vk(
            player,
            command,
            game.give_race_rewards,
            game.save_race_damage
        )

    if command == "начать гонку":
        player = get_active_character(vk_user_id)
        if player is None: 
            return "Сначала создайте или выберите персонажа."
        return races.start_race_vk(player, game.save_player)

    if command == "удалить активную гонку" or command == "удалить гонку":
        player = get_active_character(vk_user_id)
        if player is None: 
            return "Сначала создайте или выберите персонажа."
        return races.delete_race_vk(player)

        # ПРОВЕРКА НА ОЖИДАНИЕ ВВОДА ЦЕНЫ ЗА АЭРОГРАФИЮ
    if vk_user_id in cosmetics.PENDING_PRICE:
        player = get_active_character(vk_user_id)
        if player is None:
            cosmetics.PENDING_PRICE.pop(vk_user_id, None)
            return "Сначала создайте или выберите персонажа."
            
        price_result = cosmetics.process_price_input(
            vk_user_id,
            text,
            player,
            game.save_player,
            [OWNER_VK_ID] + load_admins(),
            peer_id=peer_id
        )
        
        # Если заявка создана или отменена, просто выходим из магазина
        if vk_user_id not in cosmetics.PENDING_PRICE:
            MENU_STATE.pop(vk_user_id, None) # <--- Закрываем меню магазина
            return price_result
            
        # Если игрок ошибся с вводом (например, ввел текст), возвращаем ошибку без списка
        return price_result

        # Проверка на подтверждение расформирования банды
    if MENU_STATE.get(vk_user_id) == "waiting_gang_disband_confirm":
        if command == "да":
            MENU_STATE.pop(vk_user_id, None)
            player = get_active_character(vk_user_id)
            if player is None:
                return "Сначала создайте или выберите персонажа."
            return gangs.disband_gang_vk(player)
        elif command == "нет":
            MENU_STATE.pop(vk_user_id, None)
            return "Расформирование отменено."
        else:
            return "Пожалуйста, напишите «да» для подтверждения или «нет» для отмены."

    if command == "расформировать банду":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала выберите персонажа."
        if not _is_gang_leader(player): return "Только лидер может расформировать банду."
        MENU_STATE[vk_user_id] = "waiting_gang_disband_confirm"
        return "ВЫ УВЕРЕНЫ?\n\nВы хотите расформировать банду. Это действие нельзя отменить.\nНапишите «да» для подтверждения или «нет» для отмены."

    if command == "завершить гонку" and is_admin(vk_user_id):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выберите персонажа."
            
        race_id = player.get("active_race_id")
        if not race_id: 
            return "У вас нет активной гонки."

        race_list = races.load_races()
        race = races.find_race(race_list, race_id)
        if race:
            race["status"] = "finished"
            # ... дальше твой код ...

    if command == "отменить вызов":
        player = get_active_character(vk_user_id)
        if player is None: return "Сначала выберите персонажа."
        return gangs.cancel_leadership_challenge_vk(player)


#             ЗАПУСК
game.load_players()
load_vk_users()
gangs.load_gangs()

import teams
teams.load_teams()
