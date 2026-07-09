import json

from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

import server as tutor


def _read_json(request):
    if not request.body:
        return {}
    return json.loads(request.body.decode("utf-8"))


def _html_response(body):
    return HttpResponse(body, content_type="text/html; charset=utf-8")


def index(_request):
    return _html_response((tutor.STATIC_DIR / "index.html").read_text(encoding="utf-8"))


def help_page(_request):
    return _html_response(tutor.help_page_html())


def static_file(request):
    path = request.path.lstrip("/")
    file_path = (tutor.STATIC_DIR / path).resolve()
    try:
        file_path.relative_to(tutor.STATIC_DIR.resolve())
    except ValueError:
        return JsonResponse({"error": "Not found"}, status=404)
    if not file_path.exists():
        return JsonResponse({"error": "Not found"}, status=404)
    content_type = "text/plain; charset=utf-8"
    if file_path.suffix == ".css":
        content_type = "text/css; charset=utf-8"
    elif file_path.suffix == ".js":
        content_type = "application/javascript; charset=utf-8"
    return HttpResponse(file_path.read_bytes(), content_type=content_type)


def config_api(_request):
    provider = tutor.active_provider()
    return JsonResponse(
        {
            "provider": provider,
            "configured_provider": tutor.provider_name(),
            "model": tutor.model_for(provider),
            "mock": provider == "mock",
        }
    )


def state_api(_request):
    progress = tutor.load_progress()
    return JsonResponse(
        {
            "state": tutor.level_snapshot(progress),
            "recent_attempts": tutor.recent_attempts(),
        },
        json_dumps_params={"ensure_ascii": False},
    )


@csrf_exempt
def generate_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        payload = _read_json(request)
        korean = payload.get("korean", "").strip()
        state = tutor.level_snapshot(tutor.load_progress())
        if not korean and state["level"] < 4 and not tutor.should_generate_mini_production(state):
            return JsonResponse({"error": "Korean sentence is required."}, status=400)
        exercise = tutor.generate_exercise(korean, state)
        return JsonResponse(
            {
                "exercise": exercise,
                "state": state,
            },
            json_dumps_params={"ensure_ascii": False},
        )
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=500)


@csrf_exempt
def check_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        payload = _read_json(request)
        exercise = payload.get("exercise") or {}
        answer = payload.get("answer", "").strip()
        if not exercise or not answer:
            return JsonResponse({"error": "Exercise and answer are required."}, status=400)
        return JsonResponse(
            {"result": tutor.check_answer(exercise, answer)},
            json_dumps_params={"ensure_ascii": False},
        )
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=500)
