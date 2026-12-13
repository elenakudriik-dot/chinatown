
import json
import os
import uuid

import main as game
import races
import gangs


VK_USERS_FILE = "vk_users.json"

VK_USERS = {}
PENDING_CREATION = {}

FACTIONS = {
    "1": "Мусора",
    "2": "Добряки",
    "3": "Ночные бабочки"
}

GANGS = {
    "1": "Полуживая торпеда",
    "2": "Свистящий ремень ГРМ",
    "3": "Отъебнувшая граната"
}

# =====================================
#          СОХРАНЕНИЕ VK-ПОЛЬЗОВАТЕЛЕЙ
# =====================================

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


def save_vk_users():

    with open(VK_USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(VK_USERS, file, ensure_ascii=False, indent=4)


def get_vk_account(vk_user_id):

    user_id = str(vk_user_id)

    if user_id not in VK_USERS:

        VK_USERS[user_id] = {
            "characters": [],
            "active_character": None
        }

        save_vk_users()

    return VK_USERS[user_id]


# =====================================
#          ПОЛУЧЕНИЕ ПЕРСОНАЖЕЙ
# =====================================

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


# =====================================
#          СОЗДАНИЕ ПЕРСОНАЖА
# =====================================

def create_character(vk_user_id, name, faction):

    player = {
        "id": uuid.uuid4().hex,
        "name": name,
        "faction": faction,

        "level": 1,
        "exp": 0,
        "hp": 100,
        "money": 500,

        "strength": 1,
        "agility": 1,
        "stamina": 1,

        "cars": [],
        "active_car": None,
        "active_race_id": None,

        "current_district": "Центральный район"
    }

    game.save_player(player)

    account = get_vk_account(vk_user_id)

    account["characters"].append(player["id"])
    account["active_character"] = player["id"]

    save_vk_users()

    return player


# =====================================
#          СПИСОК ПЕРСОНАЖЕЙ
# =====================================

def characters_menu(vk_user_id):

    characters = get_user_characters(vk_user_id)

    if not characters:
        return (
            "У тебя пока нет персонажей.\n\n"
            "Напиши «создать», чтобы создать персонажа."
        )

    account = get_vk_account(vk_user_id)

    result = "========== ТВОИ ПЕРСОНАЖИ ==========\n\n"

    for index, player in enumerate(characters, start=1):

        marker = ""

        if player["id"] == account.get("active_character"):
            marker = " [АКТИВНЫЙ]"

        result += (
            f"{index}. {player['name']}{marker}\n"
            f"Фракция: {player['faction']}\n"
            f"Уровень: {player['level']}\n\n"
        )

    result += "Чтобы переключиться, напиши: выбрать 1"

    return result


# =====================================
#          ПРОФИЛЬ
# =====================================

def profile_menu(vk_user_id):

    player = get_active_character(vk_user_id)

    if not player:
        return (
            "У тебя нет активного персонажа.\n"
            "Напиши «создать», чтобы начать игру."
        )

    active_car = player.get("active_car")

    if (
        isinstance(active_car, int)
        and not isinstance(active_car, bool)
        and 0 <= active_car < len(player["cars"])
    ):
        active_car_name = player["cars"][active_car]["name"]
    else:
        active_car_name = "Нет"

    return (
        "========== ПРОФИЛЬ ==========\n"
        f"Имя: {player['name']}\n"
        f"Фракция: {player['faction']}\n"
        f"Уровень: {player['level']}\n"
        f"Опыт: {player['exp']} / 100\n"
        f"Здоровье: {player['hp']}\n"
        f"Деньги: {player['money']}\n\n"
        "Характеристики:\n"
        f"Сила: {player['strength']}\n"
        f"Ловкость: {player['agility']}\n"
        f"Выносливость: {player['stamina']}\n\n"
        f"Гараж: {len(player['cars'])} машин\n"
        f"Активная машина: {active_car_name}\n"
        f"Район: {player['current_district']}"
    )


# =====================================
#             ГАРАЖ VK
# =====================================

def garage_menu(vk_user_id):

    player = get_active_character(vk_user_id)

    if not player:
        return "У тебя нет активного персонажа. Напиши «создать»."

    cars = player.get("cars", [])

    if not cars:
        return (
            "========== ГАРАЖ ==========\n\n"
            "У тебя пока нет машин.\n"
            "Загляни в автосалон, чтобы купить автомобиль."
        )

    result = "========== ГАРАЖ ==========\n\n"

    for index, car in enumerate(cars, start=1):

        active = ""

        if player.get("active_car") == index - 1:
            active = " [АКТИВНАЯ]"

        result += (
            f"{index}. {car['name']}{active}\n"
            f"Уровень: {car['level']}\n"
            f"Опыт: {car['exp']} / 100\n"
            f"Скорость: {car['speed']}\n"
            f"Управляемость: {car['handling']}\n"
            f"Прочность: {car['durability']}\n\n"
        )

    result += "Чтобы выбрать машину, напиши: выбрать машину 1"

    return result

# =====================================
#             АВТОСАЛОН VK
# =====================================

def car_shop_menu(vk_user_id):

    player = get_active_character(vk_user_id)

    if not player:
        return "У тебя нет активного персонажа. Напиши «создать»."

    result = "========== АВТОСАЛОН ==========\n\n"

    for index, car in enumerate(game.CARS, start=1):

        result += (
            f"{index}. {car['name']}\n"
            f"Цена: {car['price']} $\n"
            f"Скорость: {car['speed']}\n"
            f"Управляемость: {car['handling']}\n"
            f"Прочность: {car['durability']}\n\n"
        )

    result += (
        f"Твои деньги: {player['money']} $\n\n"
        "Чтобы купить машину, напиши:\n"
        "купить машину 1"
    )

    return result


# =====================================
#          ПОКУПКА МАШИНЫ VK
# =====================================

def buy_car_vk(vk_user_id, number):

    player = get_active_character(vk_user_id)

    if not player:
        return "У тебя нет активного персонажа."

    try:
        index = int(number) - 1

    except ValueError:
        return "Укажи номер машины. Например: купить машину 1"

    if index < 0 or index >= len(game.CARS):
        return "Машины с таким номером нет."

    selected_car = game.CARS[index]

    if any(
        car["name"] == selected_car["name"]
        for car in player["cars"]
    ):
        return "У тебя уже есть такая машина!"

    if player["money"] < selected_car["price"]:
        return "Недостаточно денег!"

    player["money"] -= selected_car["price"]

    new_car = selected_car.copy()
    new_car["level"] = 1
    new_car["exp"] = 0

    player["cars"].append(new_car)

    if player["active_car"] is None:
        player["active_car"] = len(player["cars"]) - 1

    game.save_player(player)

    return (
        "========== ПОКУПКА УСПЕШНА! ==========\n\n"
        f"Ты приобрела: {new_car['name']}\n"
        f"Цена: {new_car['price']} $\n"
        f"Остаток денег: {player['money']} $\n\n"
        "Машина добавлена в твой гараж!"
    )

# =====================================
#        УЛУЧШЕНИЕ МАШИНЫ VK
# =====================================

def upgrade_car_vk(vk_user_id, number, upgrade):

    player = get_active_character(vk_user_id)

    if not player:
        return "У тебя нет активного персонажа."

    cars = player.get("cars", [])

    if not cars:
        return "У тебя пока нет машин."

    try:
        index = int(number) - 1
    except ValueError:
        return "Укажи номер машины."

    if index < 0 or index >= len(cars):
        return "Машины с таким номером нет."

    upgrades = {
        "скорость": ("speed", 1, "Скорость увеличена на 1!"),
        "управляемость": ("handling", 1, "Управляемость увеличена на 1!"),
        "прочность": ("durability", 5, "Прочность увеличена на 5!")
    }

    if upgrade not in upgrades:
        return (
            "Неизвестное улучшение!\n\n"
            "Доступные варианты:\n"
            "скорость\n"
            "управляемость\n"
            "прочность"
        )

    if player["money"] < 100:
        return "Недостаточно денег! Улучшение стоит 100 $."

    car = cars[index]

    player["money"] -= 100

    stat, amount, message = upgrades[upgrade]

    car[stat] += amount

    game.save_player(player)

    return (
        "========== УЛУЧШЕНИЕ УСПЕШНО! ==========\n\n"
        f"Машина: {car['name']}\n"
        f"{message}\n\n"
        f"Новая скорость: {car['speed']}\n"
        f"Новая управляемость: {car['handling']}\n"
        f"Новая прочность: {car['durability']}\n\n"
        f"Потрачено: 100 $\n"
        f"Остаток денег: {player['money']} $"
    )

# =====================================
#          ВЫБОР АКТИВНОЙ МАШИНЫ VK
# =====================================

def select_active_car_vk(vk_user_id, number):

    player = get_active_character(vk_user_id)

    if not player:
        return "У тебя нет активного персонажа."

    cars = player.get("cars", [])

    if not cars:
        return "У тебя пока нет машин."

    try:
        index = int(number) - 1

    except ValueError:
        return "Укажи номер машины. Например: выбрать машину 1"

    if index < 0 or index >= len(cars):
        return "Машины с таким номером нет."

    player["active_car"] = index

    game.save_player(player)

    return (
        "Активная машина изменена!\n\n"
        f"Теперь используется: {cars[index]['name']}\n"
        f"Скорость: {cars[index]['speed']}\n"
        f"Управляемость: {cars[index]['handling']}\n"
        f"Прочность: {cars[index]['durability']}"
    )


# =====================================
#          ИГРОВОЕ МЕНЮ
# =====================================

def main_menu():

    return (
        "========== ИГРОВОЕ МЕНЮ ==========\n\n"
        "1. Создать персонажа — создать\n"
        "2. Мои персонажи — персонажи\n"
        "3. Профиль — профиль\n"
        "4. Игровое меню — меню\n"
        "5. Гараж — гараж\n"
        "6. Автосалон — автосалон\n"
        "7. Улучшение машины — улучшить машину\n"
        "8. Список гонок — гонки\n"
        "9. Создать гонку — создать гонку\n"
        "10. Начать гонку — начать гонку\n"
        "11. Состояние гонки — гонка\n\n"
        "========== БАНДЫ ==========\n\n"
        "12. Список банд — банды\n"
        "13. Создать банду — создать банду Название\n"
        "14. Информация о банде — моя банда\n"
        "15. Вступить в банду — вступить ID\n"
        "16. Покинуть банду — покинуть банду\n"
        "17. Вызвать лидера — вызвать лидера\n"
        "18. Сложить полномочия — сложить полномочия\n"
        "19. Проголосовать — голос 1 или голос 2\n"
        "20. Выдвинуть кандидатуру — выдвинуться\n"
        "21. Завершить выдвижение — завершить выдвижение"
    )
# =====================================
#          ОБРАБОТКА СООБЩЕНИЙ
# =====================================

def handle_message(vk_user_id, message):

    text = message.strip()
    command = text.lower()

    account = get_vk_account(vk_user_id)

    # ---------------------------------
    # Продолжение создания персонажа
    # ---------------------------------

    if vk_user_id in PENDING_CREATION:

        creation = PENDING_CREATION[vk_user_id]

        if creation["step"] == "name":

            if not text:
                return "Имя не может быть пустым. Введи имя персонажа:"

            if len(text) > 30:
                return "Имя слишком длинное. Максимум 30 символов."

            creation["name"] = text
            creation["step"] = "faction"

            return (
                "Теперь выбери фракцию:\n\n"
                "1 — Мусора\n"
                "2 — Добряки\n"
                "3 — Ночные бабочки"
            )

        if creation["step"] == "faction":

            if command not in FACTIONS:
                return (
                    "Неверный выбор.\n\n"
                    "1 — Мусора\n"
                    "2 — Добряки\n"
                    "3 — Ночные бабочки"
                )

            player = create_character(
                vk_user_id,
                creation["name"],
                FACTIONS[command]
            )

            del PENDING_CREATION[vk_user_id]

            return (
                "Персонаж успешно создан!\n\n"
                f"Имя: {player['name']}\n"
                f"Фракция: {player['faction']}\n"
                f"Уровень: {player['level']}\n"
                f"Деньги: {player['money']}\n\n"
                "Теперь ты можешь написать «профиль»."
            )

    # ---------------------------------
    # Основные команды
    # ---------------------------------

    if command in ("привет", "начать", "старт", "меню"):
        return main_menu()

    if command == "создать":

        PENDING_CREATION[vk_user_id] = {
            "step": "name",
            "name": None
        }

        return (
            "========== СОЗДАНИЕ ПЕРСОНАЖА ==========\n\n"
            "Введи имя своего персонажа:"
        )

    if command == "персонажи":
        return characters_menu(vk_user_id)

    if command == "профиль":
        return profile_menu(vk_user_id)

    if command == "гараж":
        return garage_menu(vk_user_id)

    if command == "автосалон":

        return car_shop_menu(vk_user_id)

    if command.startswith("купить машину "):

        number = command.split(maxsplit=2)[2]

        return buy_car_vk(vk_user_id, number)

    if command.startswith("улучшить машину "):

        parts = command.split(maxsplit=3)

        if len(parts) < 4:
            return (
                "Укажи номер машины и улучшение.\n\n"
                "Пример:\n"
                "улучшить машину 1 скорость"
           )

        number = parts[2]
        upgrade = parts[3]

        return upgrade_car_vk(vk_user_id, number, upgrade)

    if command.startswith("выбрать машину "):

        number = command.split(maxsplit=2)[2]

        return select_active_car_vk(vk_user_id, number)

    if command.startswith("выбрать "):

        characters = get_user_characters(vk_user_id)

        if not characters:
            return "У тебя пока нет персонажей."

        try:
            number = int(command.split(maxsplit=1)[1])

        except (ValueError, IndexError):
            return "Напиши номер персонажа. Например: выбрать 1"

        if number < 1 or number > len(characters):
            return "Персонажа с таким номером нет."

        player = characters[number - 1]

        account["active_character"] = player["id"]
        save_vk_users()

        return (
            "Персонаж выбран!\n\n"
            f"Имя: {player['name']}\n"
            f"Фракция: {player['faction']}\n"
            f"Уровень: {player['level']}"
        )

        # =====================================
    #              БАНДЫ VK
    # =====================================

    if command == "банды":
        return gangs.list_gangs_vk()

    if command.startswith("создать банду "):

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        gang_name = text[len("создать банду "):].strip()

        return gangs.create_gang_vk(player, gang_name)

    if command == "моя банда":

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        return gangs.gang_info_vk(player, game.PLAYERS)

    if command.startswith("вступить "):

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        gang_id = text.split(maxsplit=1)[1].strip()

        return gangs.join_gang_vk(player, gang_id)

    if command == "покинуть банду":

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        return gangs.leave_gang_vk(player)

    if command == "вызвать лидера":

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        return gangs.challenge_leader_vk(
            player,
            game.PLAYERS,
            game.save_player
        )

    if command == "сложить полномочия":

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        return gangs.start_resignation_vote_vk(player)

    if command in ("голос 1", "голос 2"):

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        choice = command.split()[1]

        return gangs.vote_resignation_vk(player, choice)

    if command == "выдвинуться":

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        return gangs.nominate_for_leader_vk(player)

    if command == "завершить выдвижение":

        player = get_active_character(vk_user_id)

        if player is None:
            return "Сначала создай или выбери персонажа."

        return gangs.finish_candidate_nomination_vk(
            player,
            game.PLAYERS,
            game.save_player
        )

    # =====================================
    #              ГОНОКИ VK
    # =====================================

    if command == "гонки":
        return races.list_races_vk()

    if command == "создать гонку":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выбери персонажа."
        return races.create_race_vk(player, game.save_player)

    if command.startswith("присоединиться "):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выбери персонажа."

        race_id = command.split(maxsplit=1)[1]
        return races.join_race_vk(player, race_id, game.save_player)

    if command == "начать гонку":
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выбери персонажа."
        return races.start_race_vk(player, game.save_player)

    if command in ("гонка", "позиции"):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выбери персонажа."
        return races.get_race_status_vk(player)

    if command in ("рывок", "ровный темп", "осторожный ход"):
        player = get_active_character(vk_user_id)
        if player is None:
            return "Сначала выбери персонажа."

        return races.choose_action_vk(
            player,
            command,
            game.give_race_rewards,
            game.save_race_damage
        )

    return (
        "Неизвестная команда.\n"
        "Напиши «меню», чтобы посмотреть список команд."
    )


# =====================================
#             ЗАПУСК
# =====================================

game.load_players()
load_vk_users()
gangs.load_gangs()
