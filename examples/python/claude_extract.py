"""Turn a messy customer message into clean, checked data with Claude.

Run:  python claude_extract.py < ticket.txt
Needs ANTHROPIC_API_KEY, or a sign-in from `ant auth login`.
"""
import os
import sys
from typing import Literal

import anthropic
from pydantic import BaseModel, ValidationError

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-6")


class Ticket(BaseModel):
    summary: str
    product_area: str
    severity: Literal["low", "medium", "high"]
    customer_wants: str
    missing_information: list[str]


def extract(client: anthropic.Anthropic, text: str) -> Ticket:
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system="Extract the support ticket. Use only facts from the message. "
        "List anything an engineer would still need to ask as missing information.",
        messages=[{"role": "user", "content": text}],
        output_format=Ticket,  # the reply must match the Ticket class
        output_config={"effort": "low"},  # simple task: think less, answer faster
        # If a safety check wrongly declines, let another Claude model answer.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    # A reply can be cut off or declined, so check before you trust it.
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"No usable answer (stop reason: {response.stop_reason})")
    usage = response.usage
    print(f"Tokens: {usage.input_tokens} in, {usage.output_tokens} out", file=sys.stderr)
    return response.parsed_output


def main() -> None:
    # The library retries rate limits and network errors by itself.
    client = anthropic.Anthropic(timeout=60, max_retries=3)
    try:
        ticket = extract(client, sys.stdin.read())
    except anthropic.AuthenticationError:
        sys.exit("The API key is missing or wrong.")
    except anthropic.RateLimitError:
        sys.exit("Still rate limited after retries. Try again later.")
    except anthropic.APIStatusError as e:
        sys.exit(f"The API returned an error ({e.status_code}): {e.message}")
    except TypeError as e:
        if "authentication" not in str(e):
            raise
        sys.exit("No sign-in found. Set ANTHROPIC_API_KEY or run: ant auth login")
    except anthropic.APIConnectionError:
        sys.exit("Could not reach the API. Try: fde-http-probe https://api.anthropic.com")
    except (ValidationError, RuntimeError) as e:
        sys.exit(f"The answer could not be used: {e}")
    print(ticket.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
