# =====================================================================
# Лабораторная работа №5. Разработка ПО на основе ООП
# Вариант 14 (чётный): система мониторинга и анализа данных с датчиков
#
# Сущности по заданию:
#   Measurement     - одно показание датчика (тип, значение, время)
#   DataSource      - АБСТРАКТНЫЙ класс-источник данных с методом read_data()
#   CsvDataSource   - наследник DataSource, читает данные в формате CSV
#   JsonDataSource  - наследник DataSource, читает данные в формате JSON
#
# Где тут принципы ООП:
#   Инкапсуляция  - поля хранятся в приватных атрибутах (__name),
#                   снаружи доступны только через свойства (@property),
#                   а значение проверяется в сеттере.
#   Наследование  - CsvDataSource и JsonDataSource наследуют DataSource.
#   Полиморфизм   - функция show_all_data() вызывает read_data() у любого
#                   источника и не знает, CSV это или JSON.
# =====================================================================

from abc import ABC, abstractmethod   # ABC - базовый класс для абстрактных классов, abstractmethod - пометка "метод обязан быть переопределён"
from datetime import datetime         # для временной метки "сейчас", если её не передали
import csv                            # чтение CSV
import json                           # чтение JSON
import io                             # StringIO - позволяет работать со строкой как с файлом


# =====================================================================
# БЛОК 1. Класс Measurement - одно показание датчика
# =====================================================================
class Measurement:
    # модель одного показания датчика

    def __init__(self, sensor_type: str, value: float, timestamp: str = None):
        # сохраняем данные в приватные поля (два подчёркивания = доступ только внутри класса)
        self.__sensor_type = sensor_type
        self.value = value                    # присваивание идёт через сеттер ниже, там проверка на число

        if timestamp is not None:             # если время передали - берём его
            self.__timestamp = timestamp
        else:                                 # если нет - ставим текущее время
            self.__timestamp = str(datetime.now())

    # свойства только для чтения: снаружи можно узнать значение, но нельзя поменять
    @property
    def sensor_type(self):
        return self.__sensor_type

    @property
    def value(self):
        return self.__value

    @property
    def timestamp(self):
        return self.__timestamp

    # сеттер с проверкой, что в значение датчика передали именно число
    @value.setter
    def value(self, new_val):
        if not isinstance(new_val, (int, float)):
            raise ValueError("Значение датчика должно быть числом!")
        self.__value = float(new_val)

    # как объект выглядит при print()
    def __str__(self):
        return f"[{self.__timestamp}] {self.__sensor_type}: {self.__value}"


# =====================================================================
# БЛОК 2. Абстрактный класс DataSource - "шаблон" любого источника данных
# =====================================================================
class DataSource(ABC):
    # абстрактный класс-шаблон: создать объект DataSource() нельзя,
    # можно только создать его наследника, который реализует read_data()

    @abstractmethod
    def read_data(self) -> list:
        # должен вернуть список объектов Measurement
        pass


# =====================================================================
# БЛОК 3. Наследники DataSource: CSV и JSON
# =====================================================================
class CsvDataSource(DataSource):
    # источник данных из текста формата CSV

    def __init__(self, raw_csv_data: str):
        self.__raw_data = raw_csv_data        # исходный текст храним в приватном поле

    def read_data(self) -> list:
        # превращаем строку в виртуальный файл, читаем как таблицу и собираем список объектов
        result = []
        f = io.StringIO(self.__raw_data.strip())
        reader = csv.DictReader(f)            # каждая строка CSV -> словарь {имя колонки: значение}
        for row in reader:
            m = Measurement(row["sensor_type"], float(row["value"]), row.get("timestamp"))
            result.append(m)
        return result


class JsonDataSource(DataSource):
    # источник данных из текста формата JSON

    def __init__(self, raw_json_data: str):
        self.__raw_data = raw_json_data

    def read_data(self) -> list:
        # разбираем JSON-строку в список словарей и превращаем каждый элемент в объект
        result = []
        items = json.loads(self.__raw_data)
        for item in items:
            # .get("timestamp") вернёт None, если времени нет -> Measurement поставит текущее
            m = Measurement(item["sensor_type"], float(item["value"]), item.get("timestamp"))
            result.append(m)
        return result


# =====================================================================
# БЛОК 4. Полиморфизм: одна функция работает с любыми источниками
# =====================================================================
def show_all_data(sources: list):
    # единая обработка любых источников: функции всё равно, CSV это или JSON,
    # она просто вызывает read_data(), а каждый класс выполняет его по-своему
    for source in sources:
        print(f"--- Источник: {type(source).__name__} ---")
        measurements = source.read_data()
        for m in measurements:
            print(m)


# =====================================================================
# БЛОК 5. Демонстрационный сценарий
# =====================================================================
if __name__ == "__main__":

    csv_text = """
sensor_type,value,timestamp
cpu_load_percent,68.5,2026-11-26 10:00:00
ram_usage_gb,14.2,2026-11-26 10:05:00
"""

    json_text = """
[
    {"sensor_type": "gpu_temp_c", "value": 74.0, "timestamp": "2026-11-26 10:10:00"},
    {"sensor_type": "network_ping_ms", "value": 18.4}
]
"""

    # 5.1 Полиморфизм: в одном списке объекты РАЗНЫХ классов, обрабатываются одинаково
    sources = [CsvDataSource(csv_text), JsonDataSource(json_text)]
    show_all_data(sources)

    # 5.2 Инкапсуляция: сеттер не даёт записать в значение не число
    print("\n--- Проверка инкапсуляции ---")
    m = Measurement("cpu_load_percent", 50)
    try:
        m.value = "очень много"
    except ValueError as e:
        print("Ошибка:", e)

    # 5.3 Абстрактный класс: объект DataSource создать нельзя
    print("\n--- Проверка абстрактного класса ---")
    try:
        DataSource()
    except TypeError as e:
        print("Ошибка:", e)
