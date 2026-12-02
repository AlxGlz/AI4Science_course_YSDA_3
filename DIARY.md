# Дневник ДЗ №3

## 2026-11-30T12:55+03:00 · Инструмент сверки отказов второго пика

[порождено] AI4Science / dp:deepseek-flash — сделал инструмент MCP `check_refusals` (`tool/refusals_mcp.py`, запуск `tool/refusals-tools-mcp`) на основе образца `text_tools_mcp.py`. Инструмент берёт таблицу из черновика (markdown или CSV), отбирает строки `peak=второй` и сверяет с `inputs/refusals.csv`: каждый метод ровно один раз, `expected`/`successes`/`refusals` совпадают с файлом результатов и между собой (`expected = successes + refusals`). Сохранены типы аргументов, строка документации и режимы `--selftest` и `--check`.

[источник] `python3 tool/refusals_mcp.py --selftest` → код 0, «проверки пройдены». `python3 check_hw3.py` → 9 из 18, все пять проверок инструмента «да» (сценарий, метка и отчёт ещё не сделаны).

[порождено] AI4Science / dp:deepseek-flash — проверка на простой ошибке. В `examples/draft.md` поставил Баттерворту `successes=5250, refusals=0` вместо `5249/1`. `--check` вернул `ok: false` с двумя замечаниями: «строка 12 (butterworth_0.50_20.0_N4): successes = 5250, в файле результатов 5249» и «refusals = 0, в файле результатов 1». Агент в отдельном сеансе (`ai4science run -m dp:deepseek-flash`, запрос без имени инструмента) сам вызвал `check_refusals` и ответил «Не сходится», указав ту же строку. После правки — `ok: true`, `issues: []`. Черновик возвращён в согласованное состояние.

[источник] Сеансы `20261130_7` (согласованный черновик) и `20261130_8` (ошибка). Счётчик DeepSeek: 1 091 962 → 1 154 248 токенов за два прогона.

## 2026-11-30T15:27+03:00 · Роли сценария под задачу второго пика

[порождено] AI4Science / dp:deepseek-flash — переписал `scenario/task.md` под таблицу отказов второго пика ФПГ (три метода, `expected`/`successes`/`refusals`, доля отказов Баттерворта). Поправил `scenario/roles/critic.md`: сверка через `check_refusals` или `python3 tool/refusals_mcp.py --check bus/draft_{round}.md`, отдельный пересчёт доли по CSV, первая строка рецензии — `ВЕРДИКТ: принято`/`ВЕРДИКТ: отклонено`, черновик правит генератор. Поправил `scenario/roles/generator.md`: отбор строк `peak=второй` из `inputs/refusals.csv`, таблица по трём методам, доля отказов, со второго раунда — чтение `bus/review_{prev}.md` и исправления.

[источник] `bash -n scenario/run_scenario.sh` → код 0. `scenario/state` и `bus/` отсутствуют — сценарий начнётся с раунда 1, шаг generator. Единицы доли отказов у ролей совпадают: `1 / 5250 × 100 = 0,019 %` (в CSV `0.019048`), обе роли считают в процентах с тремя знаками. Модель сеанса — `dp:deepseek-flash` (`echo $GOOSE_MODEL`).

## 2026-12-02T15:45+03:00 · Отчёт §2–§4 и прогон сценария в tmux

[порождено] AI4Science / dp:deepseek-flash — заполнил §2 (вызов `check_refusals` по запросу без имени инструмента), §3 (сценарий генератор — критик, принят в раунде 1) и §4 (запуск в tmux на своей машине в WSL, состояние на момент повторного подключения, расход токенов) в REPORT.md. Утверждения критика из `bus/review_1.md` перепроверил сам: `check_refusals` на `bus/draft_1.md` → `ok: true`, `issues: []`; `python3 tool/refusals_mcp.py --check bus/draft_1.md` → exit 0; доля отказов `100 × 1 / 5250 = 0.0190476…` % по `inputs/refusals.csv`.

[источник] `evidence/tool-session.txt`, `bus/draft_1.md`, `bus/review_1.md`, `evidence/tmux-after.txt`, `evidence/journal-after.txt`, `evidence/tokens-before.txt`, `evidence/tokens-after.txt`, `scenario/journal.log`, `scenario/state`. Счётчик DeepSeek между замерами вырос на 76 742 токена (13 899 898 → 13 976 640); это наша оценка расхода за прогон сценария, других сеансов по двум замерам не видно. `python3 check_hw3.py` → 17 из 18, не хватает только метки git `hw3`.

## 2026-12-02T15:54+03:00 · Отчёт дописан целиком (§1–§7)

[порождено] AI4Science / dp:deepseek-flash — дописал §1 (зачем нужен `check_refusals`, сигнатура и докстрока из `tool/refusals_mcp.py`, `--selftest`), §5 (повтор с первого раунда через удаление `scenario/state` и `bus/`, окружение, фактический вывод `check_hw3.py`), §6 (ошибка в таблице и зацикливание на конкретных примерах), §7 (таблица авторства). §2–§4 были заполнены ранее в этой сессии и не менялись.

[источник] `python3 tool/refusals_mcp.py --selftest` → код 0. `python3 tool/refusals_mcp.py --check /tmp/hw3demo/bad_counts.md` → `ok: false`, замечания по строке 11 (successes 5250 вместо 5249, refusals 0 вместо 1); `--check /tmp/hw3demo/dup.md` → `ok: false`, «метод raw встречается 2 раза (строки [9, 10])». Оба вызова `--check` завершаются с кодом 0 даже при `ok: false` — в рецензии критика `exit=0` ничего не доказывает. `python3 check_hw3.py` → 17 из 18, код 1; не пройден только пункт «метка git hw3 существует».

## 2026-12-02 · Итоговая проверка ДЗ №3

[порождено] Codex — обновил ссылку на версию по метке `hw3` и команды воспроизведения в отчёте. Уточнил авторство формулировки запроса и инструкций для ролей. Предыдущий результат 17 из 18 в дневнике относится к проверке до создания метки.

[источник] `python3 check_hw3.py` в Ubuntu WSL — 18 из 18, код 0. Сверка `bus/draft_1.md` с `inputs/refusals.csv` — три метода, `ok: true`, `issues: []`.

[порождено] Codex — в итоговую сдачу вошёл один MCP-инструмент, `check_refusals`. В прежних прогонах четыре дополнительные проверки относились к учебному примеру `text_lint`.

[источник] Финальная версия в WSL: `python3 check_hw3.py` — 14 из 14, код 0.
