import os
import vk_api

from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from dotenv import load_dotenv

import vk_game
import cosmetics


#          НАСТРОЙКИ VK

load_dotenv()

GROUP_ID_VALUE = os.getenv("VK_GROUP_ID")
VK_TOKEN = os.getenv("VK_TOKEN")

if not GROUP_ID_VALUE:
    raise ValueError("VK_GROUP_ID не найден в файле .env")

if not VK_TOKEN:
    raise ValueError("VK_TOKEN не найден в файле .env")

GROUP_ID = int(GROUP_ID_VALUE)


#       КЛАВИАТУРА АДМИНИСТРАТОРА

def build_admin_keyboard():
    keyboard = VkKeyboard(one_time=False)
    keyboard.add_button(
        "Администрирование",
        color=VkKeyboardColor.PRIMARY
    )
    return keyboard.get_keyboard()


#       ОТПРАВКА УВЕДОМЛЕНИЙ

def send_outgoing_messages(vk):
    """Отправляет личные уведомления и объявления в беседы."""
    messages = cosmetics.pop_outgoing_messages()
    if not messages:
        return

    for item in messages:
        message = item.get("message")
        peer_id = item.get("peer_id")
        user_id = item.get("user_id")

        if not message or (not peer_id and not user_id):
            continue

        try:
            send_args = {
                "message": str(message),
                "random_id": 0,
            }

            if peer_id:
                send_args["peer_id"] = int(peer_id)
                destination = f"беседу {peer_id}"
            else:
                send_args["user_id"] = int(user_id)
                destination = f"пользователю {user_id}"

            vk.messages.send(**send_args)
            print(
                f"Уведомление отправлено в {destination}",
                flush=True
            )

        except Exception as error:
            print(
                f"Ошибка отправки уведомления: {repr(error)}",
                flush=True
            )


#              ЗАПУСК БОТА

def main():
    print("Подключаемся к сообществу VK...", flush=True)

    try:
        vk_session = vk_api.VkApi(token=VK_TOKEN)
        vk = vk_session.get_api()

        longpoll = VkBotLongPoll(vk_session, GROUP_ID)

        print("Бот запущен и ожидает сообщения!", flush=True)

        for event in longpoll.listen():
            print(
                "Получено событие от VK:",
                event.type,
                flush=True
            )

            if event.type != VkBotEventType.MESSAGE_NEW:
                continue

            message = event.object.message
            text = message.get("text", "").strip()
            user_id = message.get("from_id")
            peer_id = message.get("peer_id", user_id)

            # Игнорируем сообщения от сообществ.
            if not isinstance(user_id, int) or user_id <= 0:
                continue
            if not text:
                continue

            is_conversation = peer_id != user_id
            is_private_admin_chat = (
                not is_conversation
                and vk_game.is_admin(user_id)
            )

            print("ТЕКСТ ДЛЯ ОБРАБОТЧИКА:", repr(text), flush=True)
            print("Получено сообщение:", text)
            print("ID отправителя:", user_id)
            print("ID беседы/диалога:", peer_id)

            try:
                print("Начинаем обработку команды...", flush=True)

                response = vk_game.handle_message(
                    user_id,
                    text,
                    silent_unknown=is_conversation,
                    peer_id=peer_id
                )

                print("Ответ для VK:", repr(response), flush=True)
                print("Длина ответа:", len(response) if response else 0)

                if response:
                    send_args = {
                        "peer_id": peer_id,
                        "message": response,
                        "random_id": 0
                    }
                    if is_private_admin_chat:
                        send_args["keyboard"] = build_admin_keyboard()
                    vk.messages.send(**send_args)
                    print("Ответ успешно отправлен!", flush=True)
                else:
                    print(
                        "Сообщение пропущено или обработчик не вернул ответ.",
                        flush=True
                    )

                # Здесь также отправляются объявления о покупках в беседы.
                send_outgoing_messages(vk)

            except Exception as error:
                print("Ошибка обработки сообщения:", repr(error), flush=True)

                try:
                    vk.messages.send(
                        peer_id=peer_id,
                        message=f"ОШИБКА КОДА: {repr(error)}",
                        random_id=0
                    )
                except:
                    pass

                try:
                    vk.messages.send(
                        peer_id=peer_id,
                        message="Произошла ошибка. Попробуй ещё раз.",
                        random_id=0
                    )
                except Exception as send_error:
                    print(
                        "Ошибка отправки сообщения:",
                        repr(send_error),
                        flush=True
                    )

                try:
                    send_outgoing_messages(vk)
                except Exception as notification_error:
                    print(
                        "Ошибка обработки уведомлений:",
                        repr(notification_error),
                        flush=True
                    )

    except Exception as error:
        print("Ошибка подключения:", repr(error), flush=True)


#              ТОЧКА ВХОДА

if __name__ == "__main__":
    main()
