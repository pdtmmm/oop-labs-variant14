# =====================================================================
# Модульные тесты к лабораторной №7 (паттерн Стратегия)
# Запуск:  python -m unittest -v test_lab7.py
#
# unittest - стандартный модуль Python для тестов:
#   класс-наследник unittest.TestCase = набор тестов,
#   каждый метод, который начинается с test_, = один тест,
#   assertEqual / assertIsNone / assertIsNotNone / assertRaises - проверки.
#   setUp() выполняется перед КАЖДЫМ тестом (готовит свежие объекты).
# =====================================================================

import unittest
from lab7 import (Measurement, CsvDataSource, AnomalyStrategy,
                  ThresholdStrategy, SpikeStrategy, DataProcessor)


# =====================================================================
# БЛОК 1. Тесты стратегии "проверка по порогу"
# =====================================================================
class TestThresholdStrategy(unittest.TestCase):

    def setUp(self):
        self.strategy = ThresholdStrategy()
        self.strategy.add_threshold("cpu", 0, 90)

    def test_value_inside_limits_is_normal(self):
        self.assertIsNone(self.strategy.check(Measurement("cpu", 50)))

    def test_value_on_border_is_normal(self):
        # ровно на границе - ещё норма
        self.assertIsNone(self.strategy.check(Measurement("cpu", 90)))

    def test_value_above_max_is_anomaly(self):
        result = self.strategy.check(Measurement("cpu", 95))
        self.assertIsNotNone(result)
        self.assertIn("выше максимума", result)

    def test_value_below_min_is_anomaly(self):
        result = self.strategy.check(Measurement("cpu", -1))
        self.assertIn("ниже минимума", result)

    def test_unknown_sensor_is_not_checked(self):
        self.assertIsNone(self.strategy.check(Measurement("ram", 1000)))

    def test_remove_and_find_threshold(self):
        self.assertEqual(self.strategy.find_threshold("cpu"), (0, 90))
        self.strategy.remove_threshold("cpu")
        self.assertIsNone(self.strategy.find_threshold("cpu"))

    def test_wrong_threshold_raises_error(self):
        with self.assertRaises(ValueError):
            self.strategy.add_threshold("gpu", 100, 10)


# =====================================================================
# БЛОК 2. Тесты стратегии "проверка на скачок"
# =====================================================================
class TestSpikeStrategy(unittest.TestCase):

    def setUp(self):
        self.strategy = SpikeStrategy()
        self.strategy.set_max_jump("temp", 10)

    def test_first_value_is_never_anomaly(self):
        self.assertIsNone(self.strategy.check(Measurement("temp", 1000)))

    def test_small_change_is_normal(self):
        self.strategy.check(Measurement("temp", 20))
        self.assertIsNone(self.strategy.check(Measurement("temp", 25)))

    def test_big_jump_up_is_anomaly(self):
        self.strategy.check(Measurement("temp", 20))
        self.assertIn("скачок", self.strategy.check(Measurement("temp", 45)))

    def test_big_jump_down_is_anomaly(self):
        self.strategy.check(Measurement("temp", 45))
        self.assertIsNotNone(self.strategy.check(Measurement("temp", 20)))

    def test_sensors_are_tracked_separately(self):
        # скачок считается только между показаниями ОДНОГО типа датчика
        self.strategy.set_max_jump("hum", 10)
        self.strategy.check(Measurement("temp", 20))
        self.strategy.check(Measurement("hum", 80))
        self.assertIsNone(self.strategy.check(Measurement("temp", 22)))

    def test_wrong_jump_raises_error(self):
        with self.assertRaises(ValueError):
            self.strategy.set_max_jump("temp", 0)


# =====================================================================
# БЛОК 3. Тесты контекста DataProcessor со стратегиями
# =====================================================================
class TestDataProcessorWithStrategies(unittest.TestCase):

    def setUp(self):
        self.threshold = ThresholdStrategy()
        self.threshold.add_threshold("cpu", 0, 90)
        self.spike = SpikeStrategy()
        self.spike.set_max_jump("cpu", 20)
        self.csv_text = """
sensor_type,value,timestamp
cpu,30,2026-11-26 10:00:00
cpu,70,2026-11-26 10:01:00
cpu,95,2026-11-26 10:02:00
"""

    def test_without_strategies_no_alerts(self):
        processor = DataProcessor()
        processor.load_from_source(CsvDataSource(self.csv_text))
        self.assertEqual(processor.process_stream(verbose=False), [])

    def test_only_threshold_strategy(self):
        processor = DataProcessor()
        processor.add_strategy(self.threshold)
        processor.load_from_source(CsvDataSource(self.csv_text))
        self.assertEqual(len(processor.process_stream(verbose=False)), 1)      # только 95 > 90

    def test_both_strategies(self):
        processor = DataProcessor()
        processor.add_strategy(self.threshold)
        processor.add_strategy(self.spike)
        processor.load_from_source(CsvDataSource(self.csv_text))
        alerts = processor.process_stream(verbose=False)
        self.assertEqual(len(alerts), 2)                          # 30->70 скачок, 95 - порог
        self.assertEqual(processor.queue_size, 0)
        self.assertEqual(processor.processed_count, 3)

    def test_remove_strategy(self):
        processor = DataProcessor()
        processor.add_strategy(self.spike)
        processor.remove_strategy(self.spike)
        processor.load_from_source(CsvDataSource(self.csv_text))
        self.assertEqual(processor.process_stream(verbose=False), [])

    def test_new_strategy_without_changing_processor(self):
        # главное преимущество паттерна: новая проверка - новый класс,
        # DataProcessor при этом не меняется
        class NegativeValueStrategy(AnomalyStrategy):
            def check(self, measurement):
                if measurement.value < 0:
                    return "отрицательное значение"
                return None

        processor = DataProcessor()
        processor.add_strategy(NegativeValueStrategy())
        processor.add_measurement(Measurement("cpu", -5))
        processor.add_measurement(Measurement("cpu", 5))
        self.assertEqual(len(processor.process_stream(verbose=False)), 1)

    def test_abstract_strategy_cannot_be_created(self):
        with self.assertRaises(TypeError):
            AnomalyStrategy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
