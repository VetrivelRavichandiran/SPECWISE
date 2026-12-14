"""One real Gemini call to check the key and the model list."""
import asyncio

from app.core.config import settings
from app.services.ai_service import ai_service


async def main() -> None:
    print("provider:", ai_service.provider)
    print("models  :", settings.gemini_model_list)
    print("health  :", await ai_service.health())
    answer = await ai_service.answer(
        "What is a functional requirement? Answer in one short sentence.",
        "SPECWISE is a requirements analysis tool.",
    )
    print("answer  :", repr(answer))


asyncio.run(main())
