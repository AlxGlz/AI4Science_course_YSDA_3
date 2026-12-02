роль: генератор
раунд: 1
основано на: README.md, scenario/task.md, inputs/refusals.csv

# Отказы измерителя второго пика ФПГ

| method | peak | expected | successes | refusals |
|---|---|---|---|---|
| raw | второй | 5250 | 5250 | 0 |
| moving_average_11 | второй | 5250 | 5250 | 0 |
| butterworth_0.50_20.0_N4 | второй | 5250 | 5249 | 1 |

Доля отказов Баттерворта: 1 / 5250 = 0.019 %.
