# =====================================================================
# Лабораторная работа №6. Разработка ПО с использованием различных структур данных
# Вариант 14 (чётный): система мониторинга и анализа данных с датчиков
#
# Что добавлено к лабораторной №5:
#   DataProcessor - АГРЕГИРУЮЩИЙ класс-обработчик потока данных.
#                   Он хранит в себе коллекции измерений и управляет ими.
#
# Какие структуры данных используются и почему:
#   1) ОЧЕРЕДЬ (deque из модуля collections) - поток измерений.
#      Измерения приходят по порядку и обрабатываются в том же порядке:
#      первым пришёл - первым обработан (FIFO). deque добавляет в конец
#      (append) и забирает из начала (popleft) за O(1), а у обычного
#      списка list.pop(0) работает за O(n), потому что сдвигает все элементы.
#   2) СЛОВАРЬ (dict) - пороги для каждого типа датчика.
#      Ключ - тип датчика, значение - (min, max). Поиск порога по ключу
#      занимает O(1), не нужно перебирать все настройки.
#   3) СПИСОК (list) - журнал уже обработанных измерений и тревог.
#      Нужен порядок и перебор всех элементов, поиск по ключу не нужен.
#
# Блоки 1-3 - классы из лабораторной №5 без изменений.
# =====================================================================

from collections import deque         # deque - двусторонняя очередь, используем как обычную очередь FIFO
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
# БЛОК 4. Агрегирующий класс DataProcessor (НОВОЕ в лабораторной №6)
# =====================================================================
class DataProcessor:
    # обработчик потока измерений: очередь измерений + словарь порогов

    def __init__(self):
        self.__queue = deque()        # очередь измерений, ожидающих обработки
        self.__thresholds = {}        # словарь порогов: {тип датчика: (min, max)}
        self.__processed = []         # список обработанных измерений (журнал)
        self.__alerts = []            # список сообщений о выходе за пределы

    # ---------- 4.1 Работа со словарём порогов ----------
    def add_threshold(self, sensor_type: str, min_value: float, max_value: float):
        # добавить (или заменить) порог для типа датчика
        if min_value > max_value:
            raise ValueError("min не может быть больше max")
        self.__thresholds[sensor_type] = (min_value, max_value)

    def remove_threshold(self, sensor_type: str):
        # удалить порог; если такого типа нет - ничего не делаем
        if sensor_type in self.__thresholds:
            del self.__thresholds[sensor_type]

    def find_threshold(self, sensor_type: str):
        # быстрый поиск порога по ключу; вернёт None, если порога нет
        return self.__thresholds.get(sensor_type)

    # ---------- 4.2 Работа с очередью измерений ----------
    def add_measurement(self, measurement: Measurement):
        # поставить одно измерение в конец очереди
        self.__queue.append(measurement)

    def load_from_source(self, source: DataSource):
        # загрузить все измерения из ЛЮБОГО источника (полиморфизм из лабы №5)
        for m in source.read_data():
            self.add_measurement(m)

    def remove_measurements(self, sensor_type: str) -> int:
        # убрать из очереди все измерения указанного типа, вернуть сколько удалено
        new_queue = deque()
        removed = 0
        for m in self.__queue:
            if m.sensor_type == sensor_type:
                removed += 1
            else:
                new_queue.append(m)
        self.__queue = new_queue
        return removed

    def find_measurements(self, sensor_type: str) -> list:
        # найти среди ОБРАБОТАННЫХ измерения указанного типа
        result = []
        for m in self.__processed:
            if m.sensor_type == sensor_type:
                result.append(m)
        return result

    # ---------- 4.3 Обработка потока ----------
    def process_stream(self) -> list:
        # в цикле извлекаем измерения из очереди, ищем порог в словаре
        # и проверяем выход за пределы min/max
        new_alerts = []
        while len(self.__queue) > 0:
            m = self.__queue.popleft()                    # берём первое измерение из очереди
            limits = self.__thresholds.get(m.sensor_type) # ищем порог по ключу

            if limits is None:                            # порог не настроен
                print(f"{m}  ->  нет порога, пропуск проверки")
            else:
                min_value, max_value = limits             # распаковываем кортеж (min, max)
                if m.value < min_value:
                    text = f"{m}  ->  ТРЕВОГА: ниже минимума {min_value}"
                    new_alerts.append(text)
                    print(text)
                elif m.value > max_value:
                    text = f"{m}  ->  ТРЕВОГА: выше максимума {max_value}"
                    new_alerts.append(text)
                    print(text)
                else:
                    print(f"{m}  ->  норма")

            self.__processed.append(m)                    # сохраняем в журнал обработанных

        self.__alerts.extend(new_alerts)                  # добавляем новые тревоги в общий список
        return new_alerts

    # ---------- 4.4 Свойства только для чтения ----------
    @property
    def queue_size(self):
        return len(self.__queue)

    @property
    def processed_count(self):
        return len(self.__processed)

    @property
    def alerts(self):
        return list(self.__alerts)    # отдаём копию, чтобы список нельзя было испортить снаружи


# =====================================================================
# БЛОК 5. Демонстрационный сценарий
# =====================================================================
if __name__ == "__main__":

    csv_text = """
sensor_type,value,timestamp
cpu_load_percent,68.5,2026-11-26 10:00:00
ram_usage_gb,14.2,2026-11-26 10:05:00
cpu_load_percent,97.0,2026-11-26 10:10:00
"""

    json_text = """
[
    {"sensor_type": "gpu_temp_c", "value": 74.0, "timestamp": "2026-11-26 10:10:00"},
    {"sensor_type": "gpu_temp_c", "value": 91.5, "timestamp": "2026-11-26 10:15:00"},
    {"sensor_type": "network_ping_ms", "value": 18.4, "timestamp": "2026-11-26 10:20:00"},
    {"sensor_type": "disk_free_gb", "value": 120.0, "timestamp": "2026-11-26 10:25:00"}
]
"""

    processor = DataProcessor()

    # 5.1 Настраиваем пороги (словарь)
    processor.add_threshold("cpu_load_percent", 0, 90)
    processor.add_threshold("ram_usage_gb", 0, 15)
    processor.add_threshold("gpu_temp_c", 30, 85)
    processor.add_threshold("network_ping_ms", 0, 100)
    processor.add_threshold("old_sensor", 0, 1)
    processor.remove_threshold("old_sensor")                  # удаление порога
    print("Порог для gpu_temp_c:", processor.find_threshold("gpu_temp_c"))
    print("Порог для old_sensor:", processor.find_threshold("old_sensor"))

    # 5.2 Наполняем очередь из разных источников + одно измерение вручную
    processor.load_from_source(CsvDataSource(csv_text))
    processor.load_from_source(JsonDataSource(json_text))
    processor.add_measurement(Measurement("ram_usage_gb", 15.8, "2026-11-26 10:30:00"))
    print("В очереди:", processor.queue_size)

    # 5.3 Удаление из очереди всех измерений одного типа
    removed = processor.remove_measurements("network_ping_ms")
    print("Удалено из очереди network_ping_ms:", removed)
    print("В очереди:", processor.queue_size)

    # 5.4 Обработка потока
    print("\n--- Обработка потока ---")
    processor.process_stream()

    # 5.5 Итоги и поиск
    print("\n--- Итоги ---")
    print("Обработано:", processor.processed_count, "| в очереди осталось:", processor.queue_size)
    print("Всего тревог:", len(processor.alerts))
    print("Найденные измерения gpu_temp_c:")
    for m in processor.find_measurements("gpu_temp_c"):
        print("  ", m)
