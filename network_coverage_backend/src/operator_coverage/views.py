from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
async def get_operator_coverage(request) -> JsonResponse:
    """View to get operator coverage for a list of addresses."""
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed"}, status=405)
