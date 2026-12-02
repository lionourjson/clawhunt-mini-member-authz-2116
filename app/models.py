from uuid import UUID, uuid4

from sqlalchemy import String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Site(Base):
    __tablename__ = "mini_sites"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    org_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), index=True)


class ScopedResource(Base):
    __tablename__ = "mini_scoped_resources"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    kind: Mapped[str] = mapped_column(String(48), index=True)
    org_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), index=True)
    site_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), index=True)
    owner_id: Mapped[str] = mapped_column(String(128))
