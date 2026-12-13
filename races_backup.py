
import json
import os
import uuid
import random


RACES_FILE = "races.json"

MAX_PARTICIPANTS = 6
MAX_ROUNDS = 5
MIN_PARTICIPANTS = 2


# =====================================
#          ДОРОЖНЫЕ СИТУАЦИИ
# =====================================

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
    }
]


def set_round_event(race):

    event = random.choice(TRACK_EVENTS)

    race["round_event"] = {
        "name": event["name"],
        "description": event["description"],
        "bonuses": event["bonuses"].copy()
    }


# =====================================
#          ПОВРЕЖДЕНИЯ МАШИН
# =====================================

DAMAGE_RULES = {
    "Длинная прямая": {
        "рывок": 0,
        "ровный темп": 0,
        "осторожный ход": 0
    },
    "Крутой поворот": {
        "рывок": 8,
        "ровный темп": 0,
        "осторожный ход": 0
    },
    "Связка поворотов": {
        "рывок": 3,
        "ровный темп": 0,
        "осторожный ход": 0
    },
    "Скользкая дорога": {
        "рывок": 12,
        "ровный темп": 2,
        "осторожный ход": 0
    },
    "Широкий скоростной участок": {
        "рывок": 3,
        "ровный темп": 0,
        "осторожный ход": 0
    }
}


# =====================================
#          СОХРАНЕНИЕ ГОНОК
# =====================================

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


# =====================================
#          УНИКАЛЬНЫЙ ID ГОНОК
# =====================================

def generate_race_id(races):

    existing_ids = {
        race.get("id")
        for race in races
    }

    while True:

        race_id = str(uuid.uuid4())[:6]

        if race_id not in existing_ids:
            return race_id


# =====================================
#          ПОИСК ГОНОК
# =====================================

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


# =====================================
#          АКТИВНАЯ ГОНОЧНАЯ СЕССИЯ
# =====================================

def set_active_race(player, race_id, save_callback):

    player["active_race_id"] = race_id

    save_callback(player)


def select_active_race(player, save_callback):

    player_races = get_player_races(player)

    if not player_races:
        print("\nУ тебя пока нет гонок.")
        return None

    if len(player_races) == 1:

        race = player_races[0]

        set_active_race(player, race["id"], save_callback)

        return race

    print("\n========== ТВОИ ГОНОЧНЫЕ СЕССИИ ==========")

    for i, race in enumerate(player_races, start=1):

        print(
            f"{i}. Гонка {race['id']} | "
            f"Статус: {race['status']} | "
            f"Раунд: {race['round']}/{race['max_rounds']}"
        )

        if race.get("race_type") == "leadership":
            print("   Тип: вызов лидера")

        elif race.get("race_type") == "leadership_election":
            print("   Тип: выборы лидера")

        else:
            print("   Тип: обычная гонка")

    try:
        choice = int(input("\nВыбери гонку: "))

    except ValueError:
        print("Нужно ввести число.")
        return None

    if choice < 1 or choice > len(player_races):
        print("Неверный номер.")
        return None

    race = player_races[choice - 1]

    set_active_race(player, race["id"], save_callback)

    return race


# =====================================
#          СОЗДАНИЕ УЧАСТНИКА
# =====================================

def make_participant(player, car):

    return {
        "player_id": player["id"],
        "player_name": player["name"],
        "car": car.copy(),
        "action": None,
        "round_points": 0,
        "total_points": 0
    }


# =====================================
#          ПРОВЕРКА АВТОМОБИЛЯ
# =====================================

def get_active_car(player):

    cars = player.get("cars", [])

    if not isinstance(cars, list) or not cars:
        return None

    active_index = player.get("active_car")

    if (
        not isinstance(active_index, int)
        or isinstance(active_index, bool)
    ):
        return None

    if active_index < 0 or active_index >= len(cars):
        return None

    car = cars[active_index]

    if not isinstance(car, dict):
        return None

    return car


# =====================================
#          СОЗДАНИЕ ОБЫЧНОЙ ГОНКИ
# =====================================

def create_race(player, save_callback):

    active_car = get_active_car(player)

    if active_car is None:
        print("\nСначала приобрети автомобиль и выбери его активным.")
        return

    races = load_races()

    race = {
        "id": generate_race_id(races),
        "creator_id": player["id"],
        "creator_name": player["name"],
        "status": "waiting",
        "round": 0,
        "max_rounds": MAX_ROUNDS,
        "participants": [
            make_participant(player, active_car)
        ],
        "results": [],
        "rewards_given": False,
        "round_event": None,
        "race_type": "normal"
    }

    races.append(race)

    save_races(races)

    set_active_race(player, race["id"], save_callback)

    print("\n========== ГОНОЧНАЯ СЕССИЯ СОЗДАНА ==========")
    print("ID гонки:", race["id"])
    print("Создатель:", player["name"])
    print("Автомобиль:", active_car["name"])
    print("Ожидаем второго участника.")


# =====================================
#       ГОНОЧНЫЙ ВЫЗОВ ЛИДЕРА
# =====================================

def create_leadership_race(challenger, leader, gang_id, save_callback):

    challenger_car = get_active_car(challenger)
    leader_car = get_active_car(leader)

    if challenger_car is None:
        print("\nУ претендента нет выбранного автомобиля.")
        return False

    if leader_car is None:
        print("\nУ лидера нет выбранного автомобиля.")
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

    print("\n========== ВЫЗОВ ЛИДЕРА ==========")
    print("ID гонки:", race["id"])
    print("Претендент:", challenger["name"])
    print("Действующий лидер:", leader["name"])
    print("Автомобили:", challenger_car["name"], "и", leader_car["name"])

    print("\nГонка автоматически началась!")
    print("Первый раунд открыт.")

    return True


# =====================================
#       ГОНКА МЕЖДУ КАНДИДАТАМИ
# =====================================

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

        if active_car is None:
            print(
                f"\nУ кандидата {candidate['name']} "
                "нет выбранного автомобиля."
            )
            print("Выборы не начались.")
            return False

        participants.append(
            make_participant(candidate, active_car)
        )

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
        "candidate_ids": [
            candidate["id"] for candidate in candidates
        ]
    }

    set_round_event(race)

    races.append(race)

    save_races(races)

    for candidate in candidates:
        set_active_race(candidate, race["id"], save_callback)

    print("\n========== ВЫБОРЫ НОВОГО ЛИДЕРА ==========")
    print("ID гонки:", race["id"])
    print("Количество кандидатов:", len(candidates))

    print("\nУчастники:")

    for participant in participants:
        print(
            "-",
            participant["player_name"],
            "|",
            participant["car"]["name"]
        )

    print("\nГонка автоматически началась!")
    print("Первый раунд открыт.")

    return True


# =====================================
#          СПИСОК ГОНОК
# =====================================

def show_races():

    races = load_races()

    print("\n========== СПИСОК ГОНОК ==========")

    if not races:
        print("Гонок пока нет.")
        return

    for race in races:

        print("\nID:", race["id"])
        print("Создатель:", race.get("creator_name", "Неизвестно"))
        print("Статус:", race["status"])

        print(
            "Участники:",
            len(race["participants"]),
            "/",
            MAX_PARTICIPANTS
        )

        print(
            "Раунд:",
            race["round"],
            "/",
            race["max_rounds"]
        )

        if race.get("race_type") == "leadership":
            print("Тип гонки: борьба за лидерство")

        elif race.get("race_type") == "leadership_election":
            print("Тип гонки: выборы нового лидера")

        else:
            print("Тип гонки: обычная")


# =====================================
#          ПРИСОЕДИНЕНИЕ К ГОНКЕ
# =====================================

def join_race(player, save_callback):

    active_car = get_active_car(player)

    if active_car is None:
        print("Сначала приобрети автомобиль и выбери его активным.")
        return

    races = load_races()

    print("\n========== ПРИСОЕДИНЕНИЕ К ГОНКЕ ==========")

    race_id = input("Введи ID гонки: ").strip()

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

    if len(race["participants"]) >= MAX_PARTICIPANTS:
        print("В гонке уже максимальное количество участников.")
        return

    if find_participant(race, player["id"]):
        print("Ты уже участвуешь в этой гонке.")
        return

    race["participants"].append(
        make_participant(player, active_car)
    )

    save_races(races)

    set_active_race(player, race["id"], save_callback)

    print("\nТы присоединился к гонке!")
    print("ID гонки:", race["id"])
    print("Автомобиль:", active_car["name"])


# =====================================
#          НАЧАЛО ОБЫЧНЫХ ГОНОК
# =====================================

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

    race["status"] = "running"
    race["round"] = 1

    set_round_event(race)

    save_races(races)

    print("\n========== ГОНОКА НАЧАЛАСЬ ==========")
    print("Количество участников:", len(race["participants"]))
    print("Количество раундов:", race["max_rounds"])

    print("\nПервый раунд открыт!")


# =====================================
#          ВЫБОР ДЕЙСТВИЯ
# =====================================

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
        print("Ты не участвуешь в этой гонке.")
        return

    if participant.get("action") is not None:
        print("Ты уже выбрал действие в этом раунде.")
        return

    print("\n========== ВЫБОР ДЕЙСТВИЯ ==========")

    event = race.get("round_event")

    if event is not None:
        print("\nСИТУАЦИЯ НА ТРАССЕ:")
        print(event.get("name", "Неизвестный участок"))
        print(event.get("description", ""))

    print("\n1. Рывок")
    print("2. Ровный темп")
    print("3. Осторожный ход")

    choice = input("\nВыбери действие: ").strip()

    actions = {
        "1": "рывок",
        "2": "ровный темп",
        "3": "осторожный ход"
    }

    if choice not in actions:
        print("Неверный выбор.")
        return

    participant["action"] = actions[choice]

    save_races(races)

    print("\nТы выбрал действие:", participant["action"])

    check_round(
        race["id"],
        reward_callback,
        damage_callback
    )


# =====================================
#          ПРОВЕРКА РАУНДА
# =====================================

def check_round(race_id, reward_callback, damage_callback):

    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        return

    if race["status"] != "running":
        return

    for participant in race["participants"]:

        if participant.get("action") is None:
            print(
                "\nОжидаем выбор участника:",
                participant["player_name"]
            )
            return

    calculate_round(
        race,
        reward_callback,
        damage_callback
    )

    save_races(races)


# =====================================
#       ЗАВЕРШЕНИЕ ВЫЗОВА ЛИДЕРА
# =====================================

def finish_leadership_race(race):

    if len(race["results"]) < 2:
        print("\nНе удалось определить победителя.")

        from gangs import finish_leadership_challenge
        finish_leadership_challenge(race.get("gang_id"))

        return

    winner = race["results"][0]
    loser = race["results"][1]

    if winner["total_points"] == loser["total_points"]:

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

    success = change_gang_leader(
        race.get("gang_id"),
        winner["player_id"],
        loser["player_id"]
    )

    if success:
        print("\nПретендент стал новым лидером банды!")

    else:
        from gangs import finish_leadership_challenge
        finish_leadership_challenge(race.get("gang_id"))


# =====================================
#          ЗАВЕРШЕНИЕ ВЫБОРОВ
# =====================================

def finish_leadership_election(race):

    from gangs import find_gang, save_gangs

    gang = find_gang(race.get("gang_id"))

    if gang is None:
        print("\nБанда не найдена. Не удалось завершить выборы.")
        return

    if not race.get("results"):

        print("\nНе удалось определить победителя.")

        gang["election_race_active"] = False
        gang["election_open"] = True
        gang["election_candidates"] = []

        save_gangs()

        print("Выдвижение кандидатур открыто заново.")
        return

    winner = race["results"][0]
    top_score = winner["total_points"]

    tied_candidates = [
        participant
        for participant in race["results"]
        if participant["total_points"] == top_score
    ]

    if len(tied_candidates) > 1:

        print("\n========== НИЧЬЯ НА ВЫБОРАХ ==========")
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

    print("\n========== ПОБЕДИТЕЛЬ ВЫБОРОВ ==========")
    print("Победитель:", winner["player_name"])

    from gangs import complete_leadership_election

    success = complete_leadership_election(
        race.get("gang_id"),
        winner["player_id"]
    )

    if success:
        print("\nПобедитель назначен новым лидером банды!")

    else:
        print("\nНе удалось назначить нового лидера.")

        gang["election_race_active"] = False
        gang["election_open"] = True
        gang["election_candidates"] = []

        save_gangs()


# =====================================
#          РАСЧЁТ РАУНДА
# =====================================

def calculate_round(race, reward_callback, damage_callback):

    print("\n========== РЕЗУЛЬТАТЫ РАУНДА ==========")

    event = race.get("round_event") or {}

    print("\nСитуация на трассе:", event.get("name", "Обычный участок"))

    for participant in race["participants"]:

        car = participant["car"]
        action = participant["action"]

        event_name = event.get("name", "Обычный участок")

        damage = DAMAGE_RULES.get(event_name, {}).get(action, 0)

        if damage > 0:

            car["durability"] = max(
                0,
                car.get("durability", 100) - damage
            )

            print(
                f"Повреждения автомобиля {participant['player_name']}: "
                f"-{damage} прочности"
            )

        else:

            print(
                f"Автомобиль {participant['player_name']} "
                "прошёл участок без повреждений."
            )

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

    # Сохранение повреждений

    damage_callback(race)

    # Промежуточная таблица

    participants = sorted(
        race["participants"],
        key=lambda p: p["total_points"],
        reverse=True
    )

    print("\n========== ТЕКУЩИЕ ПОЗИЦИИ ==========")

    print(
        f"{'Место':<8}"
        f"{'Игрок':<20}"
        f"{'Автомобиль':<20}"
        f"{'Раунд':<10}"
        f"{'Всего':<10}"
    )

    for place, participant in enumerate(participants, start=1):

        print(
            f"{place:<8}"
            f"{participant['player_name']:<20}"
            f"{participant['car']['name']:<20}"
            f"{participant['round_points']:<10}"
            f"{participant['total_points']:<10}"
        )

    # Завершение гонки

    if race["round"] >= race["max_rounds"]:

        race["status"] = "finished"

        race["results"] = sorted(
            race["participants"],
            key=lambda p: p["total_points"],
            reverse=True
        )

        print("\n========== ГОНОКА ЗАВЕРШЕНА ==========")

        show_results(race)

        # Повторно сохраняем состояние машин.
        # Позже этот вызов также позволит очистить active_race_id
        # после завершения гонки.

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

    # Следующий раунд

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


# =====================================
#          ИТОГОВЫЕ РЕЗУЛЬТАТЫ
# =====================================

def show_results(race):

    participants = sorted(
        race["participants"],
        key=lambda p: p["total_points"],
        reverse=True
    )

    print("\n========== ИТОГОВАЯ ТАБЛИЦА ==========")

    for place, participant in enumerate(participants, start=1):

        print(
            f"{place} место — "
            f"{participant['player_name']} "
            f"| {participant['car']['name']} "
            f"| {participant['total_points']} очков"
        )

    if participants:
        print("\nПобедитель:", participants[0]["player_name"])


# =====================================
#          ТЕКУЩИЕ ПОЗИЦИИ
# =====================================

def show_current_standings(player, save_callback):

    selected_race = select_active_race(player, save_callback)

    if selected_race is None:
        return

    races = load_races()
    race = find_race(races, selected_race["id"])

    if race is None:
        print("Гонка не найдена.")
        return

    print("\n========== ТЕКУЩИЕ ПОЗИЦИИ ==========")

    participants = sorted(
        race["participants"],
        key=lambda p: p["total_points"],
        reverse=True
    )

    for place, participant in enumerate(participants, start=1):

        print(
            f"{place} место — "
            f"{participant['player_name']} "
            f"| {participant['car']['name']} "
            f"| {participant['total_points']} очков"
        )

    if race["status"] == "finished":
        print("\nГонка уже завершена.")

    else:
        print(
            "\nРаунд:",
            race["round"],
            "/",
            race["max_rounds"]
        )


# =====================================
#          МЕНЮ ГОНОК
# =====================================

def race_menu(player, save_callback, reward_callback, damage_callback):

    while True:

        print("\n========== ГОНОЧНОЕ МЕНЮ ==========")

        print("1. Создать гонку")
        print("2. Посмотреть список гонок")
        print("3. Присоединиться к гонке")
        print("4. Начать гонку")
        print("5. Выбрать действие")
        print("6. Посмотреть результаты")
        print("7. Назад")
        print("8. Текущие позиции")

        choice = input("\nВыбери действие: ").strip()

        if choice == "1":

            create_race(player, save_callback)

        elif choice == "2":

            show_races()

        elif choice == "3":

            join_race(player, save_callback)

        elif choice == "4":

            start_race(player, save_callback)

        elif choice == "5":

            choose_action(
                player,
                save_callback,
                reward_callback,
                damage_callback
            )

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


# =====================================
#          VK: СОЗДАНИЕ ГОНОК
# =====================================

def create_race_vk(player, save_callback):

    active_car = get_active_car(player)

    if active_car is None:
        return "Сначала приобрети автомобиль и выбери его активным."

    races = load_races()

    race = {
        "id": generate_race_id(races),
        "creator_id": player["id"],
        "creator_name": player["name"],
        "status": "waiting",
        "round": 0,
        "max_rounds": MAX_ROUNDS,
        "participants": [
            make_participant(player, active_car)
        ],
        "results": [],
        "rewards_given": False,
        "round_event": None,
        "race_type": "normal"
    }

    races.append(race)
    save_races(races)

    set_active_race(player, race["id"], save_callback)

    return (
        "========== ГОНОЧНАЯ СЕССИЯ СОЗДАНА ==========\n\n"
        f"ID гонки: {race['id']}\n"
        f"Создатель: {player['name']}\n"
        f"Автомобиль: {active_car['name']}\n\n"
        "Ожидаем участников!\n"
        f"Для присоединения напиши: присоединиться {race['id']}"
    )


# =====================================
#          VK: СПИСОК ГОНОК
# =====================================

def list_races_vk():

    races = load_races()

    if not races:
        return "Пока нет доступных гоночных сессий."

    result = "========== СПИСОК ГОНОК ==========\n\n"

    for race in races:

        result += (
            f"ID: {race['id']}\n"
            f"Создатель: {race['creator_name']}\n"
            f"Статус: {race['status']}\n"
            f"Участники: {len(race['participants'])}/{MAX_PARTICIPANTS}\n"
            f"Раунд: {race['round']}/{race['max_rounds']}\n"
        )

        if race.get("race_type") == "leadership":
            result += "Тип: вызов лидера\n"

        elif race.get("race_type") == "leadership_election":
            result += "Тип: выборы лидера\n"

        else:
            result += "Тип: обычная гонка\n"

        if race["status"] == "waiting":
            result += f"Присоединиться: присоединиться {race['id']}\n"

        result += "\n"

    return result


# =====================================
#          VK: ПРИСОЕДИНЕНИЕ
# =====================================

def join_race_vk(player, race_id, save_callback):

    active_car = get_active_car(player)

    if active_car is None:
        return "Сначала приобрети автомобиль и выбери его активным."

    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        return "Гонка с таким ID не найдена."

    if race["status"] != "waiting":
        return "Эта гонка уже началась или завершилась."

    if race.get("race_type") != "normal":
        return "К лидерской гонке нельзя присоединиться."

    if len(race["participants"]) >= MAX_PARTICIPANTS:
        return "В гонке уже максимальное количество участников."

    if find_participant(race, player["id"]):
        return "Ты уже участвуешь в этой гонке."

    race["participants"].append(
        make_participant(player, active_car)
    )

    save_races(races)
    set_active_race(player, race["id"], save_callback)

    return (
        "Ты присоединился к гонке!\n\n"
        f"ID: {race['id']}\n"
        f"Автомобиль: {active_car['name']}\n"
        f"Участников: {len(race['participants'])}/{MAX_PARTICIPANTS}"
    )


# =====================================
#          VK: НАЧАЛО ГОНОК
# =====================================

def start_race_vk(player, save_callback):

    race_id = player.get("active_race_id")

    if not race_id:
        return "У тебя нет выбранной гоночной сессии."

    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        return "Гонка не найдена."

    if race.get("race_type") != "normal":
        return "Лидерская гонка запускается автоматически."

    if race["creator_id"] != player["id"]:
        return "Начать гонку может только её создатель."

    if race["status"] != "waiting":
        return "Эта гонка уже началась или завершилась."

    if len(race["participants"]) < MIN_PARTICIPANTS:
        return "Для начала гонки нужны минимум два участника."

    race["status"] = "running"
    race["round"] = 1

    set_round_event(race)

    save_races(races)

    return (
        "========== ГОНОКА НАЧАЛАСЬ! ==========\n\n"
        f"ID: {race['id']}\n"
        f"Участников: {len(race['participants'])}\n"
        f"Раундов: {race['max_rounds']}\n\n"
        f"Ситуация на трассе:\n"
        f"{race['round_event']['name']}\n"
        f"{race['round_event']['description']}\n\n"
        "Выбирай действие:\n"
        "рывок\n"
        "ровный темп\n"
        "осторожный ход"
    )


# =====================================
#          VK: СОСТОЯНИЕ ГОНОК
# =====================================

def get_race_status_vk(player):

    race_id = player.get("active_race_id")

    if not race_id:
        return "У тебя нет выбранной гоночной сессии."

    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        return "Гонка не найдена."

    result = (
        "========== ГОНОЧНАЯ СЕССИЯ ==========\n\n"
        f"ID: {race['id']}\n"
        f"Статус: {race['status']}\n"
        f"Раунд: {race['round']}/{race['max_rounds']}\n\n"
        "Участники:\n"
    )

    participants = sorted(
        race["participants"],
        key=lambda p: p["total_points"],
        reverse=True
    )

    for place, participant in enumerate(participants, start=1):

        action = participant.get("action") or "ещё не выбрано"

        result += (
            f"\n{place}. {participant['player_name']}\n"
            f"Машина: {participant['car']['name']}\n"
            f"Очки: {participant['total_points']}\n"
            f"Действие: {action}\n"
        )

    event = race.get("round_event")

    if event and race["status"] == "running":

        result += (
            "\nСитуация на трассе:\n"
            f"{event['name']}\n"
            f"{event['description']}\n"
        )

    if race["status"] == "waiting":
        result += "\nОжидаем начала гонки."

    elif race["status"] == "finished":
        result += "\nГонка завершена!"

    return result


# =====================================
#          VK: ВЫБОР ДЕЙСТВИЯ
# =====================================

def choose_action_vk(
    player,
    action,
    reward_callback,
    damage_callback
):

    actions = (
        "рывок",
        "ровный темп",
        "осторожный ход"
    )

    if action not in actions:
        return (
            "Неизвестное действие.\n\n"
            "Выбери:\n"
            "рывок\n"
            "ровный темп\n"
            "осторожный ход"
        )

    race_id = player.get("active_race_id")

    if not race_id:
        return "У тебя нет выбранной гоночной сессии."

    races = load_races()
    race = find_race(races, race_id)

    if race is None:
        return "Гонка не найдена."

    if race["status"] != "running":
        return "Эта гонка сейчас не проводится."

    participant = find_participant(race, player["id"])

    if participant is None:
        return "Ты не участвуешь в этой гонке."

    if participant.get("action") is not None:
        return "Ты уже выбрал действие в этом раунде."

    participant["action"] = action

    save_races(races)

    # Проверяем, выбрали ли все участники действия.
    check_round(
        race["id"],
        reward_callback,
        damage_callback
    )

    # Получаем обновлённое состояние гонки.
    updated_races = load_races()
    updated_race = find_race(updated_races, race_id)

    if updated_race is None:
        return "Не удалось получить состояние гонки."

    if updated_race["status"] == "finished":

        result = (
            "========== ГОНКА ЗАВЕРШЕНА! ==========\n\n"
        )

        for place, racer in enumerate(
            updated_race["results"],
            start=1
        ):

            result += (
                f"{place} место — {racer['player_name']}\n"
                f"Машина: {racer['car']['name']}\n"
                f"Очки: {racer['total_points']}\n\n"
            )

        return result

    current_participant = find_participant(
        updated_race,
        player["id"]
    )

    result = (
        f"Ты выбрал действие: {action}\n\n"
    )

    if current_participant:
        result += (
            f"Очки за всё время: "
            f"{current_participant['total_points']}\n\n"
        )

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

        result += (
            "Ожидаем выбора остальных участников.\n"
            "Посмотреть состояние можно командой «гонка»."
        )

    return result


# =====================================
#          VK: ТЕКУЩИЕ ПОЗИЦИИ
# =====================================

def standings_vk(player):

    return get_race_status_vk(player)
