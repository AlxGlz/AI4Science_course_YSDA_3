"""refusals_mcp — инструмент сверки таблицы отказов второго пика ФПГ с файлом результатов.

Один инструмент: `check_refusals` берёт таблицу из черновика статьи (markdown или CSV),
находит в ней строки по второму пику и сверяет их с `inputs/refusals.csv`:
каждый метод встречается ровно один раз, а числа `expected`, `successes`, `refusals`
совпадают с файлом результатов и между собой (expected = successes + refusals).

За основу взят образец `text_tools_mcp.py` из стартового набора ДЗ 3: сохранены типы
аргументов, строка документации и режим `--selftest`.

Проверка без агента:      python tool/refusals_mcp.py --selftest
Сверка из командной строки: python tool/refusals_mcp.py --check examples/draft.md
Зависимости: пакет `mcp` (для режима сервера) и стандартная библиотека.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

try:                       # пакет mcp 1.x
    from mcp.server.fastmcp import FastMCP
except ImportError:
    try:                   # пакет mcp 2.x
        from mcp.server.mcpserver import MCPServer as FastMCP
    except ImportError:    # без пакета mcp работают режимы --selftest и --check
        class FastMCP:     # type: ignore[no-redef]
            def __init__(self, name: str) -> None:
                self.name = name

            def tool(self):
                return lambda f: f

            def run(self) -> None:
                sys.exit("нет пакета mcp: запускайте интерпретатором из окружения учебного агента")

if sys.platform == "win32":  # протокол MCP — UTF-8
    for _stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass

mcp = FastMCP("refusals-tools")

PEAK = "второй"
COUNTERS = ("expected", "successes", "refusals")
DEFAULT_REFERENCE = "inputs/refusals.csv"


# ---------------------------------------------------------------- эталон

def load_reference(path: str | Path) -> dict[str, dict[str, int]]:
    """Строки эталонного CSV по второму пику: method -> {expected, successes, refusals}."""
    f = Path(path).expanduser()
    if not f.is_file():
        raise FileNotFoundError(f"нет файла результатов {path}")
    with f.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"{path}: пустая таблица")
    missing = {"method", "peak", *COUNTERS} - set(rows[0])
    if missing:
        raise ValueError(f"{path}: нет колонок {sorted(missing)}")
    ref: dict[str, dict[str, int]] = {}
    for row in rows:
        if row["peak"].strip() != PEAK:
            continue
        method = row["method"].strip()
        if method in ref:
            raise ValueError(f"{path}: метод {method} встречается в эталоне дважды")
        ref[method] = {k: int(row[k]) for k in COUNTERS}
    if not ref:
        raise ValueError(f"{path}: нет строк с peak={PEAK}")
    return ref


# ---------------------------------------------------------------- разбор черновика

def _split_row(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip().strip("`*") for c in body.split("|")]


def _is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c) for c in cells)


def _to_int(cell: str) -> int | None:
    digits = re.sub(r"[^\d]", "", cell)
    return int(digits) if digits else None


def parse_draft(text: str) -> tuple[list[dict], list[str]]:
    """Таблицы черновика: строки по второму пику и замечания к формату.

    Понимает markdown-таблицы (с заголовком) и CSV. Строки других пиков пропускаются.
    """
    lines = text.splitlines()
    rows: list[dict] = []
    problems: list[str] = []
    header: list[str] | None = None
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            header = None
            continue
        if "|" in stripped:
            cells = _split_row(stripped)
            if _is_separator(cells):
                continue
            lowered = [c.lower() for c in cells]
            if "method" in lowered and "peak" in lowered:
                header = lowered
                continue
            if header is None:
                continue
            row = dict(zip(header, cells))
        elif "," in stripped and header is None and "method" in stripped.lower():
            header = [c.strip().lower() for c in stripped.split(",")]
            continue
        elif "," in stripped and header is not None:
            row = dict(zip(header, [c.strip() for c in stripped.split(",")]))
        else:
            continue
        if row.get("peak", "").strip() != PEAK:
            continue
        method = row.get("method", "").strip()
        if not method:
            problems.append(f"строка {number}: нет имени метода")
            continue
        values: dict[str, int | None] = {}
        for key in COUNTERS:
            if key not in row:
                problems.append(f"строка {number} ({method}): нет колонки {key}")
                values[key] = None
            else:
                values[key] = _to_int(row[key])
                if values[key] is None:
                    problems.append(f"строка {number} ({method}): {key} не число: «{row[key]}»")
        rows.append({"line": number, "method": method, **values})
    return rows, problems


# ---------------------------------------------------------------- сверка

def compare(rows: list[dict], ref: dict[str, dict[str, int]]) -> list[str]:
    """Замечания: кратность методов, расхождение чисел, нарушение expected = successes + refusals."""
    issues: list[str] = []
    seen: dict[str, list[int]] = {}
    for row in rows:
        seen.setdefault(row["method"], []).append(row["line"])
    for method, where in seen.items():
        if len(where) > 1:
            issues.append(f"метод {method} встречается {len(where)} раза (строки {where}), ожидался один")
        if method not in ref:
            issues.append(f"метод {method} (строка {where[0]}) отсутствует в файле результатов")
    for method in ref:
        if method not in seen:
            issues.append(f"метод {method} есть в файле результатов, но не в таблице черновика")
    for row in rows:
        method = row["method"]
        if method not in ref:
            continue
        for key in COUNTERS:
            got, want = row[key], ref[method][key]
            if got is not None and got != want:
                issues.append(f"строка {row['line']} ({method}): {key} = {got}, в файле результатов {want}")
        if None not in (row["expected"], row["successes"], row["refusals"]):
            if row["expected"] != row["successes"] + row["refusals"]:
                issues.append(
                    f"строка {row['line']} ({method}): expected {row['expected']} ≠ "
                    f"successes {row['successes']} + refusals {row['refusals']}"
                )
    return issues


def check(draft_text: str, reference: str | Path = DEFAULT_REFERENCE) -> dict:
    """Полная сверка: разбор черновика, эталон, замечания, итог."""
    ref = load_reference(reference)
    rows, problems = parse_draft(draft_text)
    issues = problems + compare(rows, ref)
    return {
        "ok": not issues,
        "methods_in_draft": len(rows),
        "methods_in_reference": len(ref),
        "rows": rows,
        "issues": issues,
    }


@mcp.tool()
def check_refusals(draft_path: str, reference: str = DEFAULT_REFERENCE) -> str:
    """Сверить таблицу отказов второго пика ФПГ из черновика статьи с файлом результатов.
    Вызывать перед сдачей раздела с таблицей методов: проверяет, что каждый метод
    встречается ровно один раз и что expected, successes, refusals совпадают с файлом
    результатов и между собой (expected = successes + refusals).

    draft_path — путь к черновику .md или .csv с таблицей (колонки method, peak, expected,
    successes, refusals) относительно папки проекта.
    reference — путь к файлу результатов, по умолчанию inputs/refusals.csv.
    Возвращает JSON: ok, число методов в черновике и в эталоне, разобранные строки и
    список замечаний с номерами строк. Только чтение, файлы не меняются.
    """
    f = Path(draft_path).expanduser()
    if not f.is_file():
        return json.dumps({"error": f"нет файла {draft_path}"}, ensure_ascii=False)
    try:
        result = check(f.read_text(encoding="utf-8", errors="replace"), reference)
    except (FileNotFoundError, ValueError) as exc:
        return json.dumps({"error": str(exc)}, ensure_ascii=False)
    return json.dumps({"file": draft_path, **result}, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- проверка без агента

GOOD_DRAFT = """\
| method | peak | expected | successes | refusals |
|---|---|---|---|---|
| raw | второй | 5250 | 5250 | 0 |
| moving_average_11 | второй | 5250 | 5250 | 0 |
| butterworth_0.50_20.0_N4 | второй | 5250 | 5249 | 1 |
"""

BAD_DRAFT = """\
| method | peak | expected | successes | refusals |
|---|---|---|---|---|
| raw | второй | 5250 | 5250 | 0 |
| raw | второй | 5250 | 5250 | 0 |
| butterworth_0.50_20.0_N4 | второй | 5250 | 5249 | 0 |
"""


def selftest() -> None:
    ref = load_reference(DEFAULT_REFERENCE)
    assert set(ref) == {"raw", "moving_average_11", "butterworth_0.50_20.0_N4"}, ref
    assert ref["butterworth_0.50_20.0_N4"]["refusals"] == 1, ref

    good = check(GOOD_DRAFT)
    assert good["ok"] and good["issues"] == [], good
    assert good["methods_in_draft"] == 3, good

    bad = check(BAD_DRAFT)
    assert not bad["ok"], bad
    text = " ".join(bad["issues"])
    assert "raw встречается 2 раза" in text, bad
    assert "refusals = 0, в файле результатов 1" in text, bad
    assert "moving_average_11 есть в файле результатов, но не в таблице" in text, bad

    # строка первого пика не должна попадать в сверку
    first_peak = "| raw | первый | 7885 | 7885 | 0 |\n" + GOOD_DRAFT
    assert check(first_peak)["ok"], check(first_peak)

    print("check_refusals: проверки пройдены; пример замечания:",
          json.dumps(bad["issues"][0], ensure_ascii=False))


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif "--check" in sys.argv:          # тот же инструмент из командной строки: --check <файл>
        args = sys.argv[sys.argv.index("--check") + 1:]
        if not args:
            sys.exit("использование: --check <черновик> [эталон]")
        print(check_refusals(args[0], args[1] if len(args) > 1 else DEFAULT_REFERENCE))
    else:
        mcp.run()
