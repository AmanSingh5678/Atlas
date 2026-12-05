import enum
import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import JSON, Enum, Float, ForeignKey, Integer, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.project import Project


class EvalRunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class EvalCase(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "eval_cases"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    expected_answer: Mapped[str] = mapped_column(Text, nullable=False)
    expected_source_chunk_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="eval_cases")
    results: Mapped[list["EvalResult"]] = relationship(
        back_populates="eval_case",
        cascade="all, delete-orphan",
    )


class EvalRun(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "eval_runs"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    status: Mapped[EvalRunStatus] = mapped_column(
        Enum(
            EvalRunStatus,
            name="eval_run_status",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=EvalRunStatus.PENDING,
        nullable=False,
    )
    pipeline_config: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="eval_runs")
    results: Mapped[list["EvalResult"]] = relationship(
        back_populates="eval_run",
        cascade="all, delete-orphan",
    )


class EvalResult(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "eval_results"

    eval_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("eval_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    eval_case_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("eval_cases.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    generated_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    precision: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recall: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    faithfulness_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    eval_run: Mapped["EvalRun"] = relationship(back_populates="results")
    eval_case: Mapped["EvalCase"] = relationship(back_populates="results")
