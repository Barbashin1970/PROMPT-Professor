#!/usr/bin/env python3
"""Проверки API бонусного урока 3 на подставном провайдере и по живому локальному HTTP."""

import http.client
import importlib.util
import json
import os
import shutil
import subprocess
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib import error as urlerror

KOREN = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("prompt_trener_api", KOREN / "api" / "proverit-prompt.py")
api = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api)


def valid_model_response():
    return {
        "criteria": {
            "goal": {"status": "enough", "reason": "Цель указана."},
            "context": {"status": "enough", "reason": "Контекст указан."},
            "constraints": {"status": "enough", "reason": "Ограничения указаны."},
            "format": {"status": "enough", "reason": "Формат указан."},
        },
        "advice": None,
        "comment": "Запрос конкретен: виден результат и учебный контекст.",
    }


def payload(model="alice", role="student"):
    return {"role": role, "model": model, "prompt": "Сделай тест", "demo_token": "demo"}


def environ():
    return {
        "YANDEX_AI_API_KEY": "test-key",
        "YANDEX_AI_FOLDER_ID": "test-folder",
        "PROMPT_TRENER_DEMO_TOKEN": "demo",
    }


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, _limit=-1):
        return self.data


def transport_with(report):
    calls = []

    def transport(request, timeout):
        calls.append((request, timeout))
        upstream = {"choices": [{"message": {"content": json.dumps(report, ensure_ascii=False)}}]}
        return FakeResponse(json.dumps(upstream, ensure_ascii=False).encode("utf-8"))

    return transport, calls


class ApiTests(unittest.TestCase):
    def setUp(self):
        with api._RATE_LOCK:
            api._RATE_CALLS.clear()

    def test_models_routing_headers_and_output(self):
        for alias, model_id in api.MODELS.items():
            with self.subTest(model=alias):
                transport, calls = transport_with(valid_model_response())
                result = api.call_yandex(payload(alias), environ(), transport)
                request, timeout = calls[0]
                body = json.loads(request.data)
                self.assertEqual(body["model"], f"gpt://test-folder/{model_id}")
                self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
                self.assertEqual(body["max_tokens"], 800)
                self.assertEqual(request.headers["Openai-project"], "test-folder")
                self.assertEqual(request.headers["X-data-logging-enabled"], "false")
                self.assertEqual(timeout, 30)
                self.assertEqual(result["model"], alias)

    def test_schema_and_fenced_json(self):
        raw = "```json\n" + json.dumps(valid_model_response()) + "\n```"
        self.assertIsNone(api.validate_report(api.extract_json(raw), "alice")["advice"])
        for mutation in (
            lambda d: d["criteria"].pop("goal"),
            lambda d: d["criteria"]["goal"].update(status="perfect"),
            lambda d: d.update(extra=True),
            lambda d: d.update(advice={"kind": "many", "text": "Два совета"}),
        ):
            data = valid_model_response()
            mutation(data)
            with self.assertRaises(api.ApiError):
                api.validate_report(data, "alice")

    def test_input_rejected_before_provider(self):
        for value in ("", "   ", "x" * 4001):
            with self.subTest(length=len(value)):
                data = payload()
                data["prompt"] = value
                with self.assertRaises(api.ApiError):
                    api.validate_payload(data)
        data = payload()
        data["unexpected"] = "field"
        with self.assertRaises(api.ApiError):
            api.validate_payload(data)

    def test_access_and_rate_limit(self):
        with self.assertRaises(api.ApiError) as missing:
            api.check_live_access(payload(), {}, "test")
        self.assertEqual(missing.exception.status, 503)
        with self.assertRaises(api.ApiError) as wrong:
            api.check_live_access({**payload(), "demo_token": "wrong"}, environ(), "test")
        self.assertEqual(wrong.exception.status, 403)
        for _ in range(api.RATE_LIMIT_PER_MINUTE):
            api.check_live_access(payload(), environ(), "test")
        with self.assertRaises(api.ApiError) as limited:
            api.check_live_access(payload(), environ(), "test")
        self.assertEqual(limited.exception.status, 429)

    def test_provider_errors_do_not_become_fake_reports(self):
        def timeout(_request, timeout):
            raise urlerror.URLError("timed out")

        with self.assertRaises(api.ApiError) as timed_out:
            api.call_yandex(payload(), environ(), timeout)
        self.assertEqual(timed_out.exception.status, 504)

        def malformed(_request, timeout):
            return FakeResponse(b'{"choices":[{"message":{"content":"not json"}}]}')

        with self.assertRaises(api.ApiError) as invalid:
            api.call_yandex(payload(), environ(), malformed)
        self.assertEqual(invalid.exception.status, 502)

        def offline(_request, timeout):
            raise urlerror.URLError("network down")

        with self.assertRaises(api.ApiError) as network:
            api.call_yandex(payload(), environ(), offline)
        self.assertEqual(network.exception.status, 502)

        def limited(_request, timeout):
            raise urlerror.HTTPError(_request.full_url, 429, "limit", hdrs=None, fp=None)

        with self.assertRaises(api.ApiError) as provider_limit:
            api.call_yandex(payload(), environ(), limited)
        self.assertEqual(provider_limit.exception.status, 429)


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(api.handler, directory=str(KOREN / "site"))
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        with api._RATE_LOCK:
            api._RATE_CALLS.clear()
        self.old_env = dict(os.environ)
        os.environ.update(environ())

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old_env)

    def request_full(self, data, origin=None, method="POST"):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        body = json.dumps(data).encode("utf-8") if method == "POST" else None
        headers = {"Content-Type": "application/json"}
        if origin:
            headers["Origin"] = origin
        connection.request(method, api.API_PATH, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        result = (response.status, dict(response.getheaders()), json.loads(raw) if raw else None)
        connection.close()
        return result

    def request(self, data):
        status, headers, data = self.request_full(data)
        return status, headers.get("Cache-Control"), data

    def test_cors_preflight_and_post_from_pages(self):
        origin = api.DEFAULT_ALLOWED_ORIGIN
        status, headers, _ = self.request_full(None, origin, method="OPTIONS")
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), origin)
        self.assertEqual(headers.get("Access-Control-Allow-Methods"), "POST, OPTIONS")
        with patch.object(api, "call_yandex", return_value={**valid_model_response(), "model": "alice"}):
            status, headers, data = self.request_full(payload(), origin)
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), origin)
        self.assertEqual(headers.get("Vary"), "Origin")
        self.assertEqual(data["model"], "alice")

    def test_cors_rejects_other_origin(self):
        status, headers, data = self.request_full(None, "https://example.com", method="OPTIONS")
        self.assertEqual(status, 403)
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertIn("error", data)

    def test_real_http_contract(self):
        with patch.object(api, "call_yandex", return_value={**valid_model_response(), "model": "alice"}) as call:
            status, cache, data = self.request(payload())
        self.assertEqual(status, 200)
        self.assertEqual(cache, "no-store")
        self.assertEqual(data["model"], "alice")
        self.assertEqual(len(data["criteria"]), 4)
        call.assert_called_once()

    def test_real_http_error_preserves_error_semantics(self):
        with patch.object(api, "call_yandex", side_effect=api.ApiError(502, "Некорректный ответ модели.")):
            status, _, data = self.request(payload())
        self.assertEqual(status, 502)
        self.assertNotIn("criteria", data)
        self.assertIn("error", data)

    def test_real_http_empty_input_does_not_call_provider(self):
        with patch.object(api, "call_yandex") as call:
            status, _, data = self.request({**payload(), "prompt": " "})
        self.assertEqual(status, 400)
        self.assertIn("error", data)
        call.assert_not_called()

    def test_static_lesson_served_by_same_server(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        connection.request("GET", "/bonus-trener/")
        response = connection.getresponse()
        body = response.read().decode("utf-8")
        connection.close()
        self.assertEqual(response.status, 200)
        self.assertIn("Как проверить и улучшить промпт", body)


class LessonArtifactTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("pandoc"), "для чтения DOCX нужен pandoc")
    def test_docx_contains_static_task_text(self):
        path = KOREN / "site" / "files" / "konspekt-bonus-trener.docx"
        self.assertTrue(path.exists())
        text = subprocess.run(
            ["pandoc", str(path), "-t", "plain"], check=True, capture_output=True, text=True
        ).stdout
        self.assertIn("Для первокурсника. Используй только приложённый текст.", text)
        self.assertIn("Составь 5 вопросов для самопроверки по учебному тексту.", text)
        self.assertIn("Составь 3 вопроса для самопроверки первокурсника по тексту ниже.", text)
        self.assertIn("Составь 3 вопроса для самопроверки первокурсника.", text)
        self.assertNotIn("const API_URL", text)
        self.assertNotIn("<script", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
