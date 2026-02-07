import asyncio
import logging
import os
from typing import Any, Dict

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message
from characterai import PyCAI
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.environ['BOT_TOKEN']
CAI_TOKEN = os.environ['CAI_TOKEN']
CAI_CHARACTER_ID = os.environ['CAI_CHARACTER_ID']

cai_client = PyCAI(CAI_TOKEN)
character_info = cai_client.character.info(CAI_CHARACTER_ID)

chats_data = {}


def create_chat(user_id: int) -> Dict[str, Any]:
    chat_data = cai_client.chat.new_chat(CAI_CHARACTER_ID)
    chats_data[user_id] = chat_data
    return chat_data


def get_answer(message: Message) -> str:
    if message.from_user.id not in chats_data:
        chat_data = create_chat(message.from_user.id)
    else:
        chat_data = chats_data[message.from_user.id]

    participants = chat_data['participants']
    if not participants[0]['is_human']:
        target_username = participants[0]['user']['username']
    else:
        target_username = participants[1]['user']['username']

    response = cai_client.chat.send_message(
        chat_data['external_id'],
        target_username,
        message.html_text,
    )

    character_name = response['src_char']['participant']['name']
    reply_text = response['replies'][0]['text']

    return f'{character_name}: {reply_text}'


bot = Bot(token=BOT_TOKEN)
router = Router()


@router.message(Command('start'))
async def start_command(message: Message):
    await message.answer(
        (
            'По сути, это ИИ-бот, с которым можно общаться.\n'
            'Я могу сам менять его роль, когда захочу — пишите.\n\n'
            'Переписки никто не читает, они не логгируются и не сохраняются.\n'
            'Если бот оффлайн — значит у меня выключился ноутбук.\n\n'
            'Бот воспринимает только английский язык.\n\n'
            f'Текущая роль бота: {character_info["character"]["name"]}'
        )
    )

    await message.answer(
        f'{character_info["character"]["name"]}: '
        f'{character_info["character"]["greeting"]}'
    )


@router.message()
async def on_message(message: Message):
    await bot.send_chat_action(message.chat.id, 'typing')
    await message.reply(get_answer(message))


async def main():
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(router)

    await dispatcher.start_polling(
        bot,
        allowed_updates=dispatcher.resolve_used_update_types(),
    )


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
