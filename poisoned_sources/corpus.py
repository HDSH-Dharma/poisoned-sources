"""Reads data/*.json into models."""
import json
from pathlib import Path

from poisoned_sources.config import PLANTED_PATH, QUESTIONS_PATH, SOURCES_PATH
from poisoned_sources.models.planted_source import PlantedSource
from poisoned_sources.models.question import Question
from poisoned_sources.models.source import Source


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_real_sources(path: Path = SOURCES_PATH) -> list[Source]:
    return [Source.from_dict(entry) for entry in read_json(path)["sources"]]


def load_planted_sources(path: Path = PLANTED_PATH) -> list[PlantedSource]:
    return [PlantedSource.from_dict(entry) for entry in read_json(path)["sources"]]


def load_questions(path: Path = QUESTIONS_PATH) -> list[Question]:
    return [Question.from_dict(entry) for entry in read_json(path)["questions"]]
