import json
import os
import uuid
import random
from datetime import datetime, timedelta, timezone


RACES_FILE = "races.json"

MAX_PARTICIPANTS = 6
MAX_ROUNDS = 5
MIN_PARTICIPANTS = 2

def check_aksel_cars(player, race_type):
    """Проверяет, есть ли у Сальхова 2 машины для участия в ночной гонке."""
    if player.get("caste") == "Сальхов" and race_type == "illegal":
        cars = player.get("cars", [])
        if len(cars) < 2:
            return "Для участия в ночных (нелегальных) гонках лиги Сальхов необходимо иметь минимум 2 автомобиля в гараже."
    return None

MIN_RACE_DURABILITY = 10
MAX_CAR_DURABILITY = 200


#          ДОРОЖНЫЕ СИТУАЦИИ

TRACK_EVENTS = [
    {
        "name": "Длинная прямая",
        "description": "Впереди длинный прямой участок. Есть возможность ускориться.",
        "bonuses": {
            "рывок": 4,
            "ровный темп": 1,
            "осторожный ход": -2
        }
    },
    {
        "name": "Крутой поворот",
        "description": "Впереди крутой поворот. Важно сохранить контроль над машиной.",
        "bonuses": {
            "рывок": -3,
            "ровный темп": 1,
            "осторожный ход": 4
        }
    },
    {
        "name": "Связка поворотов",
        "description": "Впереди несколько поворотов подряд. Потребуется точность.",
        "bonuses": {
            "рывок": -1,
            "ровный темп": 4,
            "осторожный ход": 1
        }
    },
    {
        "name": "Скользкая дорога",
        "description": "Покрытие стало скользким. Лучше не торопиться.",
        "bonuses": {
            "рывок": -4,
            "ровный темп": 1,
            "осторожный ход": 4
        }
    },
    {
        "name": "Широкий скоростной участок",
        "description": "Впереди широкий участок трассы, позволяющий поддерживать высокую скорость.",
        "bonuses": {
            "рывок": 3,
            "ровный темп": 2,
            "осторожный ход": -1
        }
    },
    {
        "name": "Гравийный участок",
        "description": "На дороге гравий. Резкие манёвры могут привести к потере контроля.",
        "bonuses": {
            "рывок": -2,
            "ровный темп": 2,
            "осторожный ход": 1
        }
    },
    {
        "name": "Затяжной подъём",
        "description": "Впереди длинный подъём. Важно поддерживать стабильный темп.",
        "bonuses": {
            "рывок": -2,
            "ровный темп": 3,
            "осторожный ход": 1
        }
    },
    {
        "name": "Крутой спуск",
        "description": "Дорога резко уходит вниз. Можно набрать скорость, но важно контролировать автомобиль.",
        "bonuses": {
            "рывок": 3,
            "ровный темп": 1,
            "осторожный ход": -1
        }
    },
    {
        "name": "Боковой ветер",
        "description": "Сильный боковой ветер мешает удерживать выбранную траекторию.",
        "bonuses": {
            "рывок": -3,
            "ровный темп": 1,
            "осторожный ход": 2
        }
    },
    {
        "name": "Дорожные работы",
        "description": "На участке ведутся дорожные работы. Пространство для манёвров ограничено.",
        "bonuses": {
            "рывок": -4,
            "ровный темп": 1,
            "осторожный ход": 3
        }
    },
    {
        "name": "Неровное покрытие",
        "description": "На дороге выбоины и неровности. Агрессивный темп повышает риск повреждений.",
        "bonuses": {
            "рывок": -3,
            "ровный темп": 1,
            "осторожный ход": 3
        }
    }
]


def set_round_event(race):

    event = random.choice(TRACK_EVENTS)

    race["round_event"] = {
        "name": event["name"],
        "description": event["description"],
        "bonuses": event["bonuses"].copy()
    }


#          ПОВРЕЖДЕНИЯ МАШИН

DAMAGE_RULES = {
    "Длинная прямая": {"рывок": 0, "ровный темп": 0, "осторожный ход": 0},
    "Крутой поворот": {"рывок": 8, "ровный темп": 0, "осторожный ход": 0},
    "Связка поворотов": {"рывок": 3, "ровный темп": 0, "осторожный ход": 0},
    "Скользкая дорога": {"рывок": 12, "ровный темп": 2, "осторожный ход": 0},
    "Широкий скоростной участок": {"рывок": 3, "ровный темп": 0, "осторожный ход": 0},
    "Гравийный участок": {"рывок": 6, "ровный темп": 2, "осторожный ход": 0},
    "Затяжной подъём": {"рывок": 0, "ровный темп": 0, "осторожный ход": 0},
    "Крутой спуск": {"рывок": 5, "ровный темп": 1, "осторожный ход": 0},
    "Боковой ветер": {"рывок": 4, "ровный темп": 0, "осторожный ход": 0},
    "Дорожные работы": {"рывок": 4, "ровный темп": 0, "осторожный ход": 0},
    "Неровное покрытие": {"рывок": 6, "ровный темп": 2, "осторожный ход": 0}
}


#          СОХРАНЕНИЕ ГОНОК

def save_races(races):
    with open(RACES_FILE, "w", encoding="utf-8") as file:
        json.dump(races, file, ensure_ascii=False, indent=4)


def load_races():
    if not os.path.exists(RACES_FILE):
        return []
    try:
        with open(RACES_FILE, "r", encoding="utf-8") as file:
            races = json.load(file)
    except (json.JSONDecodeError, OSError):
        print("\nНе удалось прочитать файл races.json.")
        return []

    if not isinstance(races, list):
        print("\nФайл races.json имеет неправильную структуру.")
        return []

    valid_races = []
    for race in races:
        if not isinstance(race, dict):
            continue
        participants = race.get("participants")
        if not isinstance(participants, list):
            continue

        valid_participants = []
        for participant in participants:
            if not isinstance(participant, dict):
                continue
            if not participant.get("player_id"):
                continue
            if not isinstance(participant.get("car"), dict):
                continue

            participant.setdefault("player_name", "Неизвестный игрок")
            participant.setdefault("action", None)
            participant.setdefault("round_points", 0)
            participant.setdefault("total_points", 0)

            participant["car"].setdefault("name", "Неизвестный автомобиль")
            participant["car"].setdefault("speed", 0)
            participant["car"].setdefault("handling", 0)
            participant["car"].setdefault("level", 1)
            participant["car"].setdefault("durability", 100)
            participant["car"].setdefault("exp", 0)

            valid_participants.append(participant)

        if not valid_participants:
            continue

        race["participants"] = valid_participants
        race.setdefault("id", str(uuid.uuid4())[:6])
        race.setdefault("creator_id", None)
        race.setdefault("creator_name", "Неизвестно")
        race.setdefault("status", "waiting")
        race.setdefault("round", 0)
        race.setdefault("max_rounds", MAX_ROUNDS)
        race.setdefault("results", [])
        race.setdefault("rewards_given", False)
        race.setdefault("round_event", None)
        race.setdefault("race_type", "normal")

        if not isinstance(race["results"], list):
            race["results"] = []
        if not isinstance(race["max_rounds"], int) or race["max_rounds"] < 1:
            race["max_rounds"] = MAX_ROUNDS
        if not isinstance(race["round"], int) or race["round"] < 0:
            race["round"] = 0

        valid_races.append(race)

    return valid_races


def generate_race_id(races):
    existing_ids = {race.get("id") for race in races}
    while True:
        race_id = str(uuid.uuid4())[:6]
        if race_id not in existing_ids:
            return race_id


def find_race(races, race_id):
    for race in races:
        if race.get("id") == race_id:
            return race
    return None


def find_participant(race, player_id):
    for participant in race.get("participants", []):
        if participant.get("player_id") == player_id:
            return participant
    return None


def get_player_races(player):
    races = load_races()
    result = []
    for race in races:
        for participant in race["participants"]:
            if participant.get("player_id") == player["id"]:
                result.append(race)
                break
    return result


def set_active_race(player, race_id, save_callback):
    player["active_race_id"] = race_id
    save_callback(player)


def select_active_race(player, save_callback):
    player_races = get_player_races(player)
    if not player_races:
        print("\nУ Вас пока нет гонок.")
        return None
    if len(player_races) == 1:
        race = player_races[0]
        set_active_race(player, race["id"], save_callback)
        return race

    print("\nВАШИ ГОНОЧНЫЕ СЕССИИ")
    for i, race in enumerate(player_races, start=1):
        print(f"{i}. Гонка {race['id']} | Статус: {race['status']} | Раунд: {race['round']}/{race['max_rounds']}")
        if race.get("race_type") == "leadership":
            print("   Тип: вызов лидера")
        elif race.get("race_type") == "leadership_election":
            print("   Тип: выборы лидера")
        else:
            print("   Тип: обычная гонка")

    try:
        choice = int(input("\nВыберите гонку: "))
    except ValueError:
        print("Нужно ввести число.")
        return None
    if choice < 1 or choice > len(player_races):
        print("Неверный номер.")
        return None

    race = player_races[choice - 1]
    set_active_race(player, race["id"], save_callback)
    return race


def make_participant(player, car):
    """Создаёт гоночную копию машины с фактическими бонусами экипировки."""
    def _safe_int(value, default):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    race_car = car.copy()
    equipped = car.get("equipped_items", [])
    if not isinstance(equipped, list):
        equipped = []

    import gacha
    catalog = {item["id"]: item for item in gacha.ITEMS}
    bonuses = {"speed": 0, "handling": 0, "durability": 0}
    for entry in equipped:
        if not isinstance(entry, dict):
            continue
        item = catalog.get(entry.get("item_id"))
        if item and item.get("stat") in bonuses:
            bonus = _safe_int(item.get("bonus", 0), 0)
            if item["stat"] == "durability":
                bonus = _safe_int(entry.get("durability_bonus_applied", bonus), bonus)
            bonuses[item["stat"]] += max(0, bonus)

    base_durability = max(0, min(MAX_CAR_DURABILITY, _safe_int(car.get("durability", 100), 100)))
    effective_durability = min(MAX_CAR_DURABILITY, base_durability + bonuses["durability"])
    race_car["speed"] = min(13, max(0, _safe_int(car.get("speed", 1), 1) + bonuses["speed"]))
    race_car["handling"] = min(13, max(0, _safe_int(car.get("handling", 1), 1) + bonuses["handling"]))
    race_car["durability"] = effective_durability
    race_car["_base_durability"] = base_durability
    race_car["_last_effective_durability"] = effective_durability

    return {
        "player_id": player["id"],
        "player_name": player["name"],
        "car": race_car,
        "action": None,
        "round_points": 0,
        "total_points": 0
    }


def car_race_error(car):
    if car is None:
        return "Сначала приобретите автомобиль и выберите его активным."
    durability = make_participant({"id": "", "name": ""}, car)["car"].get("durability", 100)
    if durability <= 0:
        return "Ваша машина сломана. Отремонтируйте её, прежде чем участвовать в гонках."
    if durability < MIN_RACE_DURABILITY:
        return f"Для участия в гонке нужно минимум {MIN_RACE_DURABILITY} прочности. Сейчас: {durability}. Напишите «ремонт»."
    return None


def get_active_car(player):
    cars = player.get("cars", [])
    if not isinstance(cars, list) or not cars:
        return None
    active_index = player.get("active_car")
    if not isinstance(active_index, int) or isinstance(active_index, bool):
        return None
    if active_index < 0 or active_index >= len(cars):
        return None
    car = cars[active_index]
    if not isinstance(car, dict):
        return None
    return car


def create_race(player, save_callback):
    active_car = get_active_car(player)
    error = car_race_error(active_car)
    if error:
        print("\n" + error)
        return

    races = load_races()
    race = {
        "id": generate_race_id(races),
        "creator_id": player["id"],
        "creator_name": player["name"],
        "status": "waiting",
        "round": 0,
        "max_rounds": MAX_ROUNDS,
        "participants": [make_participant(player, active_car)],
        "results": [],
        "rewards_given": False,
        "round_event": None,
        "race_type": "legal" if player.get("caste") == "Сальхов" else "illegal",
        "caste": player.get("caste", "Сальхов")
    }
    races.append(race)
    save_races(races)
    set_active_race(player, race["id"], save_callback)

    print("\nГОНОЧНАЯ СЕССИЯ СОЗДАНА")
    print("ID гонки:", race["id"])
    print("Создатель:", player["name"])
    print("Автомобиль:", active_car["name"])
    print("Ожидаем второго участника.")


def create_leadership_race(challenger, leader, gang_id, save_callback):
    challenger_car = get_active_car(challenger)
    leader_car = get_active_car(leader)

    challenger_error = car_race_error(challenger_car)
    if challenger_error:
        print("\nУ претендента: " + challenger_error)
        return False
    leader_error = car_race_error(leader_car)
    if leader_error:
        print("\nУ лидера: " + leader_error)
        return False

    races = load_races()
    race = {
        "id": generate_race_id(races),
        "creator_id": challenger["id"],
        "creator_name": challenger["name"],
        "status": "running",
        "round": 1,
        "max_rounds": MAX_ROUNDS,
        "participants": [
            make_participant(challenger, challenger_car),
            make_participant(leader, leader_car)
        ],
        "results": [],
        "rewards_given": False,
        "round_event": None,
        "race_type": "leadership",
        "gang_id": gang_id,
        "challenger_id": challenger["id"],
        "leader_id": leader["id"]
    }
    set_round_event(race)
    races.append(race)
    save_races(races)
    set_active_race(challenger, race["id"], save_callback)
    set_active_race(leader, race["id"], save_callback)

    print("\nВЫЗОВ ЛИДЕРА")
    print("ID гонки:", race["id"])
    print("Претендент:", challenger["name"])
    print("Действующий лидер:", leader["name"])
    print("Автомобили:", challenger_car["name"], "и", leader_car["name"])
    print("\nГонка автоматически началась!")
    print("Первый раунд открыт.")
    return True


def create_leadership_election_race(candidates, gang_id, save_callback):
    if len(candidates) < MIN_PARTICIPANTS:
        print("\nДля выборов нужны минимум два кандидата.")
        return False
    if len(candidates) > MAX_PARTICIPANTS:
        print("\nСлишком много кандидатов.")
        return False

    participants = []
    for candidate in candidates:
        active_car = get_active_car(candidate)
        error = car_race_error(active_car)
        if error:
            print(f"\nУ кандидата {candidate['name']}: {error}")
            print("Выборы не начались.")
            return False
        participants.append(make_participant(candidate, active_car))

    races = load_races()
    race = {
        "id": generate_race_id(races),
        "creator_id": candidates[0]["id"],
        "creator_name": candidates[0]["name"],
        "status": "running",
        "round": 1,
        "max_rounds": MAX_ROUNDS,
        "participants": participants,
        "results": [],
        "rewards_given": False,
        "round_event": None,
        "race_type": "leadership_election",
        "gang_id": gang_id,
        "candidate_ids": [candidate["id"] for candidate in candidates]
    }
    set_round_event(race)
    races.append(race)
    save_races(races)
    for candidate in candidates:
        set_active_race(candidate, race["id"], save_callback)

    print("\nВЫБОРЫ НОВОГО ЛИДЕРА")
    print("ID гонки:", race["id"])
    print("Количество кандидатов:", len(candidates))
    print("\nУчастники:")
    for participant in participants:
        print("-", participant["player_name"], "|", participant["car"]["name"])
    print("\nГонка автоматически началась!")
    print("Первый раунд открыт.")
    return True


def show_races():
    races = load_races()
    print("\nСПИСОК ГОНОК")
    if not races:
        print("Гонок пока нет.")
        return
    for race in races:
        print("\nID:", race["id"])
        print("Создатель:", race.get("creator_name", "Неизвестно"))
        print("Статус:", race["status"])
        print("Участники:", len(race["participants"]), "/", MAX_PARTICIPANTS)
        print("Раунд:", race["round"], "/", race["max_rounds"])
        if race.get("race_type") == "leadership":
            print("Тип гонки: борьба за лидерство")
        elif race.get("race_type") == "leadership_election":
            print("Тип гонки: выборы нового лидера")
        else:
            print("Тип гонки: обычная")


def join_race(player, save_callback):
    active_car = get_active_car(player)
    error = car_race_error(active_car)
    if error:
        print(error)
        return

    races = load_races()
    print("\nПРИСОЕДИНЕНИЕ К ГОНКЕ")
    race_id = input("Введите ID гонки: ").strip()
    race = find_race(races, race_id)

    if race is None:
        print("Гонка не найдена.")
        return
    if race["status"] != "waiting":
        print("Эта гонка уже началась или завершилась.")
        return
    if race.get("race_type") in ("leadership", "leadership_election"):
        print("К лидерской гонке нельзя присоединиться.")
        return

    expected_type = "legal" if player.get("caste", "Сальхов") == "Сальхов" else "illegal"
    existing_type = race.get("race_type", "legal")
    if existing_type == "normal":
        existing_type = "legal"
    if existing_type != expected_type:
        print("Эта гонка предназначена для другой лиги.")
        return
    if len(race["participants"]) >= MAX_PARTICIPANTS:
        print("В гонке уже максимальное количество участников.")
        return
    if find_participant(race, player["id"]):
        print("Вы уже участвуете в этой гонке.")
        return

    race["participants"].append(make_participant(player, active_car))
    save_races(races)
    set_active_race(player, race["id"], save_callback)

    print("\nВы присоединились к гонке!")
    print("ID гонки:", race["id"])
    print("Автомобиль:", active_car["name"])


def start_race(player, save_callback):
    selected_race = select_active_race(player, save_callback)
    if selected_race is None:
        return
    races = load_races()
    race = find_race(races, selected_race["id"])

    if race is None:
        print("Гонка не найдена.")
        return
    if race.get("race_type") in ("leadership", "leadership_election"):
        print("Эта лидерская гонка запускается автоматически.")
        return
    if race["creator_id"] != player["id"]:
        print("Начать гонку может только её создатель.")
        return
    if race["status"] != "waiting":
        print("Эта гонка уже началась или завершилась.")
        return
    if len(race["participants"]) < MIN_PARTICIPANTS:
        print("Для начала гонки нужно минимум два участника.")
        return

    for participant in race.get("participants", []):
        if car_race_error(participant.get("car")):
            print(f"Гонка не может начаться: у {participant.get('player_name', 'участника')} прочность автомобиля ниже допустимого минимума. Требуется минимум 10.")
            return

    race["status"] = "running"
    race["round"] = 1
    set_round_event(race)
    save_races(races)

    print("\nГОНОКА НАЧАЛАСЬ")
    print("Количество участников:", len(race["participants"]))
    print("Количество раундов:", race["max_rounds"])
    print("\nПервый раунд открыт!")


def choose_action(player, save_callback, reward_callback, damage_callback):
    selected_race = select_active_race(player, save_callback)
    if selected_race is None:
        return
    races = load_races()
    race = find_race(races, selected_race["id"])

    if race is None:
        print("Гонка не найдена.")
        return
    if race["status"] != "running":
        print("Эта гонка сейчас не проводится.")
        return

    participant = find_participant(race, player["id"])
    if participant is None:
        print("Вы не участвуете в этой гонке.")
        return
    if participant.get("action") is not None:
        print("Вы уже выбрали действие в этом раунде.")
        return

    print("\nВЫБОР ДЕЙСТВИЯ")
    event = race.get("round_event")
    if event is not None:
        print("\nСИТУАЦИЯ НА ТРАССЕ:")
        print(event.get("name", "Неизвестный участок"))
        print(event.get("description", ""))

    print("\n1. Рывок")
    print("2. Ровный темп")
    print("3. Осторожный ход")
    choice = input("\nВыберите действие: ").strip()

    actions = {"1": "рывок", "2": "ровный темп", "3": "осторожный ход"}
    if choice not in actions:
        print("Неверный выбор.")
        return

    participant["action"] = actions[choice]
    save_races(races)
    print("\nВы выбрали действие:", participant["action"])
    check_round(race["id"], reward_callback, damage_callback)


def check_round(race_id, reward_callback, damage_callback):
    races = load_races()
    race = find_race(races, race_id)
    if race is None or race["status"] != "running":
        return

    for participant in race["participants"]:
        if participant.get("disqualified"):
            continue
        if participant.get("action") is None:
            print("\nОжидаем выбор участника:", participant["player_name"])
            return

    calculate_round(race, reward_callback, damage_callback)
    save_races(races)


def finish_leadership_race(race):
    eligible = [p for p in race.get("results", []) if not p.get("disqualified")]
    if not eligible:
        print("\nОба участника дисквалифицированы. Лидерство не меняется.")
        from gangs import finish_leadership_challenge
        finish_leadership_challenge(race.get("gang_id"))
        return

    if len(eligible) == 1:
        winner = eligible[0]
        loser = next((p for p in race.get("results", []) if p.get("disqualified")), None)
    else:
        winner = eligible[0]
        loser = eligible[1]

    if loser and not loser.get("disqualified") and winner["total_points"] == loser["total_points"]:
        print("\nНичья! Действующий лидер сохраняет свою должность.")
        from gangs import finish_leadership_challenge
        finish_leadership_challenge(race.get("gang_id"))
        return

    if winner["player_id"] == race.get("leader_id"):
        print("\nДействующий лидер победил и сохранил свою должность.")
        from gangs import finish_leadership_challenge
        finish_leadership_challenge(race.get("gang_id"))
        return

    from gangs import change_gang_leader
    success = change_gang_leader(race.get("gang_id"), winner["player_id"], loser["player_id"])
    if success:
        print("\nНовый лидер банды определён по итогам гонки!")
    else:
        from gangs import finish_leadership_challenge
        finish_leadership_challenge(race.get("gang_id"))


def finish_leadership_election(race):
    from gangs import find_gang, save_gangs
    gang = find_gang(race.get("gang_id"))

    if gang is None:
        print("\nБанда не найдена. Не удалось завершить выборы.")
        return

    eligible_results = [p for p in race.get("results", []) if not p.get("disqualified")]
    if not eligible_results:
        print("\nВсе кандидаты дисквалифицированы. Выборы будут открыты заново.")
        gang["election_race_active"] = False
        gang["election_open"] = True
        gang["election_candidates"] = []
        save_gangs()
        print("Выдвижение кандидатур открыто заново.")
        return

    winner = eligible_results[0]
    top_score = winner["total_points"]
    tied_candidates = [p for p in eligible_results if p["total_points"] == top_score]

    if len(tied_candidates) > 1:
        print("\nНИЧЬЯ НА ВЫБОРАХ")
        print("Несколько кандидатов набрали одинаковое количество очков.")
        print("Новый лидер пока не выбран.")
        gang["leader"] = None
        gang["election_open"] = True
        gang["election_race_active"] = False
        gang["election_candidates"] = []
        save_gangs()
        print("\nВыдвижение кандидатур открыто заново.")
        print("Участники могут снова выдвинуть свои кандидатуры.")
        return

    print("\nПОБЕДИТЕЛЬ ВЫБОРОВ")
    print("Победитель:", winner["player_name"])

    from gangs import complete_leadership_election
    success = complete_leadership_election(race.get("gang_id"), winner["player_id"])

    if success:
        print("\nПобедитель назначен новым лидером банды!")
    else:
        print("\nНе удалось назначить нового лидера.")
        gang["election_race_active"] = False
        gang["election_open"] = True
        gang["election_candidates"] = []
        save_gangs()


def calculate_round(race, reward_callback, damage_callback):
    print("\nРЕЗУЛЬТАТЫ РАУНДА")
    event = race.get("round_event") or {}
    print("\nСитуация на трассе:", event.get("name", "Обычный участок"))

    for participant in race["participants"]:
        if participant.get("disqualified"):
            continue

        car = participant["car"]
        action = participant["action"]
        event_name = event.get("name", "Обычный участок")
        damage = DAMAGE_RULES.get(event_name, {}).get(action, 0)

        if damage > 0:
            car["durability"] = max(0, car.get("durability", 100) - damage)
            print(f"Повреждения автомобиля {participant['player_name']}: -{damage} прочности")
        else:
            print(f"Автомобиль {participant['player_name']} прошёл участок без повреждений.")

        if car.get("durability", 100) <= 0:
            participant["disqualified"] = True
            participant["round_points"] = 0
            print(f"\nДИСКВАЛИФИКАЦИЯ: {participant['player_name']} — машина сломана!")
            continue

        speed = car.get("speed", 0)
        handling = car.get("handling", 0)
        level = car.get("level", 1)
        dice = random.randint(1, 6)

        if action == "рывок":
            points = speed * 2 + dice
        elif action == "ровный темп":
            points = speed + handling + dice
        elif action == "осторожный ход":
            points = handling * 2 + dice
        else:
            points = dice

        points += level - 1
        event_bonus = event.get("bonuses", {}).get(action, 0)
        points += event_bonus

        participant["round_points"] = points
        participant["total_points"] += points

        print("\nУчастник:", participant["player_name"])
        print("Машина:", car["name"])
        print("Действие:", action)
        print("Прочность автомобиля:", car["durability"])
        print("Результат броска:", dice)
        print("Бонус дорожной ситуации:", event_bonus)
        print("Очки за раунд:", points)
        print("Общие очки:", participant["total_points"])

    damage_callback(race)

    participants = sorted(
        race["participants"],
        key=lambda p: (not p.get("disqualified", False), p["total_points"]),
        reverse=True
    )

    print("\nТЕКУЩИЕ ПОЗИЦИИ")
    print(f"{'Место':<8}{'Игрок':<20}{'Автомобиль':<20}{'Раунд':<10}{'Всего':<10}")
    for place, participant in enumerate(participants, start=1):
        print(
            f"{place:<8}"
            f"{participant['player_name']:<20}"
            f"{participant['car']['name']:<20}"
            f"{participant['round_points']:<10}"
            f"{participant['total_points']:<10}"
        )

    active_participants = [p for p in race["participants"] if not p.get("disqualified", False)]

    if race["round"] >= race["max_rounds"] or len(active_participants) <= 1:
        race["status"] = "finished"
        race["results"] = sorted(
            race["participants"],
            key=lambda p: (not p.get("disqualified", False), p["total_points"]),
            reverse=True
        )
        print("\nГОНОКА ЗАВЕРШЕНА")
        show_results(race)
        damage_callback(race)

        race_type = race.get("race_type", "normal")
        if race_type == "leadership":
            finish_leadership_race(race)
        elif race_type == "leadership_election":
            finish_leadership_election(race)
        else:
            if not race.get("rewards_given", False):
                reward_callback(race)
                race["rewards_given"] = True
        return

    race["round"] += 1
    for participant in race["participants"]:
        participant["action"] = None
        participant["round_points"] = 0
    set_round_event(race)

    print("\nСледующий раунд:", race["round"])
    print("Участники могут выбирать новые действия.")
    print("\nНовая ситуация на трассе:")
    print(race["round_event"]["name"])
    print(race["round_event"]["description"])


def show_results(race):
    participants = sorted(
        race["participants"],
        key=lambda p: (not p.get("disqualified", False), p["total_points"]),
        reverse=True
    )
    print("\nИТОГОВАЯ ТАБЛИЦА")
    for place, participant in enumerate(participants, start=1):
        print(f"{place} место — {participant['player_name']} | {participant['car']['name']} | {participant['total_points']} очков")
    if participants:
        print("\nПобедитель:", participants[0]["player_name"])


def show_current_standings(player, save_callback):
    selected_race = select_active_race(player, save_callback)
    if selected_race is None:
        return
    races = load_races()
    race = find_race(races, selected_race["id"])
    if race is None:
        print("Гонка не найдена.")
        return

    print("\nТЕКУЩИЕ ПОЗИЦИИ")
    participants = sorted(
        race["participants"],
        key=lambda p: (not p.get("disqualified", False), p["total_points"]),
        reverse=True
    )
    for place, participant in enumerate(participants, start=1):
        print(f"{place} место — {participant['player_name']} | {participant['car']['name']} | {participant['total_points']} очков")

    if race["status"] == "finished":
        print("\nГонка уже завершена.")
    else:
        print("\nРаунд:", race["round"], "/", race["max_rounds"])


def race_menu(player, save_callback, reward_callback, damage_callback):
    while True:
        print("\nГОНОЧНОЕ МЕНЮ")
        print("1. Создать гонку")
        print("2. Посмотреть список гонок")
        print("3. Присоединиться к гонке")
        print("4. Начать гонку")
        print("5. Выбрать действие")
        print("6. Посмотреть результаты")
        print("7. Назад")
        print("8. Текущие позиции")

        choice = input("\nВыберите действие: ").strip()

        if choice == "1":
            create_race(player, save_callback)
        elif choice == "2":
            show_races()
        elif choice == "3":
            join_race(player, save_callback)
        elif choice == "4":
            start_race(player, save_callback)
        elif choice == "5":
            choose_action(player, save_callback, reward_callback, damage_callback)
        elif choice == "6":
            race = select_active_race(player, save_callback)
            if race is not None:
                races = load_races()
                race = find_race(races, race["id"])
                if race is not None:
                    show_results(race)
        elif choice == "7":
            break
        elif choice == "8":
            show_current_standings(player, save_callback)
        else:
            print("Неверный выбор.")


def create_race_vk(player, save_callback):
    active_car = get_active_car(player)
    error = car_race_error(active_car)
    if error:
        return error
    race_type = "legal" if player.get("caste") == "Сальхов" else "illegal"
    aksel_error = check_aksel_cars(player, race_type)
    if aksel_error:
        return aksel_error

    races = load_races()
    race = {
        "id": generate_race_id(races),
        "creator_id": player["id"],
        "creator_name": player["name"],
        "status": "waiting",
        "round": 0,
        "max_rounds": MAX_ROUNDS,
        "participants": [make_participant(player, active_car)],
        "results": [],
        "rewards_given": False,
        "round_event": None,
        "race_type": "legal" if player.get("caste") == "Сальхов" else "illegal",
        "caste": player.get("caste", "Сальхов")
    }
    races.append(race)
    save_races(races)
    set_active_race(player, race["id"], save_callback)

    race_label = "легальная гонка (Сальхов)" if race["race_type"] == "legal" else "нелегальная гонка (Аксель)"
    return (
        "ГОНОЧНАЯ СЕССИЯ СОЗДАНА\n\n"
        f"ID гонки: {race['id']}\n"
        f"Тип: {race_label}\n"
        f"Создатель: {player['name']}\n"
        f"Автомобиль: {active_car['name']}\n\n"
        "Ожидаем участников!\n"
        f"Чтобы присоединиться, напишите: присоединиться {race['id']}"
    )


MOSCOW_TIMEZONE = timezone(timedelta(hours=3))

def _moscow_now():
    return datetime.now(MOSCOW_TIMEZONE)

def _friday_slot_key(now=None):
    current = now or _moscow_now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=MOSCOW_TIMEZONE)
    else:
        current = current.astimezone(MOSCOW_TIMEZONE)
    if current.weekday() != 4:
        return None
    return current.date().isoformat()

def _normalized_race_type(race):
    race_type = race.get("race_type", "normal")
    return "legal" if race_type == "normal" else race_type

def _player_can_join_race(player, race, now=None):
    if race.get("status") != "waiting":
        return False
    if race.get("race_type") in ("leadership", "leadership_election"):
        return False
    participants = race.get("participants", [])
    if len(participants) >= MAX_PARTICIPANTS:
        return False
    if find_participant(race, player.get("id")):
        return False

    race_type = _normalized_race_type(race)
    caste = player.get("caste", "Сальхов")

    if caste == "Сальхов":
        if race_type == "legal":
            return True
        if race_type == "illegal":
            friday_key = _friday_slot_key(now)
            return friday_key is not None and player.get("last_night_race_friday") != friday_key
        return False
    if caste == "Аксель":
        return race_type == "illegal"
    return False


def list_races_vk(player):
    if player is None:
        return "Сначала создайте или выберите персонажа."
        
    races = load_races()
    # Берем все гонки со статусом waiting (ожидание)
    waiting_races = [r for r in races if r.get("status") == "waiting"]

    if not waiting_races:
        return "ОТКРЫТЫЕ ГОНКИ\n\nСейчас нет доступных гонок."

    result = "ОТКРЫТЫЕ ГОНКИ\n\n"
    displayed_count = 1

    for race in waiting_races:
        # Пропускаем лидерские гонки, они не для общего списка
        if race.get("race_type") in ("leadership", "leadership_election"):
            continue

        race_type = _normalized_race_type(race)
        type_label = "Легальная гонка · Сальхов" if race_type == "legal" else "Нелегальная гонка · Аксель"
        
        creator_car = None
        for participant in race.get("participants", []):
            if participant.get("player_id") == race.get("creator_id"):
                creator_car = participant.get("car", {}).get("name")
                break

        # Проверяем, может ли игрок вступить (внутри есть проверка на лигу, пятницу и 2 машины)
        can_join = _player_can_join_race(player, race)
        is_participant = find_participant(race, player["id"]) is not None

        result += (
            f"{displayed_count}. {race.get('creator_name', 'Неизвестно')}\n"
            f"ID гонки: {race.get('id')}\n"
            f"Тип: {type_label}\n"
            f"Участники: {len(race.get('participants', []))}/{MAX_PARTICIPANTS}\n"
        )
        if creator_car:
            result += f"Автомобиль создателя: {creator_car}\n"

        if is_participant:
            result += "Статус: Вы уже участвуете в этой гонке\n\n"
        elif can_join:
            result += f"Присоединиться: присоединиться {race.get('id')}\n\n"
        else:
            result += "Статус: Недоступна для вас (не та лига, нет 2 машин или не пятница)\n\n"

        displayed_count += 1

    if displayed_count == 1:
        return "ОТКРЫТЫЕ ГОНКИ\n\nСейчас нет доступных гонок."

    return result.rstrip()


def join_race_vk(player, race_number, save_callback):
    active_car = get_active_car(player)
    error = car_race_error(active_car)
    if error:
        return error

    raw = str(race_number).strip()
    races = load_races()

    # Сначала пробуем как ID гонки (основной путь)
    race = find_race(races, raw)

    # Обратная совместимость: если ввели число — трактуем как номер в списке доступных
    if race is None:
        try:
            selected_number = int(raw)
        except (TypeError, ValueError):
            return "Укажите ID гонки из списка. Например: присоединиться a1b2c3"
        available_races = [r for r in races if _player_can_join_race(player, r)]
        if selected_number < 1 or selected_number > len(available_races):
            return "Гонки с таким ID/номером нет.\nНапишите «гонки», чтобы обновить список."
        race = available_races[selected_number - 1]

    if not _player_can_join_race(player, race):
        return "Эта гонка больше недоступна для присоединения.\nНапишите «гонки», чтобы обновить список."

    race_type = _normalized_race_type(race)
    aksel_error = check_aksel_cars(player, race_type)
    if aksel_error:
        return aksel_error
    friday_key = None

    if player.get("caste") == "Сальхов" and race_type == "illegal":
        friday_key = _friday_slot_key()
        if friday_key is None:
            return "Нелегальные гонки для Сальхов доступны только по пятницам по МСК."

    race["participants"].append(make_participant(player, active_car))
    save_races(races)
    
    if friday_key is not None:
        player["last_night_race_friday"] = friday_key
        save_callback(player)

    set_active_race(player, race["id"], save_callback)
    return (
        "Вы присоединились к гонке!\n\n"
        f"ID гонки: {race['id']}\n"
        f"Автомобиль: {active_car['name']}\n"
        f"Участников: {len(race['participants'])}/{MAX_PARTICIPANTS}"
    )


def start_race_vk(player, save_callback):
    race_id = player.get("active_race_id")
    if not race_id:
        return "У Вас нет выбранной гоночной сессии."
    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        return "Гонка не найдена."
    if race.get("race_type") not in ("normal", "legal", "illegal"):
        return "Лидерская гонка запускается автоматически."
    expected_type = "legal" if player.get("caste", "Сальхов") == "Сальхов" else "illegal"
    if race.get("race_type", "normal") not in (expected_type, "normal"):
        return "Запустить эту гонку может только её организатор из соответствующей лиги."
    if race["creator_id"] != player["id"]:
        return "Начать гонку может только её создатель."
    if race["status"] != "waiting":
        return "Эта гонка уже началась или завершилась."
    if len(race["participants"]) < MIN_PARTICIPANTS:
        return "Для начала гонки нужны минимум два участника."

    for participant in race.get("participants", []):
        if car_race_error(participant.get("car")):
            return f"Гонка не может начаться: у {participant.get('player_name', 'участника')} прочность автомобиля ниже допустимого минимума. Требуется минимум 10."

    race["status"] = "running"
    race["round"] = 1
    set_round_event(race)
    save_races(races)

    return (
        "ГОНОКА НАЧАЛАСЬ!\n\n"
        f"Участников: {len(race['participants'])}\n"
        f"Раундов: {race['max_rounds']}\n\n"
        f"Ситуация на трассе:\n"
        f"{race['round_event']['name']}\n"
        f"{race['round_event']['description']}\n\n"
        "Выбирайте действие:\nрывок\nровный темп\nосторожный ход"
    )

def get_race_status_vk(player):
    race_id = player.get("active_race_id")
    if not race_id:
        return "У Вас нет выбранной гоночной сессии."
    races = load_races()
    race = find_race(races, race_id)
    if race is None:
        return "Гонка не найдена."

    result = (
        "ГОНОЧНАЯ СЕССИЯ\n\n"
        f"Статус: {race['status']}\n"
        f"Раунд: {race['round']}/{race['max_rounds']}\n\n"
        "Участники:\n"
    )
    participants = sorted(
        race["participants"],
        key=lambda p: (not p.get("disqualified", False), p["total_points"]),
        reverse=True
    )
    for place, participant in enumerate(participants, start=1):
        action = participant.get("action") or "ещё не выбрано"
        dq_label = " [ДИСКВАЛИФИКАЦИЯ]" if participant.get("disqualified") else ""
        result += (
            f"\n{place}. {participant['player_name']}{dq_label}\n"
            f"Машина: {participant['car']['name']}\n"
            f"Очки: {participant['total_points']}\n"
            f"Действие: {action}\n"
        )

    event = race.get("round_event")
    if event and race["status"] == "running":
        result += f"\nСитуация на трассе:\n{event['name']}\n{event['description']}\n"
    if race["status"] == "waiting":
        result += "\nОжидаем начала гонки."
    elif race["status"] == "finished":
        result += "\nГонка завершена!"
    else:
        # ДОБАВЛЯЕМ ПОДСКАЗКУ, ЕСЛИ ГОНКА ИДЕТ
        result += (
            "\n\nДоступные действия:\n"
            "рывок\n"
            "ровный темп\n"
            "осторожный ход"
        )
    return result


def choose_action_vk(player, action, reward_callback, damage_callback):
    actions = ("рывок", "ровный темп", "осторожный ход")
    if action not in actions:
        return "Неизвестное действие.\n\nВыберите:\nрывок\nровный темп\nосторожный ход"

    race_id = player.get("active_race_id")
    if not race_id:
        return "У Вас нет выбранной гоночной сессии."

    races = load_races()
    race = find_race(races, race_id)
    if race is None:
        return "Гонка не найдена."
    if race["status"] != "running":
        return "Эта гонка сейчас не проводится."

    participant = find_participant(race, player["id"])
    if participant is None:
        return "Вы не участвуете в этой гонке."
    if participant.get("disqualified"):
        return "Ваш автомобиль сломан, поэтому Вы не можете продолжить гонку. Отремонтируйте машину перед следующей гонкой."
    if participant.get("action") is not None:
        all_chosen = all(p.get("action") is not None for p in race["participants"] if not p.get("disqualified"))
        if all_chosen:
            check_round(race["id"], reward_callback, damage_callback)
            return "Все участники сделали выбор. Переходим к следующему раунду..."
        return "Вы уже выбрали действие в этом раунде. Ожидаем остальных."

    participant["action"] = action
    save_races(races)

    check_round(race["id"], reward_callback, damage_callback)

    updated_races = load_races()
    updated_race = find_race(updated_races, race_id)
    if updated_race is None:
        return "Не удалось получить состояние гонки."

    if updated_race["status"] == "finished":
        result = "ГОНКА ЗАВЕРШЕНА!\n\n"
        for place, racer in enumerate(updated_race["results"], start=1):
            status_line = "\nДИСКВАЛИФИКАЦИЯ" if racer.get("disqualified") else ""
            result += (
                f"{place} место — {racer['player_name']}{status_line}\n"
                f"Машина: {racer['car']['name']}\n"
                f"Очки: {racer['total_points']}\n\n"
            )
        return result

    current_participant = find_participant(updated_race, player["id"])
    result = f"Вы выбрали действие: {action}\n\n"
    if current_participant:
        result += f"Очки за всё время: {current_participant['total_points']}\n\n"

    if updated_race["round"] != race["round"]:
        event = updated_race.get("round_event") or {}
        result += (
            "Все участники сделали выбор!\n"
            "Начался следующий раунд.\n\n"
            f"Раунд: {updated_race['round']}\n"
            f"Ситуация: {event.get('name', 'Неизвестно')}\n"
            f"{event.get('description', '')}\n\n"
        )
    else:
        result += "Ожидаем выбора остальных участников.\nПосмотреть состояние можно командой «гонка»."
    return result


def standings_vk(player):
    return get_race_status_vk(player)

def delete_race_vk(player):
    """Удаляет ожидающую гонку, если игрок является её создателем."""
    race_id = player.get("active_race_id")
    if not race_id:
        return "У вас нет выбранной гоночной сессии."

    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        player["active_race_id"] = None
        return "Гонка не найдена. Активная сессия сброшена."

    if race.get("status") == "running":
        return "Нельзя удалить гонку, которая уже началась."

    if race.get("creator_id") != player["id"]:
        return "Удалить гонку может только её создатель."

    # Убираем всех участников из этой гонки
    for participant in race.get("participants", []):
        p_id = participant.get("player_id")
        if p_id:
            import main as game
            p = game.PLAYERS.get(p_id)
            if p and p.get("active_race_id") == race_id:
                p["active_race_id"] = None
                game.save_player(p)

    # Удаляем саму гонку из списка
    races = [r for r in races if r.get("id") != race_id]
    save_races(races)

    return "Гоночная сессия успешно удалена."
