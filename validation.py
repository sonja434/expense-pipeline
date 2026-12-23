from pydantic import ValidationError

from models import Extraction


class InvalidResponseError(Exception):
    pass


def parse_extraction(raw: str) -> Extraction:
    try:
        return Extraction.model_validate_json(raw)
    except ValidationError as error:
        raise InvalidResponseError(f"Invalid AI response: {error}") from error