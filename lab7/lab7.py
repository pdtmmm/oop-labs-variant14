# =====================================================================
# Лабораторная работа №7. Внедрение паттернов проектирования
# Вариант 14 (чётный): система мониторинга и анализа данных с датчиков
#
# Задание: сделать систему детектирования аномалий расширяемой.
# Паттерн: СТРАТЕГИЯ (Strategy, поведенческий паттерн GoF).
#
# Что было (лабораторная №6):
#   Проверка "выход за min/max" была зашита прямо внутри
#   DataProcessor.process_stream(). Чтобы добавить новую проверку
#   (например, на резкий скачок), пришлось бы переписывать DataProcessor.
#
# Что стало:
#   AnomalyStrategy    - абстрактная стратегия с методом check()
#   ThresholdStrategy  - проверка по порогу (min/max)
#   SpikeStrategy      - проверка на резкий скачок относительно прошлого значения
#   DataProcessor      - "контекст": хранит список стратегий и по очереди
#                        вызывает у них check(), не зная, как они устроены.
#
# Почему выбрана Стратегия:
#   - проверки взаимозаменяемы и имеют общий интерфейс check();
#   - новая проверка = новый класс-наследник, DataProcessor не меняется
#     (принцип открытости/закрытости SOLID);
#   - стратегии можно добавлять и убирать во время работы программы;
#   - каждую стратегию легко протестировать отдельно.
#
# Блоки 1-3 - классы из лабораторных №5-6 без изменений.
# =====================================================================

from collections import deque         # очередь измерений (из лабораторной №6)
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
# БЛОК 4. Паттерн СТРАТЕГИЯ: общий интерфейс проверки аномалий
# =====================================================================
class AnomalyStrategy(ABC):
    # абстрактная стратегия: каждая проверка обязана реализовать check()

    @abstractmethod
    def check(self, measurement: Measurement):
        # вернуть текст аномалии (str), если она найдена, иначе None
        pass


# =====================================================================
# БЛОК 5. Конкретная стратегия 1: проверка по порогу (min/max)
# =====================================================================
class ThresholdStrategy(AnomalyStrategy):
    # словарь порогов переехал сюда из DataProcessor (лабораторная №6)

    def __init__(self):
        self.__thresholds = {}        # {тип датчика: (min, max)}

    def add_threshold(self, sensor_type: str, min_value: float, max_value: float):
        if min_value > max_value:
            raise ValueError("min не может быть больше max")
        self.__thresholds[sensor_type] = (min_value, max_value)

    def remove_threshold(self, sensor_type: str):
        if sensor_type in self.__thresholds:
            del self.__thresholds[sensor_type]

    def find_threshold(self, sensor_type: str):
        return self.__thresholds.get(sensor_type)

    def check(self, measurement: Measurement):
        limits = self.__thresholds.get(measurement.sensor_type)
        if limits is None:                     # для этого типа порог не задан - проверять нечего
            return None
        min_value, max_value = limits
        if measurement.value < min_value:
            return f"порог: ниже минимума {min_value}"
        if measurement.value > max_value:
            return f"порог: выше максимума {max_value}"
        return None                            # всё в норме


# =====================================================================
# БЛОК 6. Конкретная стратегия 2: проверка на резкий скачок
# =====================================================================
class SpikeStrategy(AnomalyStrategy):
    # аномалия = значение изменилось сильнее допустимого по сравнению
    # с ПРЕДЫДУЩИМ показанием того же датчика

    def __init__(self):
        self.__max_jumps = {}         # {тип датчика: максимально допустимый скачок}
        self.__last_values = {}       # {тип датчика: последнее значение} - память стратегии

    def set_max_jump(self, sensor_type: str, max_jump: float):
        if max_jump <= 0:
            raise ValueError("Допустимый скачок должен быть больше нуля")
        self.__max_jumps[sensor_type] = max_jump

    def check(self, measurement: Measurement):
        sensor_type = measurement.sensor_type
        previous = self.__last_values.get(sensor_type)    # прошлое значение этого датчика
        self.__last_values[sensor_type] = measurement.value  # запоминаем текущее на будущее

        if previous is None:                   # первое показание - сравнивать не с чем
            return None
        max_jump = self.__max_jumps.get(sensor_type)
        if max_jump is None:                   # для типа скачок не настроен
            return None

        jump = abs(measurement.value - previous)
        if jump > max_jump:
            return f"скачок: изменение на {jump:.1f} (допустимо {max_jump})"
        return None


# =====================================================================
# БЛОК 7. Контекст паттерна - DataProcessor
# =====================================================================
class DataProcessor:
    # обработчик потока: очередь измерений + список стратегий проверки

    def __init__(self):
        self.__queue = deque()        # очередь измерений (FIFO)
        self.__strategies = []        # список подключённых стратегий
        self.__processed = []         # журнал обработанных измерений
        self.__alerts = []            # журнал аномалий

    # ---------- 7.1 Управление стратегиями ----------
    def add_strategy(self, strategy: AnomalyStrategy):
        self.__strategies.append(strategy)

    def remove_strategy(self, strategy: AnomalyStrategy):
        if strategy in self.__strategies:
            self.__strategies.remove(strategy)

    # ---------- 7.2 Работа с очередью (как в лабораторной №6) ----------
    def add_measurement(self, measurement: Measurement):
        self.__queue.append(measurement)

    def load_from_source(self, source: DataSource):
        for m in source.read_data():
            self.add_measurement(m)

    def remove_measurements(self, sensor_type: str) -> int:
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
        result = []
        for m in self.__processed:
            if m.sensor_type == sensor_type:
                result.append(m)
        return result

    # ---------- 7.3 Обработка потока ----------
    def process_stream(self, verbose: bool = True) -> list:
        # DataProcessor НЕ знает, как проверять: он просто спрашивает каждую стратегию
        # verbose=False - не печатать каждую строку (удобно в тестах)
        new_alerts = []
        while len(self.__queue) > 0:
            m = self.__queue.popleft()
            problems = []
            for strategy in self.__strategies:
                result = strategy.check(m)       # полиморфный вызов
                if result is not None:
                    problems.append(result)

            if len(problems) == 0:
                text = f"{m}  ->  норма"
            else:
                text = f"{m}  ->  АНОМАЛИЯ: " + "; ".join(problems)
                new_alerts.append(text)
            if verbose:
                print(text)

            self.__processed.append(m)

        self.__alerts.extend(new_alerts)
        return new_alerts

    # ---------- 7.4 Свойства только для чтения ----------
    @property
    def queue_size(self):
        return len(self.__queue)

    @property
    def processed_count(self):
        return len(self.__processed)

    @property
    def alerts(self):
        return list(self.__alerts)


# =====================================================================
# БЛОК 8. Демонстрационный сценарий
# =====================================================================
if __name__ == "__main__":

    csv_text = """
sensor_type,value,timestamp
cpu_load_percent,35.0,2026-11-26 10:00:00
cpu_load_percent,38.5,2026-11-26 10:01:00
cpu_load_percent,88.0,2026-11-26 10:02:00
cpu_load_percent,95.0,2026-11-26 10:03:00
"""

    json_text = """
[
    {"sensor_type": "gpu_temp_c", "value": 60.0, "timestamp": "2026-11-26 10:00:00"},
    {"sensor_type": "gpu_temp_c", "value": 62.0, "timestamp": "2026-11-26 10:01:00"},
    {"sensor_type": "gpu_temp_c", "value": 84.0, "timestamp": "2026-11-26 10:02:00"},
    {"sensor_type": "gpu_temp_c", "value": 92.0, "timestamp": "2026-11-26 10:03:00"}
]
"""

    # 8.1 Создаём и настраиваем стратегии
    threshold = ThresholdStrategy()
    threshold.add_threshold("cpu_load_percent", 0, 90)
    threshold.add_threshold("gpu_temp_c", 30, 85)

    spike = SpikeStrategy()
    spike.set_max_jump("cpu_load_percent", 20)     # нагрузка не должна прыгать больше чем на 20 %
    spike.set_max_jump("gpu_temp_c", 15)           # температура - больше чем на 15 градусов

    # 8.2 Подключаем ОБЕ стратегии к обработчику
    processor = DataProcessor()
    processor.add_strategy(threshold)
    processor.add_strategy(spike)

    processor.load_from_source(CsvDataSource(csv_text))
    processor.load_from_source(JsonDataSource(json_text))

    print("=== Проверка двумя стратегиями: порог + скачок ===")
    processor.process_stream()

    # 8.3 Меняем набор стратегий на лету: оставляем только порог
    processor.remove_strategy(spike)
    processor.load_from_source(CsvDataSource(csv_text))
    print("\n=== Те же данные CPU, только стратегия порога ===")
    processor.process_stream()

    print("\nВсего аномалий:", len(processor.alerts))
