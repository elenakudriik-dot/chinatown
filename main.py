import json
import os
import uuid

from races import race_menu
from gangs import load_gangs

FILE_NAME = "characters.json"
MAX_CAR_DURABILITY = 200
PLAYERS = {}


def get_car_equipment_bonuses(car):
    import gacha
    catalog = {item["id"]: item for item in gacha.ITEMS}
    totals = {"speed": 0, "handling": 0, "durability": 0}
    equipped = car.get("equipped_items", [])
    if not isinstance(equipped, list):
        return totals

    for entry in equipped:
        if not isinstance(entry, dict):
            continue
        item = catalog.get(entry.get("item_id"))
        if item and item.get("stat") in totals:
            bonus = int(item.get("bonus", 0))
            if item["stat"] == "durability":
                bonus = int(entry.get("durability_bonus_applied", bonus))
            totals[item["stat"]] += max(0, bonus)
    return totals


def get_effective_car_stats(car):
    bonuses = get_car_equipment_bonuses(car)
    is_premium = bool(car.get("premium"))
    max_stat = 30 if is_premium else 13
    base_dura_max = 200 if is_premium else 100
    total_dura_max = 300 if is_premium else 200

    try:
        current_durability = max(0, min(total_dura_max, int(car.get("durability", base_dura_max))))
    except (TypeError, ValueError):
        current_durability = base_dura_max

    max_durability = min(total_dura_max, base_dura_max + bonuses["durability"])
    effective_durability = min(max_durability, current_durability)

    return {
        "speed": min(max_stat, max(0, int(car.get("speed", 1))) + bonuses["speed"]),
        "handling": min(max_stat, max(0, int(car.get("handling", 1))) + bonuses["handling"]),
        "durability": effective_durability,
        "max_durability": max_durability,
        "durability_bonus": bonuses["durability"],
    }

def save_all_players():
    with open(FILE_NAME, "w", encoding="utf-8") as file:
        json.dump(PLAYERS, file, ensure_ascii=False, indent=4)


def save_player(player):
    for car in player.get("cars", []):
        if isinstance(car, dict):
            car.setdefault("car_id", uuid.uuid4().hex)
            if not isinstance(car.get("equipped_items"), list):
                car["equipped_items"] = []
            import gacha
            catalog = {item["id"]: item for item in gacha.ITEMS}
            is_premium = bool(car.get("premium"))
            max_stat = 30 if is_premium else 13
            dura_limit = 300 if is_premium else 200
            try:
                current_durability = max(0, min(dura_limit, int(car.get("durability", 100))))
            except (TypeError, ValueError):
                current_durability = 100
            applied_durability_bonus = 0
            for entry in car["equipped_items"]:
                if not isinstance(entry, dict):
                    continue
                item = catalog.get(entry.get("item_id"))
                if item and item.get("stat") == "durability" and "durability_bonus_applied" not in entry:
                    applied = min(int(item.get("bonus", 0)), max(0, dura_limit - current_durability - applied_durability_bonus))
                    entry["durability_bonus_applied"] = applied
                if item and item.get("stat") == "durability":
                    applied_durability_bonus += max(0, int(entry.get("durability_bonus_applied", item.get("bonus", 0))))
            try:
                car["speed"] = max(0, min(max_stat, int(car.get("speed", 1))))
                car["handling"] = max(0, min(max_stat, int(car.get("handling", 1))))
                car["durability"] = max(0, min(dura_limit, int(car.get("durability", 100))))
            except (TypeError, ValueError):
                car["durability"] = 100
                
    PLAYERS[player["id"]] = player
    save_all_players()

def save_race_damage(race):
    for participant in race.get("participants", []):
        player = PLAYERS.get(participant.get("player_id"))
        if player is None:
            continue
        race_car = participant.get("car", {})
        car_id = race_car.get("car_id")
        garage_car = next((car for car in player.get("cars", []) if isinstance(car, dict) and car_id and car.get("car_id") == car_id), None)
        if garage_car is None:
            garage_car = next((car for car in player.get("cars", []) if isinstance(car, dict) and car.get("name") == race_car.get("name")), None)

        if garage_car is not None:
            if "_base_durability" in race_car and "_last_effective_durability" in race_car:
                previous_effective = int(race_car.get("_last_effective_durability", race_car.get("durability", 0)))
                current_effective = max(0, min(MAX_CAR_DURABILITY, int(race_car.get("durability", 0))))
                damage = max(0, previous_effective - current_effective)
                base_current = max(0, int(race_car.get("_base_durability", garage_car.get("durability", 100))))
                base_current = max(0, base_current - damage)
                garage_car["durability"] = base_current
                race_car["_base_durability"] = base_current
                race_car["_last_effective_durability"] = current_effective
            else:
                garage_car["durability"] = max(0, min(MAX_CAR_DURABILITY, int(race_car.get("durability", garage_car.get("durability", 100)))))

        if race.get("status") == "finished" and player.get("active_race_id") == race.get("id"):
            player["active_race_id"] = None
        save_player(player)


def give_race_rewards(race):
    save_race_damage(race)
    race_type = race.get("race_type", "legal")
    if race_type == "normal": race_type = "legal"

    if race_type == "illegal":
        reward_table = {1: {"money": 150, "reputation": 100}, 2: {"money": 100, "reputation": 70}, 3: {"money": 50, "reputation": 40}, "other": {"money": 25, "reputation": 15}}
    else:
        reward_table = {1: {"money": 300, "reputation": 30}, 2: {"money": 200, "reputation": 20}, 3: {"money": 100, "reputation": 10}, "other": {"money": 50, "reputation": 5}}

    car_exp_rewards = {1: 100, 2: 50, 3: 25}
    participants = sorted(race.get("participants", []), key=lambda p: (not p.get("disqualified", False), p.get("total_points", 0)), reverse=True)

    for place, participant in enumerate(participants, start=1):
        if participant.get("disqualified"):
            continue
        player = PLAYERS.get(participant.get("player_id"))
        if player is None:
            continue
        reward = reward_table.get(place, reward_table["other"])
        player["money"] = player.get("money", 0) + reward["money"]
        player["reputation"] = player.get("reputation", 0) + reward["reputation"]

        race_car = participant.get("car", {})
        car_name = race_car.get("name")
        
        # 1. Начисляем опыт МАШИНЕ
        car = next((c for c in player.get("cars", []) if c.get("name") == car_name), None)
        exp_gained = car_exp_rewards.get(place, 0)
        
        if car is not None and exp_gained:
            if car.get("level", 1) < 50:
                car["exp"] = car.get("exp", 0) + exp_gained
                while car["exp"] >= 400 and car.get("level", 1) < 50:
                    car["exp"] -= 400
                    car["level"] = car.get("level", 1) + 1
                    car["speed"] = min(13, car.get("speed", 1) + 1)
                    car["handling"] = min(13, car.get("handling", 1) + 1)
                    durability_bonus = get_car_equipment_bonuses(car)["durability"]
                    car["durability"] = min(MAX_CAR_DURABILITY - durability_bonus, car.get("durability", 100) + 5)
            else:
                car["exp"] = 0        

        # 2. Начисляем опыт ПЕРСОНАЖУ
        if exp_gained:
            if player.get("level", 1) < 50:
                player["exp"] = player.get("exp", 0) + exp_gained
                while player["exp"] >= 400 and player.get("level", 1) < 50:
                    player["exp"] -= 400
                    player["level"] = player.get("level", 1) + 1
            else:
                player["exp"] = 0  # На 50 уровне опыт больше не копится


def load_players():
    global PLAYERS
    if not os.path.exists(FILE_NAME):
        PLAYERS = {}
        return
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        PLAYERS = {}
        return
    if not isinstance(data, dict):
        PLAYERS = {}
        return
    if "name" in data:
        old_player = data
        old_player["id"] = uuid.uuid4().hex
        data = {old_player["id"]: old_player}

    normalized_players = {}
    for old_id, player in data.items():
        if not isinstance(player, dict): continue
        player.setdefault("id", old_id)
        if not isinstance(player["id"], str) or not player["id"]:
            player["id"] = uuid.uuid4().hex
        player_id = player["id"]
        if player_id in normalized_players:
            player_id = uuid.uuid4().hex
            player["id"] = player_id

        player.pop("current_district", None)
        player.setdefault("name", "Без имени")
        player.setdefault("caste", "Сальхов")
        player.setdefault("reputation", 0)
        player.setdefault("inventory", {})
        player.setdefault("last_gacha_date", None)
        player.setdefault("last_night_race_friday", None)
        player.setdefault("level", 1)
        player.setdefault("exp", 0)
        player.setdefault("hp", 100)
        player.setdefault("money", 500)
        player.setdefault("strength", 1)
        player.setdefault("agility", 1)
        player.setdefault("stamina", 1)
        if not isinstance(player.get("cars"), list): player["cars"] = []
        player.setdefault("active_car", None)
        player.setdefault("active_race_id", None)
        player.setdefault("cosmetics", {})

        for car in player["cars"]:
            if not isinstance(car, dict): continue
            car.setdefault("name", "Неизвестный автомобиль")
            car.setdefault("car_id", uuid.uuid4().hex)
            car.setdefault("equipped_items", [])
            if not isinstance(car.get("equipped_items"), list): car["equipped_items"] = []
            car.setdefault("level", 1)
            car.setdefault("exp", 0)
            car.setdefault("speed", 1)
            car.setdefault("handling", 1)
            car.setdefault("durability", 100)
            try:
                car["speed"] = max(0, min(13, int(car["speed"])))
                car["handling"] = max(0, min(13, int(car["handling"])))
            except (TypeError, ValueError):
                car["speed"] = 1
                car["handling"] = 1

        active_car = player["active_car"]
        if active_car is not None:
            if not isinstance(active_car, int) or isinstance(active_car, bool) or active_car < 0 or active_car >= len(player["cars"]) or not isinstance(player["cars"][active_car], dict):
                player["active_car"] = None

        normalized_players[player_id] = player

    PLAYERS = normalized_players

    for player in PLAYERS.values():
        for car in player.get("cars", []):
            if isinstance(car, dict):
                try:
                    durability_bonus = get_car_equipment_bonuses(car)["durability"]
                    car["durability"] = max(0, min(MAX_CAR_DURABILITY - durability_bonus, int(car.get("durability", 100))))
                except (TypeError, ValueError):
                    car["durability"] = 100
    save_all_players()

CARS_BY_CASTE = {
    "Сальхов": [
        {"name": "Ferrari GTC4Lusso", "price": 700, "speed": 9, "handling": 5, "durability": 100},
        {"name": "Dodge Challenger SRT Hellcat", "price": 600, "speed": 8, "handling": 6, "durability": 100},
        {"name": "McLaren 650S", "price": 650, "speed": 8, "handling": 7, "durability": 100},
        {"name": "Chevrolet Corvette Z06", "price": 700, "speed": 7, "handling": 8, "durability": 100},
        {"name": "Lamborghini Huracán EVO Spyder", "price": 650, "speed": 8, "handling": 5, "durability": 100}
    ],
    "Аксель": [
        {"name": "Chevrolet Corvette C5", "price": 400, "speed": 5, "handling": 7, "durability": 100},
        {"name": "Ford Mustang S197 5.4L V8", "price": 400, "speed": 4, "handling": 8, "durability": 100},
        {"name": "Dodge Viper SR1", "price": 450, "speed": 6, "handling": 6, "durability": 100},
        {"name": "Chevrolet Camaro SS 2015", "price": 450, "speed": 7, "handling": 4, "durability": 100},
        {"name": "Porsche Cayman GT4 (981)", "price": 550, "speed": 6, "handling": 8, "durability": 100}
    ]
}

PREMIUM_CARS = [
    {"name": "Ferrari Daytona", "price": 5000, "speed": 20, "handling": 18, "durability": 200, "premium": True},
    {"name": "Dodge Demon", "price": 5000, "speed": 16, "handling": 22, "durability": 200, "premium": True},
    {"name": "Mazda RX-7", "price": 5000, "speed": 19, "handling": 19, "durability": 200, "premium": True},
    {"name": "Mclaren W1", "price": 5000, "speed": 21, "handling": 17, "durability": 200, "premium": True},
    {"name": "Mercedes-benz GLC", "price": 5000, "speed": 15, "handling": 23, "durability": 200, "premium": True},
    {"name": "Mercedes AMG one", "price": 5000, "speed": 23, "handling": 15, "durability": 200, "premium": True},
    {"name": "Pagani Huayra", "price": 5000, "speed": 18, "handling": 20, "durability": 200, "premium": True},
]

def get_premium_cars():
    return [car.copy() for car in PREMIUM_CARS]

CARS = CARS_BY_CASTE["Сальхов"] + CARS_BY_CASTE["Аксель"]

def get_cars_for_caste(caste):
    return [car.copy() for car in CARS_BY_CASTE.get(caste, [])]

if __name__ == "__main__":
    load_players()
    load_gangs()
    # Консольный режим отключен, так как игра работает через ВК-бота.
    print("Игра запущена в режиме библиотеки для ВК-бота. Запустите vk_bot.py")

def sell_car_vk(player, car_number):
    """Продает машину из гаража за 50% от её初始 стоимости."""
    cars = player.get("cars", [])
    if not cars:
        return "У вас пока нет машин."

    try:
        index = int(str(car_number).strip()) - 1
    except (TypeError, ValueError):
        return "Укажите номер машины. Например: продать машину 1"

    if index < 0 or index >= len(cars):
        return "Машины с таким номером нет в гараже."

    car = cars[index]
    car_name = car.get("name", "Неизвестный автомобиль")

    # Ищем初始 цену машины в каталоге
    catalog = get_cars_for_caste(player.get("caste", "Сальхов"))
    initial_price = 0
    for c in catalog:
        if c["name"] == car_name:
            initial_price = c["price"]
            break

    if initial_price == 0:
        return "Не удалось определить стоимость этой машины."

    sale_price = initial_price // 2

    # Удаляем машину
    cars.pop(index)
    
    # Если удалили активную, сбрасываем активную или ставим первую попавшуюся
    if player.get("active_car") == index:
        player["active_car"] = 0 if cars else None
    elif isinstance(player.get("active_car"), int) and player["active_car"] > index:
        player["active_car"] -= 1

    player["money"] = player.get("money", 0) + sale_price
    
    # Сохраняем
    save_player(player)

    return (
        f"МАШИНА ПРОДАНА!\n\n"
        f"Автомобиль: {car_name}\n"
        f"Получено: +{sale_price} $\n"
        f"Остаток денег: {player['money']} $"
    )
