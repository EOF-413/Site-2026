from json import load, dump
from os import path


class Json:
    "Работа с файлами .json."
    def __init__(self, config_path='config.json'):
        self.config_path = path.join('app', config_path)
        self.users_configs_path = 'config'

    def get_path(self, user_id):
        "Получить путь до файла."
        return path.join(self.users_configs_path, f"{user_id}.json")

    def check_config(self):
        "Проверить состояние конфига."
        default_config = {
            "site_name": "ISupport",
            "site_slogan": "Big python",
            "year": "2026",
            "site_version": "1.2.3",
            "site_versive_info": "Beta",
            "secret_key": "awadakidawra"
        }
        if not path.exists(self.config_path):
            with open(self.config_path, 'w', encoding='utf-8') as file:
                dump(default_config, file, indent=4, ensure_ascii=False)
            return default_config

    def read_config(self):
        "Загрузка конфига."
        self.check_config()
        with open(self.config_path, mode='r', encoding='utf-8') as file:
            return load(file)

    def update_config(self, key, value):
        "Обновление данных конфига."
        config = self.read_config()
        config[key] = value
        self.write_config(config)

    def write_config(self, write):
        "Запись нового конфига или перезапись конфига."
        self.check_config()
        with open(self.config_path, mode='w', encoding='utf=8') as file:
            dump(write, file, indent=4, ensure_ascii=False)
