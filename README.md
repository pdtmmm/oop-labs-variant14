# Лабораторные работы №5–8. Система мониторинга и анализа данных с датчиков

**Вариант 14 (чётный).**

| Папка | Лабораторная | Главное |
|---|---|---|
| [`lab5/`](lab5/) | №5. ООП | `Measurement`, абстрактный `DataSource`, наследники `CsvDataSource` и `JsonDataSource`, UML |
| [`lab6/`](lab6/) | №6. Структуры данных | `DataProcessor`: очередь `deque` + словарь порогов `dict`, `process_stream()` |
| [`lab7/`](lab7/) | №7. Паттерны | паттерн Стратегия: `ThresholdStrategy`, `SpikeStrategy`; 19 модульных тестов; отчёт с UML «до/после» |
| [`lab8/`](lab8/) | №8. NumPy / Pandas / Matplotlib | ETL-пайплайн по 5 файлам датчиков, временные ряды, boxplot |

Требования: Python 3.10+. Для лабораторной №8 нужны `pandas numpy matplotlib jupyter`.

История коммитов: по одному коммиту на каждую лабораторную (`git log`).
