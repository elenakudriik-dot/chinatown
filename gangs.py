import json
import os
import uuid
from datetime import datetime

GANGS_FILE = "gangs.json"
MAX_GANGS = 5
MAX_GANG_MEMBERS = 7
MAX_ELECTION_CANDIDATES = 6
GANGS = {}

def save_gangs():
    with open(GANGS_FILE, "w", encoding="utf-8") as file:
        json.dump(GANGS, file, ensure_ascii=False, indent=4)

def load_gangs():
    global GANGS
    if not os.path.exists(GANGS_FILE):
        GANGS = {}
        save_gangs()
        return
    try:
        with open(GANGS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        print("\nНе удалось прочитать файл gangs.json.")
        GANGS = {}
        return
    if not isinstance(data, dict):
        print("\nФайл gangs.json имеет неправильную структуру.")
        GANGS = {}
        return
    GANGS = {}
    for gang_id, gang in data.items():
        if not isinstance(gang, dict): continue
        members = gang.get("members", [])
        if not isinstance(members, list): members = []
        members = list(dict.fromkeys(str(member_id) for member_id in members if member_id is not None))
        gang["members"] = members
        gang.setdefault("id", gang_id)
        gang.setdefault("name", "Без названия")
        gang.setdefault("leader", None)
        if gang["leader"] is not None: gang["leader"] = str(gang["leader"])
        if gang["leader"] not in members: gang["leader"] = None
        cooldowns = gang.get("challenge_cooldowns")
        if not isinstance(cooldowns, dict): cooldowns = {}
        gang["challenge_cooldowns"] = cooldowns
        gang.setdefault("resignation_vote", None)
        vote = gang.get("resignation_vote")
        if vote is not None:
            if not isinstance(vote, dict): gang["resignation_vote"] = None
            else:
                eligible = vote.get("eligible_members", [])
                votes = vote.get("votes", {})
                if not isinstance(eligible, list): eligible = []
                if not isinstance(votes, dict): votes = {}
                eligible = list(dict.fromkeys(member_id for member_id in eligible if member_id in members))
                votes = {member_id: value for member_id, value in votes.items() if member_id in eligible and value in ("yes", "no")}
                vote["eligible_members"] = eligible
                vote["votes"] = votes
                if not eligible: gang["resignation_vote"] = None
        gang.setdefault("election_open", False)
        candidates = gang.get("election_candidates", [])
        if not isinstance(candidates, list): candidates = []
        gang["election_candidates"] = list(dict.fromkeys(candidate_id for candidate_id in candidates if candidate_id in members))
        gang.setdefault("election_race_active", False)
        gang.setdefault("leadership_challenge_active", False)
        GANGS[gang_id] = gang
    save_gangs()

def find_gang(gang_id): return GANGS.get(gang_id)

def get_player_gang(player_id):
    if player_id is None: return None
    normalized_id = str(player_id).strip()
    for gang in GANGS.values():
        members = gang.get("members", [])
        for member_id in members:
            if str(member_id).strip() == normalized_id: return gang
    return None

def gang_has_active_process(gang):
    return (gang.get("resignation_vote") is not None or gang.get("election_open", False) or 
            gang.get("election_race_active", False) or gang.get("leadership_challenge_active", False))

def gang_has_active_vote_or_race(gang):
    return (gang.get("resignation_vote") is not None or gang.get("election_race_active", False) or 
            gang.get("leadership_challenge_active", False))


#          VK: ФУНКЦИИ БАНД


def create_gang_vk(player, gang_name):
    gang_name = gang_name.strip()
    player_id = str(player.get("id", ""))
    if not player_id: return "Не удалось определить ID персонажа. Попробуйте позже."
    if player.get("caste") != "Аксель": return "Создавать банды могут только участники лиги Аксель."
    if len(GANGS) >= MAX_GANGS: return "Достигнуто максимальное количество банд."

    existing_gang = get_player_gang(player_id)
    if existing_gang:
        if str(existing_gang.get("leader")) == player_id:
            return (f"Вы уже являетесь лидером банды «{existing_gang['name']}».\n"
                    "Один персонаж может быть лидером только одной банды.\n"
                    "Если хотите создать новую, сначала сложите полномочия в текущей (меню «Моя банда» -> «Сложить полномочия»).")
        else:
            return (f"Вы уже состоите в банде «{existing_gang['name']}».\n"
                    "Один персонаж может состоять только в одной банде.\n"
                    "Сначала выйдите из текущей банды, чтобы создать свою.")

    if not gang_name: return "Название банды не может быть пустым."
    if len(gang_name) > 30: return "Название банды не должно превышать 30 символов."

    gang_id = str(uuid.uuid4())
    GANGS[gang_id] = {
        "id": gang_id, "name": gang_name, "leader": player_id, "members": [player_id],
        "challenge_cooldowns": {}, "resignation_vote": None, "election_open": False,
        "election_candidates": [], "election_race_active": False, "leadership_challenge_active": False
    }
    save_gangs()
    return f"Банда «{gang_name}» успешно создана!\nВы стали её лидером."

def join_gang_vk(player, gang_name):
    player_id = str(player.get("id", ""))
    if not player_id: return "Не удалось определить ID персонажа. Попробуйте позже."
    if player.get("caste") != "Аксель": return "Вступать в банды могут только участники лиги Аксель."

    existing_gang = get_player_gang(player_id)
    if existing_gang:
        return (f"Вы уже состоите в банде «{existing_gang['name']}».\n"
                "Сначала выйдите из неё, чтобы вступить в другую.")

    requested = str(gang_name).strip()
    if not requested: return "Укажите название банды. Например: вступить в банду Название"

    selected_number = None
    if " #" in requested:
        possible_name, possible_number = requested.rsplit(" #", 1)
        if possible_number.isdigit():
            requested = possible_name.strip()
            selected_number = int(possible_number)

    matches = [gang for gang in GANGS.values() if gang.get("name", "").casefold() == requested.casefold()]
    if not matches: return "Банда с таким названием не найдена."

    if selected_number is not None:
        if selected_number < 1 or selected_number > len(matches): return "Банды с таким номером среди совпадений нет."
        gang = matches[selected_number - 1]
    elif len(matches) > 1:
        result = "Найдено несколько банд с таким названием:\n\n"
        for index, item in enumerate(matches, start=1):
            result += f"{index}. {item.get('name', 'Без названия')} — {len(item.get('members', []))}/{MAX_GANG_MEMBERS} участников\n"
        result += "\nУточни выбор командой:\n" f"вступить в банду {requested} #номер"
        return result
    else:
        gang = matches[0]

    if gang_has_active_process(gang): return "В этой банде проходит голосование или лидерский процесс.\nВступить можно после его завершения."
    if len(gang.get("members", [])) >= MAX_GANG_MEMBERS: return "В этой банде уже максимальное количество участников."

    gang["members"].append(player_id)
    save_gangs()
    return f"Вы вступили в банду «{gang['name']}»!"

def leave_gang_vk(player):
    player_id = str(player.get("id", ""))
    gang = get_player_gang(player_id)
    if gang is None: return "Вы не состоите ни в одной банде."
    if str(gang.get("leader")) == player_id: return "Лидер не может покинуть банду.\nСначала необходимо сложить полномочия."
    if gang_has_active_vote_or_race(gang): return "В банде проводится голосование или лидерская гонка.\nПокинуть банду можно после завершения процесса."

    gang_id = gang["id"]
    gang_name = gang["name"]
    gang["members"] = [str(member_id) for member_id in gang["members"] if str(member_id) != player_id]
    if player_id in [str(item) for item in gang.get("election_candidates", [])]:
        gang["election_candidates"] = [str(item) for item in gang["election_candidates"] if str(item) != player_id]

    if not gang["members"]: GANGS.pop(gang_id, None)
    save_gangs()
    return f"Вы покинули банду «{gang_name}»."

def resign_leader_vk(player):
    """Начинает или отменяет голосование об уходе лидера."""
    gang = get_player_gang(player["id"])
    if gang is None:
        return "Вы не состоите в банде."
    if str(gang.get("leader")) != str(player["id"]):
        return "Вы не являетесь лидером этой банды."

    # Если голосование уже идет - отменяем его
    if gang.get("resignation_vote") is not None:
        gang["resignation_vote"] = None
        save_gangs()
        return "Голосование отменено. Вы остаетесь лидером банды."

    if gang_has_active_process(gang):
        return "В банде уже проходит другой процесс (например, гонка). Дождитесь его завершения."

    gang["resignation_vote"] = {
        "votes": {},
        "eligible_members": gang["members"].copy()
    }
    save_gangs()

    return (
        "ГОЛОСОВАНИЕ\n\n"
        "Лидер предложил сложить полномочия.\n"
        "Каждый участник банды может проголосовать один раз.\n\n"
        "Напишите:\n"
        "голос 1 — за уход лидера\n"
        "голос 2 — против ухода лидера"
    )

def list_gangs_vk():
    if not GANGS: return "Пока не создано ни одной банды."
    import main as game
    players = game.PLAYERS
    result = "СПИСОК БАНД\n\n"
    for gang in GANGS.values():
        leader_id = gang.get("leader")
        leader = players.get(leader_id) if leader_id else None
        leader_name = leader.get("name", "не назначен") if leader else "не назначен"
        result += (f"Название: {gang.get('name', 'Без названия')}\n"
                   f"Участников: {len(gang.get('members', []))}/{MAX_GANG_MEMBERS}\n"
                   f"Лидер: {leader_name}\n")
        if gang_has_active_process(gang): result += "Статус: временно закрыта для вступления\n"
        else: result += "Статус: открыта для вступления\n"
        result += "\n"
    return result.rstrip()

def gang_info_vk(player, players):
    gang = get_player_gang(player["id"])
    if gang is None: return "Вы не состоите в банде."
    result = "ИНФОРМАЦИЯ О БАНДЕ\n\n" f"Название: {gang['name']}\n"
    leader_id = gang.get("leader")
    leader = players.get(leader_id) if leader_id else None
    if leader: result += f"Лидер: {leader['name']}\n"
    else: result += "Лидер: должность временно свободна\n"
    result += f"\nУчастники: {len(gang['members'])}/{MAX_GANG_MEMBERS}\n\nСОСТАВ\n"
    for member_id in gang["members"]:
        member = players.get(member_id)
        if member:
            marker = " (лидер)" if member_id == leader_id else ""
            result += f"\n{member['name']}{marker}"
        else: result += f"\nНеизвестный участник ({member_id})"
    vote = gang.get("resignation_vote")
    if vote is not None:
        yes_votes = sum(1 for value in vote["votes"].values() if value == "yes")
        no_votes = sum(1 for value in vote["votes"].values() if value == "no")
        result += f"\n\nПроводится голосование об уходе лидера.\nЗа уход: {yes_votes}\nПротив ухода: {no_votes}\nПроголосовать: голос 1 или голос 2"
    if gang.get("election_open", False):
        result += "\n\nОткрыто выдвижение кандидатов."
        candidates = gang.get("election_candidates", [])
        if candidates:
            result += "\nКандидаты:"
            for candidate_id in candidates:
                candidate = players.get(candidate_id)
                if candidate: result += f"\n- {candidate['name']}"
    if gang.get("election_race_active", False): result += "\n\nСейчас проводится гонка между кандидатами."
    if gang.get("leadership_challenge_active", False): result += "\n\nСейчас проводится гонка за лидерство."
    return result

def start_resignation_vote_vk(player):
    gang = get_player_gang(player["id"])
    if gang is None: return "Вы не состоите в банде."
    if str(gang.get("leader")) != str(player["id"]): return "Только действующий лидер может начать это голосование."
    if gang_has_active_process(gang): return "В банде уже проходит другой процесс."
    gang["resignation_vote"] = {"votes": {}, "eligible_members": gang["members"].copy()}
    save_gangs()
    return ("ГОЛОСОВАНИЕ\n\nЛидер предложил сложить полномочия.\n"
            "Каждый участник банды может проголосовать один раз.\n\n"
            "Напишите:\nголос 1 — за уход лидера\nголос 2 — против ухода лидера")

def vote_resignation_vk(player, choice):
    gang = get_player_gang(player["id"])
    if gang is None: return "Вы не состоите в банде."
    vote = gang.get("resignation_vote")
    if vote is None: return "Сейчас нет активного голосования."
    if choice not in ("1", "2"): return "Неверный выбор. Напишите «голос 1» или «голос 2»."
    player_id = str(player["id"])
    if player_id not in vote["eligible_members"]: return "Вы не можете участвовать в этом голосовании."
    if player_id in vote["votes"]: return "Вы уже проголосовали."
    vote["votes"][player_id] = "yes" if choice == "1" else "no"
    votes = vote["votes"]
    eligible = vote["eligible_members"]
    yes_votes = sum(1 for value in votes.values() if value == "yes")
    no_votes = sum(1 for value in votes.values() if value == "no")
    total_members = len(eligible)
    majority = total_members // 2 + 1
    not_voted = total_members - len(votes)
    result = ("Ваш голос принят.\n\nТЕКУЩИЕ РЕЗУЛЬТАТЫ\n"
              f"За уход: {yes_votes}\nПротив ухода: {no_votes}\nНе проголосовало: {not_voted}\n")
    if yes_votes >= majority:
        gang["leader"] = None
        gang["resignation_vote"] = None
        gang["election_open"] = True
        gang["election_candidates"] = []
        gang["election_race_active"] = False
        save_gangs()
        return result + "\nБольшинство поддержало уход лидера.\nДолжность лидера освобождена.\nТеперь участники могут выдвигать кандидатуры:\nвыдвинуться"
    if no_votes >= majority:
        gang["resignation_vote"] = None
        save_gangs()
        return result + "\nБольшинство выступило против ухода лидера.\nЛидер сохраняет свою должность.\nОн может снова начать голосование в любое время."
    if len(votes) == total_members:
        gang["resignation_vote"] = None
        save_gangs()
        return result + "\nГолосование завершено без большинства.\nЛидер сохраняет свою должность.\nОн может снова начать голосование в любое время."
    save_gangs()
    return result + "\nОжидаем голоса остальных участников."

def challenge_leader_vk(player, players, save_callback):
    gang = get_player_gang(player["id"])
    if gang is None:
        return "Вы не состоите в банде."
    if gang.get("leader") is None:
        return "В банде пока нет лидера. Сначала необходимо завершить выборы."
    if gang_has_active_process(gang):
        return "Сейчас в банде проходит другой лидерский процесс."
    if str(gang.get("leader")) == str(player["id"]):
        return "Вы уже являетесь лидером этой банды."

    current_month = datetime.now().strftime("%Y-%m")
    cooldowns = gang.get("challenge_cooldowns", {})
    if cooldowns.get(str(player["id"])) == current_month:
        return "Вы уже вызывали лидера в этом месяце. Следующий вызов доступен в новом месяце."

    leader = players.get(gang["leader"])
    if leader is None:
        return "Не удалось найти действующего лидера."

    # Для ВК используем принудительную установку активной гонки
    import races
    from races import create_leadership_race
    
    race_created = create_leadership_race(player, leader, gang["id"], save_callback)

    if not race_created:
        return "Не удалось создать гонку. Проверьте, выбраны ли активные автомобили."

    # Принудительно ставим active_race_id для обоих участников
    race_list = races.load_races()
    new_race = None
    for r in race_list:
        if r.get("gang_id") == gang["id"] and r.get("status") == "running":
            new_race = r
            break
            
    if new_race:
        player["active_race_id"] = new_race["id"]
        leader["active_race_id"] = new_race["id"]
        save_callback(player)
        save_callback(leader)
        races.save_races(race_list)

    gang["leadership_challenge_active"] = True
    gang.setdefault("challenge_cooldowns", {})
    gang["challenge_cooldowns"][str(player["id"])] = current_month
    save_gangs()

    return (
        "========== ВЫЗОВ ЛИДЕРА ==========\n\n"
        f"Банда: {gang['name']}\n"
        f"Претендент: {player['name']}\n"
        f"Действующий лидер: {leader['name']}\n\n"
        "Гонка автоматически началась!\n"
        "Выбирайте действия командами:\n"
        "рывок\n"
        "ровный темп\n"
        "осторожный ход"
    )

def nominate_for_leader_vk(player):
    gang = get_player_gang(player["id"])
    if gang is None: return "Вы не состоите в банде."
    if not gang.get("election_open", False): return "Сейчас не проводится выдвижение кандидатов."
    if gang.get("election_race_active", False): return "Гонка между кандидатами уже началась."
    if gang.get("leader") is not None: return "В банде уже есть действующий лидер."
    candidates = gang.setdefault("election_candidates", [])
    player_id = str(player["id"])
    if player_id in candidates: return "Вы уже выдвинули свою кандидатуру."
    if len(candidates) >= MAX_ELECTION_CANDIDATES: return "Достигнуто максимальное количество кандидатов."
    candidates.append(player_id)
    save_gangs()
    return f"Вы выдвинули свою кандидатуру!\nКоличество кандидатов: {len(candidates)}"

def finish_candidate_nomination_vk(player, players, save_callback):
    gang = get_player_gang(player["id"])
    if gang is None: return "Вы не состоите в банде."
    if not gang.get("election_open", False): return "Выдвижение кандидатов сейчас не открыто."
    if gang.get("election_race_active", False): return "Гонка между кандидатами уже проводится."
    if gang.get("leader") is not None: return "В банде уже есть действующий лидер."
    candidates = gang.get("election_candidates", [])
    if not candidates: return "Нельзя завершить выдвижение без кандидатов."
    valid_candidates = [players[candidate_id] for candidate_id in candidates if candidate_id in players and candidate_id in gang["members"]]
    if not valid_candidates:
        gang["election_candidates"] = []
        save_gangs()
        return "Не удалось найти действительных кандидатов. Выдвижение остаётся открытым."
    if len(valid_candidates) > MAX_ELECTION_CANDIDATES: return "Слишком много кандидатов."
    if len(valid_candidates) == 1:
        winner = valid_candidates[0]
        gang["leader"] = str(winner["id"])
        gang["election_open"] = False
        gang["election_candidates"] = []
        gang["election_race_active"] = False
        save_gangs()
        return f"Новый лидер банды — {winner['name']}!"
    for candidate in valid_candidates:
        cars = candidate.get("cars", [])
        active_index = candidate.get("active_car")
        if not isinstance(cars, list) or not cars: return f"У кандидата {candidate['name']} нет автомобиля."
        if not isinstance(active_index, int) or isinstance(active_index, bool) or active_index < 0 or active_index >= len(cars):
            return f"У кандидата {candidate['name']} не выбрана активная машина."
    from races import create_leadership_election_race
    race_created = create_leadership_election_race(valid_candidates, gang["id"], save_callback)
    if not race_created: return "Не удалось начать гонку между кандидатами."
    gang["election_open"] = False
    gang["election_race_active"] = True
    save_gangs()
    result = ("ВЫБОРЫ НОВОГО ЛИДЕРА\n\n"
              "Гонка автоматически началась!\n"
              f"Количество кандидатов: {len(valid_candidates)}\n\nУчастники:\n")
    for candidate in valid_candidates: result += f"- {candidate['name']}\n"
    result += "\nВыбирайте действия:\nрывок\nровный темп\nосторожный ход"
    return result

def cancel_resignation_vote_vk(player):
    """Позволяет лидеру остановить начатое голосование об уходе."""
    gang = get_player_gang(player["id"])
    if gang is None:
        return "Вы не состоите в банде."

    if str(gang.get("leader")) != str(player["id"]):
        return "Только лидер банды может остановить голосование."

    if gang.get("resignation_vote") is None:
        return "Сейчас нет активного голосования."

    gang["resignation_vote"] = None
    save_gangs()

    return (
        "Голосование остановлено.\n"
        "Вы остаетесь лидером банды. Участники больше не могут голосовать."
    )

def disband_gang_vk(player):
    """Расформировывает банду. Доступно только лидеру."""
    gang = get_player_gang(player["id"])
    if gang is None:
        return "Вы не состоите в банде."
    
    if str(gang.get("leader")) != str(player["id"]):
        return "Только лидер может расформировать банду."
        
    gang_id = gang["id"]
    gang_name = gang["name"]
    
    # Убираем active_race_id у всех участников, если они были в гонке от лица банды
    for member_id in gang.get("members", []):
        import main as game
        member = game.PLAYERS.get(member_id)
        if member and member.get("active_race_id"):
            # Если у них была какая-то лидерская гонка, её нужно отменить
            pass 
    
    # Удаляем банду из списка
    GANGS.pop(gang_id, None)
    save_gangs()
    
    return f"Банда «{gang_name}» успешно расформирована."

def complete_leadership_election(gang_id, winner_id):
    """Назначает нового лидера по итогам выборов."""
    gang = find_gang(gang_id)
    if gang is None:
        print("\nБанда не найдена.")
        return False

    winner_id = str(winner_id)

    if winner_id not in gang["members"]:
        print("\nПобедитель не состоит в этой банде.")
        return False
    if gang.get("leader") is not None:
        print("\nВ банде уже есть действующий лидер.")
        return False
    if not gang.get("election_race_active", False):
        print("\nСейчас не проводится гонка за лидерство.")
        return False
    if winner_id not in gang.get("election_candidates", []):
        print("\nЭтот участник не был кандидатом.")
        return False

    gang["leader"] = winner_id
    gang["election_open"] = False
    gang["election_race_active"] = False
    gang["election_candidates"] = []
    save_gangs()
    
    print("\n========== НОВЫЙ ЛИДЕР ==========")
    print("Новый лидер назначен!")
    return True

def change_gang_leader(gang_id, winner_id, loser_id):
    """Меняет лидера банды по итогам гонки."""
    gang = find_gang(gang_id)
    if gang is None:
        print("\nБанда не найдена.")
        return False

    winner_id = str(winner_id)
    loser_id = str(loser_id)

    if not gang.get("leadership_challenge_active", False):
        print("\nВызов лидера больше не активен.")
        return False
    if winner_id == loser_id:
        print("\nНельзя назначить участника вместо самого себя.")
        return False
    if winner_id not in gang["members"]:
        print("\nПобедитель не состоит в этой банде.")
        return False
    if str(gang.get("leader")) != loser_id:
        print("\nДействующий лидер изменился. Передача полномочий отменена.")
        return False
    if loser_id not in gang["members"]:
        print("\nДействующий лидер не найден среди участников.")
        return False

    gang["leader"] = winner_id
    gang["leadership_challenge_active"] = False
    save_gangs()
    
    print("\n========== НОВЫЙ ЛИДЕР ==========")
    print("Новый лидер назначен!")
    return True


def finish_leadership_challenge(gang_id):
    """Сбрасывает флаг активного вызова лидера, если гонка отменена или проиграна."""
    gang = find_gang(gang_id)
    if gang is None:
        return False
    gang["leadership_challenge_active"] = False
    save_gangs()
    return True

def cancel_leadership_challenge_vk(player):
    """Отменяет активный вызов лидера."""
    gang = get_player_gang(player["id"])
    if gang is None:
        return "Вы не состоите в банде."

    if not gang.get("leadership_challenge_active"):
        return "Сейчас нет активного вызова лидера."

    # Проверяем, является ли игрок лидером или претендентом
    is_leader = str(gang.get("leader")) == str(player["id"])
    
    # Ищем претендента в активной гонке
    import races
    race_list = races.load_races()
    active_race = None
    for r in race_list:
        if r.get("gang_id") == gang["id"] and r.get("race_type") == "leadership" and r.get("status") == "running":
            active_race = r
            break

    is_challenger = False
    if active_race:
        is_challenger = str(active_race.get("challenger_id")) == str(player["id"])

    if not is_leader and not is_challenger:
        return "Только лидер или претендент могут отменить вызов."

    # Отменяем вызов в банде
    gang["leadership_challenge_active"] = False
    save_gangs()

    # Отменяем гонку, если она была создана
    if active_race:
        active_race["status"] = "cancelled"
        active_race["cancelled_reason"] = "Вызов лидера отменен участником."
        # Сбрасываем active_race_id у обоих участников
        import main as game
        for p in active_race.get("participants", []):
            p_id = p.get("player_id")
            if p_id:
                participant = game.PLAYERS.get(p_id)
                if participant and participant.get("active_race_id") == active_race["id"]:
                    participant["active_race_id"] = None
                    game.save_player(participant)
        races.save_races(race_list)

    return "Вызов лидера успешно отменен. Банда снова свободна."