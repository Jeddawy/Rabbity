import enum
from datetime import date, datetime

from sqlalchemy import (
    Boolean, Column, Date, DateTime, Enum, Float, ForeignKey, Integer,
    String, Text, UniqueConstraint, create_engine, Index,
)
from sqlalchemy.orm import DeclarativeBase, relationship, Session, sessionmaker

from config import DATABASE_URL_SYNC


class Base(DeclarativeBase):
    pass


# ── Enums ──────────────────────────────────────────────────────────────

class CageZone(str, enum.Enum):
    production = "production"
    fattening = "fattening"
    quarantine = "quarantine"


class Gender(str, enum.Enum):
    male = "male"
    female = "female"


class RabbitStatus(str, enum.Enum):
    active = "active"
    growing = "growing"
    sold = "sold"
    deceased = "deceased"
    archived = "archived"


class BreedingStatus(str, enum.Enum):
    mated = "mated"
    confirmed_pregnant = "confirmed_pregnant"
    confirmed_not_pregnant = "confirmed_not_pregnant"
    delivered = "delivered"
    failed = "failed"
    cancelled = "cancelled"


class LitterStatus(str, enum.Enum):
    nursing = "nursing"
    weaned = "weaned"
    sold = "sold"
    partial_loss = "partial_loss"


class LedgerType(str, enum.Enum):
    income = "income"
    expense = "expense"


class LedgerCategory(str, enum.Enum):
    feed = "feed"
    medicine = "medicine"
    sales = "sales"
    utility = "utility"
    labor = "labor"
    equipment = "equipment"
    other = "other"


class HealthRecordType(str, enum.Enum):
    vaccination = "vaccination"
    treatment = "treatment"
    illness = "illness"
    checkup = "checkup"


class NotificationType(str, enum.Enum):
    kindling_alert = "kindling_alert"
    weaning_alert = "weaning_alert"
    remating_reminder = "remating_reminder"
    pregnancy_check = "pregnancy_check"
    vaccination_due = "vaccination_due"
    daily_summary = "daily_summary"


# ── Models ─────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    full_name = Column(String(200))
    language = Column(String(5), default="ar")
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    farms = relationship("Farm", back_populates="owner")


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    location = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="farms")
    cages = relationship("Cage", back_populates="farm", cascade="all, delete-orphan")
    rabbits = relationship("Rabbit", back_populates="farm", cascade="all, delete-orphan")
    breeding_sessions = relationship("BreedingSession", back_populates="farm", cascade="all, delete-orphan")
    ledger_entries = relationship("LedgerEntry", back_populates="farm", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="farm", cascade="all, delete-orphan")


class Cage(Base):
    __tablename__ = "cages"
    __table_args__ = (
        UniqueConstraint("farm_id", "label", name="uq_cage_farm_label"),
    )

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    label = Column(String(50), nullable=False)
    zone = Column(Enum(CageZone), default=CageZone.production)
    created_at = Column(DateTime, default=datetime.utcnow)

    farm = relationship("Farm", back_populates="cages")
    rabbits = relationship("Rabbit", back_populates="cage")


class Rabbit(Base):
    __tablename__ = "rabbits"
    __table_args__ = (
        UniqueConstraint("farm_id", "tag_id", name="uq_rabbit_farm_tag"),
        Index("idx_rabbit_farm_status", "farm_id", "status"),
    )

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    cage_id = Column(Integer, ForeignKey("cages.id"), nullable=True)
    parent_litter_id = Column(Integer, ForeignKey("litters.id"), nullable=True)
    tag_id = Column(String(50), nullable=False)
    gender = Column(Enum(Gender), nullable=False)
    breed = Column(String(100))
    status = Column(Enum(RabbitStatus), default=RabbitStatus.active)
    weight_kg = Column(Float)
    birth_date = Column(Date)
    death_date = Column(Date)
    death_reason = Column(Text)
    photo_file_id = Column(String(200))  # Telegram file_id
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    farm = relationship("Farm", back_populates="rabbits")
    cage = relationship("Cage", back_populates="rabbits")
    parent_litter = relationship("Litter", foreign_keys=[parent_litter_id], back_populates="offspring")
    sessions_as_mother = relationship("BreedingSession", foreign_keys="BreedingSession.mother_id", back_populates="mother")
    sessions_as_father = relationship("BreedingSession", foreign_keys="BreedingSession.father_id", back_populates="father")
    health_records = relationship("HealthRecord", back_populates="rabbit", cascade="all, delete-orphan")
    weight_logs = relationship("WeightLog", back_populates="rabbit", cascade="all, delete-orphan")


class BreedingSession(Base):
    __tablename__ = "breeding_sessions"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    mother_id = Column(Integer, ForeignKey("rabbits.id"), nullable=False)
    father_id = Column(Integer, ForeignKey("rabbits.id"), nullable=True)
    mating_date = Column(Date, nullable=False)
    expected_delivery = Column(Date, nullable=False)
    actual_delivery = Column(Date)
    status = Column(Enum(BreedingStatus), default=BreedingStatus.mated)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    farm = relationship("Farm", back_populates="breeding_sessions")
    mother = relationship("Rabbit", foreign_keys=[mother_id], back_populates="sessions_as_mother")
    father = relationship("Rabbit", foreign_keys=[father_id], back_populates="sessions_as_father")
    litter = relationship("Litter", back_populates="breeding_session", uselist=False)


class Litter(Base):
    __tablename__ = "litters"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    breeding_session_id = Column(Integer, ForeignKey("breeding_sessions.id"), nullable=False, unique=True)
    born_alive = Column(Integer, default=0)
    born_dead = Column(Integer, default=0)
    weaned_count = Column(Integer)
    expected_weaning = Column(Date)
    weaning_date = Column(Date)
    status = Column(Enum(LitterStatus), default=LitterStatus.nursing)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    breeding_session = relationship("BreedingSession", back_populates="litter")
    offspring = relationship("Rabbit", foreign_keys="Rabbit.parent_litter_id", back_populates="parent_litter")
    weight_logs = relationship("WeightLog", back_populates="litter")


class HealthRecord(Base):
    __tablename__ = "health_records"

    id = Column(Integer, primary_key=True)
    rabbit_id = Column(Integer, ForeignKey("rabbits.id"), nullable=False)
    record_type = Column(Enum(HealthRecordType), nullable=False)
    description = Column(Text, nullable=False)
    medication = Column(String(200))
    next_due_date = Column(Date)
    recorded_at = Column(Date, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)

    rabbit = relationship("Rabbit", back_populates="health_records")


class WeightLog(Base):
    __tablename__ = "weight_logs"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    rabbit_id = Column(Integer, ForeignKey("rabbits.id"), nullable=True)
    litter_id = Column(Integer, ForeignKey("litters.id"), nullable=True)
    weight_kg = Column(Float, nullable=False)
    recorded_date = Column(Date, default=date.today)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    rabbit = relationship("Rabbit", back_populates="weight_logs")
    litter = relationship("Litter", back_populates="weight_logs")


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    entry_type = Column(Enum(LedgerType), nullable=False)
    category = Column(Enum(LedgerCategory), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(Text)
    recorded_at = Column(Date, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)

    farm = relationship("Farm", back_populates="ledger_entries")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    telegram_id = Column(Integer, nullable=False)
    notif_type = Column(Enum(NotificationType), nullable=False)
    message = Column(Text, nullable=False)
    is_sent = Column(Boolean, default=False)
    scheduled_at = Column(DateTime, nullable=False)
    sent_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    farm = relationship("Farm", back_populates="notifications")


# ── Engine & Session ───────────────────────────────────────────────────

engine = create_engine(DATABASE_URL_SYNC, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    Base.metadata.create_all(engine)


def get_db() -> Session:
    return SessionLocal()
