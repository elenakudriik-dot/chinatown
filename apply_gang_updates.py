from pathlib import Path
from datetime import datetime
import shutil

ROOT = Path(__file__).resolve().parent
GANGS_PATH = ROOT / "gangs.py"
VK_GAME_PATH = ROOT / "vk_game.py"

def replace_between(source, start_marker, end_marker, replacement, filename):
    start = source.find(start_marker)
    if start < 0:
        raise RuntimeError(f"Не найден начальный фрагмент в {filename}: {start_marker!r}")
    end = source.find(end_marker, start)
    if end < 0:
        raise RuntimeError(f"Не найден конечный фрагмент в {filename}: {end_marker!r}")
    return source[:start] + replacement + "\n\n\n" + source[end:]

def save_backup(path):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = path.with_name(path.stem + "_backup_" + stamp + path.suffix)
    shutil.copy2(path, backup)
    return backup

for path in (GANGS_PATH, VK_GAME_PATH):
    if not path.exists():
        raise FileNotFoundError(f"Не найден файл: {path.name}")

gangs = GANGS_PATH.read_text(encoding="utf-8")
vk_game = VK_GAME_PATH.read_text(encoding="utf-8")

new_list_function = '''def list_gangs_vk():

    if not GANGS:
        return "Пока не создано ни одной банды."

    import main as game
    players = game.PLAYERS

    result = "СПИСОК БАНД\\n\\n"

    for gang in GANGS.values():

        leader_id = gang.get("leader")
        leader = players.get(leader_id) if leader_id else None
        leader_name = leader.get("name", "не назначен") if leader else "не назначен"

        result += (
            f"Название: {gang.get('name', 'Без названия')}\\n"
            f"Участников: {len(gang.get('members', []))}/{MAX_GANG_MEMBERS}\\n"
            f"Лидер: {leader_name}\\n"
        )

        if gang_has_active_process(gang):
            result += "Статус: временно закрыта для вступления\\n"
        else:
            result += "Статус: открыта для вступления\\n"

        result += "\\n"

    return result.rstrip()
'''
gangs = replace_between(
    gangs, "def list_gangs_vk():", "def create_gang_vk(",
    new_list_function.rstrip(), "gangs.py"
)

create_start = gangs.find("def create_gang_vk(player, gang_name):")
create_end = gangs.find("\n\ndef join_gang_vk(", create_start)
if create_start < 0 or create_end < 0:
    raise RuntimeError("Не удалось найти функцию create_gang_vk в gangs.py")
create_block = gangs[create_start:create_end]
needle = "    gang_name = gang_name.strip()\n"
if needle not in create_block:
    raise RuntimeError("Не найден ожидаемый фрагмент в create_gang_vk")
create_block = create_block.replace(
    needle,
    needle + '\n    if player.get("caste") != "Аксель":\n        return "Создавать банды могут только персонажи касты Аксель."\n',
    1
)
gangs = gangs[:create_start] + create_block + gangs[create_end:]

new_join_function = '''def join_gang_vk(player, gang_name):

    if player.get("caste") != "Аксель":
        return "Вступать в банды могут только персонажи касты Аксель."

    if get_player_gang(player["id"]):
        return "Ты уже состоишь в банде."

    requested = str(gang_name).strip()
    if not requested:
        return "Укажи название банды. Например: вступить в банду Название"

    selected_number = None
    if " #" in requested:
        possible_name, possible_number = requested.rsplit(" #", 1)
        if possible_number.isdigit():
            requested = possible_name.strip()
            selected_number = int(possible_number)

    matches = [
        gang for gang in GANGS.values()
        if gang.get("name", "").casefold() == requested.casefold()
    ]

    if not matches:
        return "Банда с таким названием не найдена."

    if selected_number is not None:
        if selected_number < 1 or selected_number > len(matches):
            return "Банды с таким номером среди совпадений нет."
        gang = matches[selected_number - 1]
    elif len(matches) > 1:
        result = "Найдено несколько банд с таким названием:\\n\\n"
        for index, item in enumerate(matches, start=1):
            result += (
                f"{index}. {item.get('name', 'Без названия')} — "
                f"{len(item.get('members', []))}/{MAX_GANG_MEMBERS} участников\\n"
            )
        result += (
            "\\nУточни выбор командой:\\n"
            f"вступить в банду {requested} #номер"
        )
        return result
    else:
        gang = matches[0]

    if gang_has_active_process(gang):
        return (
            "В этой банде проходит голосование "
            "или лидерский процесс.\\n"
            "Вступить можно после его завершения."
        )

    if len(gang.get("members", [])) >= MAX_GANG_MEMBERS:
        return "В этой банде уже максимальное количество участников."

    gang["members"].append(player["id"])
    save_gangs()

    return f"Ты вступил в банду «{gang['name']}»!"
'''
gangs = replace_between(
    gangs, "def join_gang_vk(player, gang_id):", "def leave_gang_vk(",
    new_join_function.rstrip(), "gangs.py"
)

# Убираем ID из карточки «моя банда» в VK.
gangs = gangs.replace('        f"ID: {gang[\'id\']}\\n"\n', '', 1)

old_bands_handler = '''    if command == "банды":
        player = get_active_character(vk_user_id)
        if player is not None and player.get("caste") != "Аксель":
            return "Банды доступны только касте Аксель."
        return gangs.list_gangs_vk()
'''
new_bands_handler = '''    if command == "банды":
        # Просматривать список банд могут персонажи обеих каст.
        return gangs.list_gangs_vk()
'''
if old_bands_handler not in vk_game:
    raise RuntimeError('Не найден ожидаемый обработчик команды "банды" в vk_game.py')
vk_game = vk_game.replace(old_bands_handler, new_bands_handler, 1)

vk_game = vk_game.replace(
    'Аксель — банды: банды, создать банду Название, моя банда, вступить в банду ID, покинуть банду',
    'Аксель — банды: банды, создать банду Название, моя банда, вступить в банду Название, покинуть банду',
    1
)

gangs_backup = save_backup(GANGS_PATH)
vk_backup = save_backup(VK_GAME_PATH)

GANGS_PATH.write_text(gangs, encoding="utf-8")
VK_GAME_PATH.write_text(vk_game, encoding="utf-8")

print("Изменения применены.")
print(f"Резервная копия gangs.py: {gangs_backup.name}")
print(f"Резервная копия vk_game.py: {vk_backup.name}")
print("Проверьте файлы командами:")
print("python -m py_compile gangs.py")
print("python -m py_compile vk_game.py")
