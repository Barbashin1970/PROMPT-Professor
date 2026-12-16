#!/usr/bin/env python3
"""Собрать Markdown-статистику из JSON живого аудита конструктора."""

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = KOREN / "docs" / "PROMPT-TRENER-KONSTRUKTOR-RESULTATY.json"
DEFAULT_OUTPUT = KOREN / "docs" / "PROMPT-TRENER-KONSTRUKTOR-STATISTIKA.md"
CRITERIA = (("goal", "Цель"), ("context", "Контекст"), ("constraints", "Ограничения"), ("format", "Формат"))
STATUS_RU = {"enough": "достаточно", "clarify": "уточнить", "missing": "отсутствует"}
MODEL_RU = {"alice": "Алиса", "deepseek": "DeepSeek"}


def percent(part, whole):
    return f"{part / whole * 100:.1f} %" if whole else "нет данных"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    latest = {(r["case_id"], r["model"]): r for r in data["results"]}
    results = list(latest.values())
    if not results:
        raise SystemExit("В файле нет результатов.")
    cases = {item["id"]: item for item in data["cases"]}
    lines = [
        "# Конструктор промптов — статистика живого аудита",
        "",
        f"**Источник:** `{args.input.name}` · **Шаблонов в наборе:** {len(cases)} · "
        f"**Записей:** {len(results)}",
        "",
        "Ожидание для заполненных шаблонов: четыре статуса «достаточно» и отсутствие "
        "навязанной рекомендации. Ошибки API исключены из знаменателя качества и показаны отдельно.",
        "",
        "## Сводка по моделям",
        "",
        "| Модель | Успешных отчётов | Ошибок API | Все 4 достаточны | Без рекомендации | Медиана ответа |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for model in ("alice", "deepseek"):
        selected = [r for r in results if r["model"] == model]
        good = [r for r in selected if r["ok"]]
        all_enough = sum(all(c["status"] == "enough" for c in r["report"]["criteria"].values()) for r in good)
        no_advice = sum(r["report"]["advice"] is None for r in good)
        median = f"{statistics.median(r['duration_ms'] for r in good) / 1000:.1f} с" if good else "нет данных"
        lines.append(
            f"| {MODEL_RU[model]} | {len(good)} | {sum(not r['ok'] for r in selected)} | "
            f"{all_enough}/{len(good)} ({percent(all_enough, len(good))}) | "
            f"{no_advice}/{len(good)} ({percent(no_advice, len(good))}) | {median} |"
        )
    lines.extend(["", "## Распределение статусов", "", "| Модель | Критерий | Достаточно | Уточнить | Отсутствует |", "|---|---|---:|---:|---:|"])
    for model in ("alice", "deepseek"):
        good = [r for r in results if r["model"] == model and r["ok"]]
        for key, label in CRITERIA:
            counts = Counter(r["report"]["criteria"][key]["status"] for r in good)
            lines.append(
                f"| {MODEL_RU[model]} | {label} | {counts['enough']} ({percent(counts['enough'], len(good))}) | "
                f"{counts['clarify']} ({percent(counts['clarify'], len(good))}) | "
                f"{counts['missing']} ({percent(counts['missing'], len(good))}) |"
            )
    lines.extend(["", "## По шаблонам", "", "Статусы в порядке: цель / контекст / ограничения / формат. `+ advice` — модель навязала или предложила правку.", ""])
    for model in ("alice", "deepseek"):
        lines.extend([f"### {MODEL_RU[model]}", "", "| Шаблон | Статусы | Рекомендация | Время |", "|---|---|---|---:|"])
        for case_id, case in cases.items():
            result = next((r for r in results if r["model"] == model and r["case_id"] == case_id), None)
            if result is None:
                lines.append(f"| `{case_id}` | не запускалось | — | — |")
            elif not result["ok"]:
                lines.append(f"| `{case_id}` | ошибка {result['error']['status']} | — | {result['duration_ms'] / 1000:.1f} с |")
            else:
                report = result["report"]
                statuses = " / ".join(STATUS_RU[report["criteria"][key]["status"]] for key, _ in CRITERIA)
                advice = "+ advice" if report["advice"] else "нет"
                lines.append(f"| `{case_id}` | {statuses} | {advice} | {result['duration_ms'] / 1000:.1f} с |")
        lines.append("")
    by_case = {}
    for result in results:
        if result["ok"]:
            by_case.setdefault(result["case_id"], {})[result["model"]] = result["report"]
    disagreements = []
    for case_id, reports in by_case.items():
        if len(reports) < 2:
            continue
        a, d = reports.get("alice"), reports.get("deepseek")
        if not a or not d:
            continue
        different = [label for key, label in CRITERIA if a["criteria"][key]["status"] != d["criteria"][key]["status"]]
        if different or (a["advice"] is None) != (d["advice"] is None):
            disagreements.append((case_id, different, a, d))
    lines.extend(["## Расхождения моделей", "", f"Шаблонов с разными статусами или наличием рекомендации: **{len(disagreements)}**.", ""])
    for case_id, different, a, d in disagreements:
        lines.append(f"- `{case_id}`: {', '.join(different) or 'различие в рекомендации'}; "
                     f"Алиса advice={'да' if a['advice'] else 'нет'}, DeepSeek advice={'да' if d['advice'] else 'нет'}.")
    lines.extend(["", "## Ошибки API", ""])
    errors = [r for r in results if not r["ok"]]
    if not errors:
        lines.append("Ошибок не записано.")
    for result in errors:
        lines.append(f"- `{result['case_id']}` · {MODEL_RU[result['model']]}: "
                     f"{result['error']['status']} — {result['error']['message']}")
    lines.extend(["", "## Ограничения", "", "18 шаблонов — разработочный набор. Он покрывает типы задач и ветвления, "
                  "но не все сочетания ролей, аудиторий, форматов и ползунков. Результат не является "
                  "оценкой эффективности обучения студентов. После настройки инструкции повтор на этом "
                  "наборе считается регрессией; для независимой проверки нужны новые примеры.", ""])
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Статистика: {args.output}; расхождений моделей: {len(disagreements)}, ошибок API: {len(errors)}")


if __name__ == "__main__":
    main()
