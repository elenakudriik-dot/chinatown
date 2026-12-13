
import os
import vk_api

from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from dotenv import load_dotenv

import vk_game


load_dotenv()

GROUP_ID = int(os.getenv("VK_GROUP_ID"))
VK_TOKEN = os.getenv("VK_TOKEN")


def main():

    print("Подключаемся к сообществу VK...")

    try:

        if not VK_TOKEN:
            print("Ошибка: VK_TOKEN не найден в файле .env")
            return

        vk_session = vk_api.VkApi(token=VK_TOKEN)
        vk = vk_session.get_api()

        longpoll = VkBotLongPoll(vk_session, GROUP_ID)

        print("Бот запущен и ожидает сообщения!")

        for event in longpoll.listen():

            if event.type == VkBotEventType.MESSAGE_NEW:

                message = event.object.message

                text = message.get("text", "").strip()
                print("ТЕКСТ ДЛЯ ОБРАБОТЧИКА:", repr(text))
                user_id = message["from_id"]

                print("\nПолучено сообщение:", text)
                print("ID пользователя:", user_id)

                try:

                    print("Начинаем обработку команды...")

                    response = vk_game.handle_message(
                        user_id,
                        text
                    )

                    print("Ответ для VK:", repr(response))
                    print("Длина ответа:", len(response) if response else 0)
                    print("========== ПРОВЕРКА МЕНЮ ==========")
                    print("========== КОНЕЦ ОТВЕТА ==========")
                    print("Проверка названия:", "Выносливость" in response, "Стамина" in response)

                    if response:

                        print("Пытаемся отправить ответ в VK...")

                        vk.messages.send(
                            user_id=user_id,
                            message=response,
                            random_id=0
                        )

                        print("Ответ успешно отправлен!")

                    else:

                        print("Обработчик не вернул ответ.")

                except Exception as error:

                    print("Ошибка обработки сообщения:", repr(error))

                    try:

                        vk.messages.send(
                            user_id=user_id,
                            message="Произошла ошибка. Попробуй ещё раз.",
                            random_id=0
                        )

                    except Exception as send_error:

                        print("Ошибка отправки сообщения:", repr(send_error))

    except Exception as error:

        print("Ошибка подключения:", repr(error))


if __name__ == "__main__":
    main()
