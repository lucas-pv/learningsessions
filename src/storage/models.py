"""SQLAlchemy models for finance pipeline storage."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from enum import Enum

from sqlalchemy import (
    Column, Integer, String, DateTime, Numeric, ForeignKey,
    Enum as SQLEnum, UniqueConstraint, Index, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, Session


Base = declarative_base()


class ImportStatusEnum(str, Enum):
    IMPORTED = "IMPORTED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"


class TransactionTypeEnum(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class AccountTypeEnum(str, Enum):
    CHECKING = "CHECKING"
    CREDITCARD = "CREDITCARD"
    SAVINGS = "SAVINGS"
    OTHER = "OTHER"


class ImportBatch(Base):
    """Represents a single import run (one or many files)."""
    __tablename__ = "import_batches"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    source = Column(String(50), default="CLI", nullable=False)  # CLI, API, etc.
    notes = Column(String(500), nullable=True)

    # Relations
    source_files = relationship("SourceFile", back_populates="batch")


class SourceFile(Base):
    """Tracks each OFX file imported and its status."""
    __tablename__ = "source_files"

    id = Column(Integer, primary_key=True)
    batch_id = Column(Integer, ForeignKey("import_batches.id"), nullable=False)
    original_path = Column(String(500), nullable=False)
    sha256 = Column(String(64), unique=True, nullable=False, index=True)
    imported_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(SQLEnum(ImportStatusEnum), default=ImportStatusEnum.IMPORTED, nullable=False)
    error_message = Column(String(1000), nullable=True)
    tx_count = Column(Integer, default=0, nullable=False)

    # Relations
    batch = relationship("ImportBatch", back_populates="source_files")
    transactions = relationship("Transaction", back_populates="source_file")


class Bank(Base):
    """Bank identifier."""
    __tablename__ = "banks"

    id = Column(Integer, primary_key=True)
    code = Column(String(10), unique=True, nullable=False, index=True)  # e.g., "237" for Bradesco
    name = Column(String(100), nullable=False)

    # Relations
    accounts = relationship("Account", back_populates="bank")


class Account(Base):
    """Bank account (checking, savings, credit card)."""
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True)
    bank_id = Column(Integer, ForeignKey("banks.id"), nullable=False)
    account_number = Column(String(50), nullable=False)
    account_type = Column(SQLEnum(AccountTypeEnum), default=AccountTypeEnum.CHECKING, nullable=False)
    name = Column(String(100), nullable=True)
    currency = Column(String(3), default="BRL", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Unique constraint: one account per bank+number
    __table_args__ = (
        UniqueConstraint("bank_id", "account_number", name="uq_bank_account_number"),
    )

    # Relations
    bank = relationship("Bank", back_populates="accounts")
    transactions = relationship("Transaction", back_populates="account")


class Transaction(Base):
    """Normalized financial transaction."""
    __tablename__ = "transactions"


    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    source_file_id = Column(Integer, ForeignKey("source_files.id"), nullable=False)
    posted_at = Column(DateTime, nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)  # Stored as decimal; e.g., 1234.56 BRL
    type = Column(SQLEnum(TransactionTypeEnum), nullable=False)
    description_raw = Column(String(500), nullable=True)
    memo = Column(String(500), nullable=True)
    fitid = Column(String(100), nullable=True)  # OFX transaction ID
    checknum = Column(String(20), nullable=True)
    dedupe_key = Column(String(64), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Novas dimensões para taxonomia
    categoria = Column(String(100), nullable=True)
    subcategoria = Column(String(100), nullable=True)
    natureza = Column(String(50), nullable=True)  # Receita, Despesa, Investimento, Transferência, Amortização
    recorrencia = Column(String(50), nullable=True)  # Fixa mensal, Variável previsível, Esporádica, Excepcional
    essencialidade = Column(String(50), nullable=True)  # Essencial, Importante, Dispensável, Luxo
    impacto_futuro = Column(String(50), nullable=True)  # Constrói patrimônio, Mantém, Neutro, Corrói
    grau_controle = Column(String(50), nullable=True)  # Total, Parcial, Nenhum
    
    # Campo para marcar classificação confirmada pelo usuário
    classification_confirmed = Column(Integer, default=0, nullable=False)  # 0=não confirmado, 1=confirmado
    classification_confirmed_at = Column(DateTime, nullable=True)  # Timestamp da confirmação
    feedback = Column(String(1000), nullable=True)  # Comentários/feedback do usuário sobre a classificação

    # Indexes for common queries
    __table_args__ = (
        Index("ix_tx_account_posted", "account_id", "posted_at"),
        Index("ix_tx_dedupe_key", "dedupe_key", unique=True),
    )

    # Relations
    account = relationship("Account", back_populates="transactions")
    source_file = relationship("SourceFile", back_populates="transactions")


def init_db(db_url: str) -> None:
    """Initialize database schema."""
    engine = create_engine(db_url, echo=False)
    Base.metadata.create_all(engine)


def get_session(db_url: str) -> Session:
    """Get a new SQLAlchemy session."""
    engine = create_engine(db_url)
    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()
