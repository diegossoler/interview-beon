import pytest

from app import knowledge
from questions import SERVICES, TOPIC_QUESTIONS, UNRELATED_QUESTIONS


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "DB_PATH", tmp_path)
    knowledge.get_collection.cache_clear()
    yield
    knowledge.get_collection.cache_clear()


def test_each_line_is_one_vector():
    data = knowledge.get_collection().get(include=["embeddings", "documents"])
    assert len(data["embeddings"]) == 3
    assert sorted(data["documents"]) == sorted(knowledge.DOCUMENTS)


@pytest.mark.parametrize("question, topic", TOPIC_QUESTIONS)
def test_right_source_is_sent_to_the_ai(question, topic):
    assert knowledge.DOCUMENTS[topic] in knowledge.search(question)


@pytest.mark.parametrize(
    "question",
    ["What services do you offer?", "Quais serviços a BEON.tech oferece?"],
)
def test_close_question_finds_a_source(question):
    assert knowledge.DOCUMENTS[SERVICES] in knowledge.search(question)


@pytest.mark.parametrize("question", UNRELATED_QUESTIONS)
def test_unrelated_question_finds_no_source(question):
    assert knowledge.search(question) == []
