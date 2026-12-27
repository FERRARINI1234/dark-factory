"""Questions from the agents to the owner: asked with ask_owner, answered in the panel, the CLI or the admin MCP.
The answer reaches the agent as a message from the owner, which wakes it up."""

from __future__ import annotations

import uuid
from dataclasses import replace
from typing import Protocol

from dark_factory.domain.models import Message, MessageKind, Question
from dark_factory.i18n import t
from dark_factory.store.factory_store import FactoryStore, NotFound, now


class Delivery(Protocol):
    def deliver(self, message: Message) -> None: ...


class QuestionClosed(ValueError):
    """The question was already answered, or the answer is empty."""


class Questions:
    def __init__(self, store: FactoryStore, mail: Delivery) -> None:
        self.store = store
        self.mail = mail

    def ask(self, agent: str, text: str, spec: str | None = None) -> Question:
        if not text.strip():
            raise QuestionClosed(t("The question is empty."))
        question = Question(self.store.next_question_id(), agent, text.strip(), now(), spec)
        self.store.save_question(question)
        self.store.commit(f"{question.id}: question from {self._name(agent)}")
        return question

    def open_ones(self) -> list[Question]:
        return [q for q in self.store.list_questions() if q.open]

    def answer(self, question_id: str, text: str) -> Question:
        question = self.store.get_question(question_id)
        if not question.open:
            raise QuestionClosed(t("{id} was already answered.", id=question.id))
        if not text.strip():
            raise QuestionClosed(t("The answer is empty."))
        answered = replace(question, answer=text.strip(), answered_at=now())
        self.store.save_question(answered)
        self.store.commit(f"{question.id}: answered by the owner")
        about = f" (about {question.spec})" if question.spec else ""
        self.mail.deliver(
            Message(
                str(uuid.uuid4()),
                "owner",
                question.agent,
                MessageKind.MESSAGE,
                f"Answer to your question {question.id}{about}:\n\n> {question.text}\n\n{answered.answer}",
                now(),
                spec=question.spec,
            )
        )
        return answered

    def _name(self, uuid_: str) -> str:
        try:
            return self.store.get_agent(uuid_).name
        except NotFound:
            return uuid_


def waiting_for_the_owner(store: FactoryStore) -> set[str]:
    """Agents with an open question: they wait for the owner, they are not idle nor stuck."""
    return {q.agent for q in store.list_questions() if q.open}
