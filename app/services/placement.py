"""Adaptive placement-test use case."""

from sqlalchemy.orm import Session

from app.models import Level, TestAttempt
from app.schemas.placement import (
    AnswerExplanationOut,
    QuestionsOut,
    TestNextStageOut,
    TestQuestionOut,
    TestResultOut,
    TestSubmit,
)
from app.services.i18n import level_label
from app.services.placement_i18n import question_content, topic_label
from app.services.testbank import BY_ID, AdaptiveTest, Question


def question_out(question: Question, language: str = "ru") -> TestQuestionOut:
    return TestQuestionOut(**question.to_client(language))


class PlacementService:
    def __init__(self, session: Session, language: str = "ru") -> None:
        self.session = session
        self.language = language

    def first_questions(self) -> QuestionsOut:
        return QuestionsOut(
            questions=[
                question_out(question, self.language)
                for question in AdaptiveTest.first_questions()
            ]
        )

    def submit(self, body: TestSubmit, session_token: str) -> TestNextStageOut | TestResultOut:
        if body.experience == "none":
            self._save_attempt(session_token, [], Level.BEGINNER, body.experience)
            return TestResultOut(
                from_zero=True,
                level=Level.BEGINNER.value,
                level_label=level_label(self.language, Level.BEGINNER.value),
                correct=0,
                total=0,
                weak_topics=[],
                explanations=[],
            )

        graded = [
            {
                "id": question.id,
                "given": given.answer,
                "correct": given.answer == question_content(question, self.language)["answer"],
                "topic": question.topic,
            }
            for given in body.answers
            if (question := BY_ID.get(given.id)) is not None
        ]
        next_questions = AdaptiveTest.next_stage(graded)
        if next_questions:
            return TestNextStageOut(
                questions=[question_out(question, self.language) for question in next_questions],
                progress=len(graded),
            )

        level = AdaptiveTest.determine_level(graded)
        attempt = self._save_attempt(session_token, graded, level, body.experience)
        return TestResultOut(
            from_zero=False,
            level=level.value,
            level_label=level_label(self.language, level.value),
            correct=attempt.correct_count,
            total=attempt.total_count,
            weak_topics=[
                topic_label(topic, self.language) for topic in AdaptiveTest.weak_topics(graded)
            ],
            explanations=[
                AnswerExplanationOut(
                    id=answer["id"],
                    correct=answer["correct"],
                    text=question_content(BY_ID[answer["id"]], self.language)["explanation"],
                )
                for answer in graded
            ],
        )

    def _save_attempt(
        self, token: str, answers: list[dict], level: Level, experience: str
    ) -> TestAttempt:
        attempt = TestAttempt(
            session_token=token,
            correct_count=sum(1 for answer in answers if answer["correct"]),
            total_count=len(answers),
            determined_level=level,
            experience=experience,
        )
        attempt.answers = answers
        self.session.add(attempt)
        self.session.commit()
        return attempt
