"""Turn a messy customer message into clean, checked data with OpenAI.

Run:  python openai_extract.py < ticket.txt
Needs OPENAI_API_KEY.
"""
import os
import sys
from typing import Literal

import openai
from pydantic import BaseModel, ValidationError

MODEL = os.environ.get("OPENAI_MODEL", "gpt-6.3-astra")


class Ticket(BaseModel):
    summary: str
    product_area: str
    severity: Literal["low", "medium", "high"]
    customer_wants: str
    missing_information: list[str]


def extract(client: openai.OpenAI, text: str) -> Ticket:
    response = client.responses.parse(
        model=MODEL,
        instructions="Extract the support ticket. Use only facts from the message. "
        "List anything an engineer would still need to ask as missing information.",
        input=text,
        text_format=Ticket,  # the reply must match the Ticket class
        max_output_tokens=16000,
        store=False,  # do not keep customer text as a stored response
    )
    # A reply can be cut off or declined, so check before you trust it.
    if response.status != "completed" or response.output_parsed is None:
        raise RuntimeError(f"No usable answer (status: {response.status})")
    if response.usage:
        usage = response.usage
        print(f"Tokens: {usage.input_tokens} in, {usage.output_tokens} out", file=sys.stderr)
    return response.output_parsed


def main() -> None:
    try:
        # The library retries rate limits and network errors by itself.
        client = openai.OpenAI(timeout=60, max_retries=3)
        ticket = extract(client, sys.stdin.read())
    except openai.AuthenticationError:
        sys.exit("The API key is wrong.")
    except openai.RateLimitError:
        sys.exit("Still rate limited after retries, or out of credit.")
    except openai.APIStatusError as e:
        sys.exit(f"The API returned an error ({e.status_code}): {e.message}")
    except openai.APIConnectionError:
        sys.exit("Could not reach the API. Try: fde-http-probe https://api.openai.com")
    except (ValidationError, RuntimeError) as e:
        sys.exit(f"The answer could not be used: {e}")
    except openai.OpenAIError as e:  # for example, no API key set
        sys.exit(str(e))
    print(ticket.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
