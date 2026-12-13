import json
import os

TEAMS_FILE = "teams.json"

TEAM_NAMES = [
    "Scuderia Ferrari Racing",
    "Red Bull Racing",
    "AMG Petronas Racing (Mercedes)",
    "McLaren Racing",
    "Aston Martin Racing",
]

TEAM_ROLES = {
    "гонщик": ("Гонщик", 2),
    "механик": ("Механик", 1),
    "сео": ("СЕО", 1),
}
MAX_TEAM_MEMBERS = sum(limit for _, limit in TEAM_ROLES.values())
TEAMS = {}


def _team_id(name):
    return {
        "Scuderia Ferrari Racing": "scuderia_ferrari",
        "Red Bull Racing": "red_bull",
        "AMG Petronas Racing (Mercedes)": "amg_petronas",
        "McLaren Racing": "mclaren",
        "Aston Martin Racing": "aston_martin",
    }[name]


def save_teams():
    with open(TEAMS_FILE, "w", encoding="utf-8") as file:
        json.dump(TEAMS, file, ensure_ascii=False, indent=4)


def _role_counts(members, roles):
    counts = {"Гонщик": 0, "Механик": 0, "СЕО": 0}
    for member_id in members:
        role = roles.get(member_id)
        if role in counts:
            counts[role] += 1
    return counts


def _normalize_team(team_id, team):
    team.setdefault("id", team_id)
    team.setdefault("name", "Без названия")
    if not isinstance(team.get("members"), list):
        team["members"] = []
    team["members"] = list(dict.fromkeys(
        member_id for member_id in team["members"]
        if isinstance(member_id, str)
    ))
    roles = team.get("roles")
    if not isinstance(roles, dict):
        roles = {}
    team["roles"] = {
        member_id: role for member_id, role in roles.items()
        if member_id in team["members"] and role in
        ("Гонщик", "Механик", "СЕО")
    }
    # У команды нет отдельной игровой должности лидера.
    team.pop("leader", None)


def _team_status(team):
    return "Набор закрыт" if len(team.get("members", [])) >= MAX_TEAM_MEMBERS else "Набор открыт"


def load_teams():
    """Загружает старые данные и переносит участников в пять фиксированных команд."""
    global TEAMS

    old_data = {}
    if os.path.exists(TEAMS_FILE):
        try:
            with open(TEAMS_FILE, "r", encoding="utf-8") as file:
                loaded = json.load(file)
            if isinstance(loaded, dict):
                old_data = loaded
            else:
                print("teams.json имеет неправильную структуру; создан новый список команд.")
        except (json.JSONDecodeError, OSError):
            print("Не удалось прочитать teams.json; старый файл не будет автоматически перезаписан.")
            TEAMS = {}
            return

    TEAMS = {
        _team_id(name): {
            "id": _team_id(name),
            "name": name,
            "members": [],
            "roles": {},
        }
        for name in TEAM_NAMES
    }

    # Старые названия сопоставляем с новой фиксированной командой.
    aliases = {
        "классные дефффчонки": "Scuderia Ferrari Racing",
        "ferrari": "Scuderia Ferrari Racing",
        "scuderia ferrari racing": "Scuderia Ferrari Racing",
        "red bull racing": "Red Bull Racing",
        "amg petronas racing (mercedes)": "AMG Petronas Racing (Mercedes)",
        "mclaren racing": "McLaren Racing",
        "aston martin racing": "Aston Martin Racing",
    }

    for old_team in old_data.values():
        if not isinstance(old_team, dict):
            continue
        old_name = str(old_team.get("name", "")).strip().casefold()
        target_name = aliases.get(old_name)
        if not target_name:
            # Неизвестные пользовательские команды не переносятся в новый фиксированный список.
            continue
        target = TEAMS[_team_id(target_name)]
        members = old_team.get("members", [])
        if not isinstance(members, list):
            continue
        old_roles = old_team.get("roles", {})
        if not isinstance(old_roles, dict):
            old_roles = {}
        for member_id in members:
            if not isinstance(member_id, str) or member_id in target["members"]:
                continue
            if len(target["members"]) >= MAX_TEAM_MEMBERS:
                print(f"В команде {target_name} нет мест для переноса участника {member_id}.")
                continue
            target["members"].append(member_id)
            old_role = old_roles.get(member_id)
            # Ранее назначенный CEO становится гонщиком: у команды больше нет игрового лидера.
            if old_role == "СЕО":
                old_role = "Гонщик"
            target["roles"][member_id] = old_role if old_role in ("Гонщик", "Механик") else ""

    # Проверяем вместимость ролей и назначаем свободную должность, если роль отсутствует.
    for team in TEAMS.values():
        counts = _role_counts(team["members"], team["roles"])
        for member_id in team["members"]:
            role = team["roles"].get(member_id)
            role_limit = dict((name, limit) for name, limit in TEAM_ROLES.values())
            if role and counts.get(role, 0) <= role_limit.get(role, 0):
                continue
            if role:
                counts[role] -= 1
            team["roles"][member_id] = ""
            for role_name, limit in TEAM_ROLES.values():
                if counts[role_name] < limit:
                    team["roles"][member_id] = role_name
                    counts[role_name] += 1
                    break
        team["roles"] = {k: v for k, v in team["roles"].items() if v}
    save_teams()


def get_player_team(player_id):
    for team in TEAMS.values():
        if player_id in team.get("members", []):
            return team
    return None


def _organization_conflict(player_id):
    if get_player_team(player_id):
        return True
    try:
        import gangs
        return gangs.get_player_gang(player_id) is not None
    except Exception:
        return False


def _find_player_name(player_id, players=None):
    if players is None:
        try:
            import main
            players = main.PLAYERS
        except Exception:
            players = {}
    player = players.get(player_id) if isinstance(players, dict) else None
    return player.get("name", "Без имени") if player else "Без имени"


def _team_summary(team, players=None):
    members = team.get("members", [])
    counts = _role_counts(members, team.get("roles", {}))
    return (
        f"Название: {team.get('name', 'Без названия')}\n"
        f"Участников: {len(members)}/{MAX_TEAM_MEMBERS}\n"
        f"Гонщики: {counts.get('Гонщик', 0)}/2\n"
        f"Механик: {counts.get('Механик', 0)}/1\n"
        f"СЕО: {counts.get('СЕО', 0)}/1\n"
        f"Статус: {_team_status(team)}"
    )

def list_teams_vk():
    result = "СПИСОК ОФИЦИАЛЬНЫХ КОМАНД\n\n"
    for team in TEAMS.values():
        try:
            result += _team_summary(team) + "\n\n"
        except Exception as e:
            # Если одна команда сломалась, выводим хотя бы её название и ошибку
            team_name = team.get("name", "Неизвестная команда")
            result += f"Название: {team_name}\n(Ошибка при загрузке данных: {e})\n\n"
    return result.rstrip()

def team_info_vk(player, players):
    team = get_player_team(player["id"])
    if not team:
        return "Вы не состоите в команде."

    result = (
        f"КОМАНДА «{team['name']}»\n"
        f"Участников: {len(team['members'])}/{MAX_TEAM_MEMBERS}\n"
        f"Статус: {_team_status(team)}\n\n"
        "СОСТАВ\n"
    )
    for member_id in team["members"]:
        member = players.get(member_id) if isinstance(players, dict) else None
        member_name = member.get("name", "Без имени") if member else "Без имени"
        role = team.get("roles", {}).get(member_id, "Должность не назначена")
        result += f"\n- {member_name} — {role}"

    counts = _role_counts(team["members"], team.get("roles", {}))
    result += (
        "\n\nСВОБОДНЫЕ МЕСТА\n"
        f"Гонщики: {2 - counts['Гонщик']}\n"
        f"Механик: {1 - counts['Механик']}\n"
        f"СЕО: {1 - counts['СЕО']}"
    )
    return result


def _parse_team_and_role(value):
    value = value.strip()
    marker = " на должность "
    if marker not in value.casefold():
        return value, None
    index = value.casefold().rfind(marker)
    team_name = value[:index].strip()
    role_text = value[index + len(marker):].strip().casefold()
    role_data = TEAM_ROLES.get(role_text)
    if not team_name:
        return "", None
    return team_name, role_data[0] if role_data else "__invalid__"


def join_team_vk(player, team_name_and_role):
    if player.get("caste") != "Сальхов":
        return "В команды могут вступать только участники лиги Сальхов."
    if _organization_conflict(player["id"]):
        return "Вы уже состоите в организации. Сначала покиньте её."

    team_name, requested_role = _parse_team_and_role(team_name_and_role)
    if not team_name:
        return "Укажите название команды. Например: вступить в команду Scuderia Ferrari Racing"
    if requested_role == "__invalid__":
        return "Неизвестная должность. Доступны: гонщик, механик, сео."

    matches = [
        team for team in TEAMS.values()
        if team.get("name", "").casefold() == team_name.casefold()
    ]
    if not matches:
        return "Такой команды нет. Доступны только пять официальных команд:\n" + "\n".join(TEAM_NAMES)

    team = matches[0]
    if len(team["members"]) >= MAX_TEAM_MEMBERS:
        return "В команде уже максимальное количество участников. Набор закрыт."

    counts = _role_counts(team["members"], team.get("roles", {}))
    if requested_role is None:
        available = [
            role_name for role_name, limit in TEAM_ROLES.values()
            if counts[role_name] < limit
        ]
        if not available:
            return "В команде нет свободных должностей. Набор закрыт."
        return (
            f"В команде «{team['name']}» есть свободные места.\n"
            "Выберите должность и повторите команду в формате:\n"
            f"вступить в команду {team['name']} на должность гонщик\n\n"
            "Доступные должности:\n"
            + "\n".join(
                f"- {role_name} ({limit - counts[role_name]} свободно)"
                for role_name, limit in TEAM_ROLES.values()
                if counts[role_name] < limit
            )
        )

    role_limit = dict((role_name, limit) for role_name, limit in TEAM_ROLES.values())
    if counts.get(requested_role, 0) >= role_limit[requested_role]:
        return f"Место «{requested_role}» уже занято. Выберите другую свободную должность."

    team["members"].append(player["id"])
    team.setdefault("roles", {})[player["id"]] = requested_role
    save_teams()
    return (
        f"Вы вступили в команду «{team['name']}»!\n"
        f"Ваша должность: {requested_role}.\n"
        f"Статус набора: {_team_status(team)}."
    )


def leave_team_vk(player):
    team = get_player_team(player["id"])
    if not team:
        return "Вы не состоите в команде."
    team["members"].remove(player["id"])
    team.get("roles", {}).pop(player["id"], None)
    save_teams()
    return (
        f"Вы покинули команду «{team['name']}».\n"
        f"Статус набора: {_team_status(team)}."
    )


def disband_team_vk(player):
    return "Официальные команды нельзя распускать."
