#!/usr/bin/env python3
"""Живой аудит 18 шаблонов конструктора на Алисе и DeepSeek, с возобновлением после сбоя."""

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import ssl
import subprocess
import time
from pathlib import Path
from urllib import request as urlrequest

import certifi

KOREN = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = KOREN / "docs" / "PROMPT-TRENER-KONSTRUKTOR-RESULTATY.json"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cases():
    raw = subprocess.run(
        ["node", str(KOREN / "tools" / "sobrat-proverku-konstruktora.js")],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", choices=["alice", "deepseek"], default=["alice", "deepseek"])
    parser.add_argument("--limit", type=int, default=36, help="максимум новых платных вызовов")
    parser.add_argument("--delay", type=float, default=0.5)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    launcher = load_module("trener_launcher", KOREN / "tools" / "zapustit-trener.py")
    launcher.load_env(KOREN / ".env")
    missing = [name for name in ("YANDEX_AI_API_KEY", "YANDEX_AI_FOLDER_ID") if not os.environ.get(name)]
    if missing:
        raise SystemExit("Нет локальных переменных: " + ", ".join(missing) + ". Создайте .env по README.")

    items = cases()
    if any(len(item["prompt"]) > 4000 for item in items):
        raise SystemExit("Один из промптов длиннее 4000 знаков — набор нужно разобрать до вызовов.")
    hashes = {item["id"]: hashlib.sha256(item["prompt"].encode("utf-8")).hexdigest() for item in items}
    if args.output.exists():
        data = json.loads(args.output.read_text(encoding="utf-8"))
        if data.get("hashes") != hashes:
            raise SystemExit("Набор промптов изменился: используйте новый --output, не смешивайте замеры.")
    else:
        data = {
            "schema": 1,
            "created_at": datetime.datetime.now().astimezone().isoformat(),
            "hashes": hashes,
            "cases": items,
            "results": [],
        }

    done = {(r["case_id"], r["model"]) for r in data["results"] if r["ok"]}
    planned = [(item, model) for model in args.models for item in items if (item["id"], model) not in done]
    if len(planned) > args.limit:
        raise SystemExit(f"Запрошено {len(planned)} новых вызовов, лимит {args.limit}. Используйте --limit осознанно.")
    api = load_module("prompt_trener_api", KOREN / "api" / "proverit-prompt.py")
    context = ssl.create_default_context(cafile=certifi.where())

    def transport(request, timeout):
        return urlrequest.urlopen(request, timeout=timeout, context=context)

    errors_streak = 0
    for item, model in planned:
        started = time.monotonic()
        print(f"{item['id']} · {model}: вызов", flush=True)
        try:
            report = api.call_yandex(
                {"role": "teacher", "model": model, "prompt": item["prompt"]},
                dict(os.environ), transport,
            )
            result = {"case_id": item["id"], "model": model, "ok": True, "report": report}
            errors_streak = 0
        except api.ApiError as exc:
            result = {"case_id": item["id"], "model": model, "ok": False, "error": {"status": exc.status, "message": exc.message}}
            errors_streak += 1
        result["duration_ms"] = round((time.monotonic() - started) * 1000)
        result["checked_at"] = datetime.datetime.now().astimezone().isoformat()
        data["results"].append(result)
        args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  {'получен отчёт' if result['ok'] else 'ошибка'} · {result['duration_ms']} мс", flush=True)
        if errors_streak >= 3:
            print("Три ошибки подряд: остановка, прогресс сохранён для возобновления.", flush=True)
            break
        time.sleep(args.delay)

    latest = {(r["case_id"], r["model"]): r for r in data["results"]}
    for model in args.models:
        selected = [r for (case_id, result_model), r in latest.items() if result_model == model]
        counts = {status: 0 for status in ("enough", "clarify", "missing")}
        advice = 0
        for result in selected:
            if not result["ok"]:
                continue
            for criterion in result["report"]["criteria"].values():
                counts[criterion["status"]] += 1
            advice += result["report"]["advice"] is not None
        errors = sum(not r["ok"] for r in selected)
        print(f"{model}: отчётов {sum(r['ok'] for r in selected)}, ошибок {errors}, статусы {counts}, advice {advice}")
    print(f"Результаты: {args.output}")


if __name__ == "__main__":
    main()
