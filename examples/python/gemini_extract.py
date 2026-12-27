"""Turn a messy customer message into clean, checked data with Gemini.

Run:  python gemini_extract.py < ticket.txt
Needs GEMINI_API_KEY.
"""
import os
import sys
from typing import Literal

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")


class Ticket(BaseModel):
    summary: str
    product_area: str
    severity: Literal["low", "medium", "high"]
    customer_wants: str
    missing_information: list[str]


def extract(client: genai.Client, text: str) -> Ticket:
    response = client.models.generate_content(
        model=MODEL,
        contents=text,
        config=types.GenerateContentConfig(
            system_instruction="Extract the support ticket. Use only facts from the message. "
            "List anything an engineer would still need to ask as missing information.",
            response_mime_type="application/json",
            response_schema=Ticket,  # the reply must match the Ticket class
            max_output_tokens=16000,
        ),
    )
    # A reply can be cut off or declined, so check before you trust it.
    reason = response.candidates[0].finish_reason if response.candidates else "no reply"
    if reason != types.FinishReason.STOP or not isinstance(response.parsed, Ticket):
        raise RuntimeError(f"No usable answer (finish reason: {reason})")
    if response.usage_metadata:
        usage = response.usage_metadata
        print(f"Tokens: {usage.prompt_token_count} in, {usage.candidates_token_count} out", file=sys.stderr)
    return response.parsed


def main() -> None:
    try:
        client = genai.Client(
            http_options=types.HttpOptions(
                timeout=60_000,  # milliseconds
                retry_options=types.HttpRetryOptions(attempts=4),
            )
        )
        ticket = extract(client, sys.stdin.read())
    except errors.APIError as e:
        sys.exit(f"The API returned an error ({e.code}): {e.message}")
    except (ValueError, RuntimeError) as e:  # ValueError: for example, no API key set
        sys.exit(str(e))
    print(ticket.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
