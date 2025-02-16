import json

import gspread
from loguru import logger
from users.models import User
from gspread import authorize
from oauth2client.service_account import ServiceAccountCredentials
from config import settings

scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]
creds = ServiceAccountCredentials.from_json_keyfile_name(
    settings.GOOGLE_SHEETS.CONFIG_FILE, scope
)
client = authorize(creds)
logger.info("Google Sheets авторизован успешно")
spreadsheet = client.open_by_key(settings.GOOGLE_SHEETS.SHEET_ID)
logger.info("Google Sheets Таблицы успешно получены")

worksheet = None
index = None

async def handle_user_task(user: dict):
    global worksheet, index
    if not worksheet:
        worksheet = await open_worksheet(user.get('city', None))
    if not index:
        index = find_last_row_with_data(worksheet=worksheet)
    if index < 1:
        return
    worksheet.insert_row(
        [
            user.get("telegram_id", None),
            user.get("chat_id"),
            user.get("first_name"),
            user.get("last_name"),
            user.get("username"),
            user.get("parent_name"),
            user.get("child_name"),
            user.get("child_age"),
            user.get("city"),
            user.get("phone"),
            str(user.get("updated_at"))
        ],
        index + 1,
    )
    logger.info("Добавлена запись в Google Sheets")

async def open_worksheet(worksheet_name: str):
    worksheet = None
    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
    except:
        worksheet = spreadsheet.add_worksheet(worksheet_name, cols=11, rows=100000)
        worksheet.insert_row(
            [
                "Telegram ID",
                "Chat ID",
                "First Name",
                "Last Name",
                "@Username",
                "Parent Name",
                "Child Name",
                "Child Age",
                "City",
                "Phone",
                "Datetime (UTC)"
            ]
        )
        worksheet.format("A1:K1", {"textFormat": {"bold": True}})
    return worksheet


def find_last_row_with_data(worksheet):
    try:
        all_values = worksheet.get_all_values()
        if not all_values:
            return 0

        for i in range(len(all_values) - 1, -1, -1):
            row = all_values[i]
            if any(cell.strip() for cell in row):
                return i + 1

        return 0

    except gspread.exceptions.APIError as e:
        print(f"An error occurred while accessing the worksheet: {e}")
        return -1


async def save_to_json(cities_index):
    data = {
        "cities_index": cities_index,
    }
    with open("cities_data.json", "w") as json_file:
        json.dump(data, json_file, default=str)


def load_from_json():
    try:
        with open("cities_data.json", "r") as json_file:
            data = json.load(json_file)
            cities = {}
            cities_index = data.get("cities_index", {})
            return cities, cities_index
    except FileNotFoundError:
        return {}, {}
    except json.JSONDecodeError:
        return {}, {}
