import json
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import null

from ..extensions import db
from ..models import Link


class LegacyImportError(ValueError):
    """Raised when legacy data is invalid or conflicts with database data."""


@dataclass
class ImportSummary:
    imported: int = 0
    skipped: int = 0
    conflicts: int = 0
    errors: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class LegacyRecord:
    short_code: str
    original_url: str
    click_count: int


class LegacyImportService:
    def parse(self, file_path):
        path = Path(file_path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise LegacyImportError(f"Não foi possível ler o JSON legado: {error}") from error

        if not isinstance(data, dict):
            raise LegacyImportError("O JSON legado deve conter um objeto de registros")

        records = []
        seen_urls = {}
        errors = []
        for short_code, value in data.items():
            try:
                record = self._normalize(short_code, value)
                previous_code = seen_urls.get(record.original_url)
                if previous_code and previous_code != record.short_code:
                    raise LegacyImportError(
                        f"URL duplicada nos dados legados com códigos {previous_code} e {record.short_code}"
                    )
                seen_urls[record.original_url] = record.short_code
                records.append(record)
            except LegacyImportError as error:
                errors.append(str(error))

        if errors:
            raise LegacyImportError("; ".join(errors))
        return records

    @staticmethod
    def _normalize(short_code, value):
        if not isinstance(short_code, str) or not short_code.strip():
            raise LegacyImportError("Código curto vazio ou inválido")

        if isinstance(value, str):
            original_url = value
            click_count = 0
        elif isinstance(value, dict):
            original_url = value.get("url")
            click_count = value.get("acessos", 0)
        else:
            raise LegacyImportError(f"Registro inválido para o código {short_code}")

        if not isinstance(original_url, str) or not original_url.strip():
            raise LegacyImportError(f"URL inválida para o código {short_code}")
        if isinstance(click_count, bool) or not isinstance(click_count, int) or click_count < 0:
            raise LegacyImportError(f"Contador inválido para o código {short_code}")

        return LegacyRecord(short_code.strip(), original_url, click_count)

    def import_file(self, file_path, dry_run=False):
        records = self.parse(file_path)
        summary = ImportSummary()
        # Queries performed by callers may have opened an implicit transaction.
        # The import owns its transaction boundary, so start from a clean session.
        session = db.session()
        if session.in_transaction():
            session.rollback()

        try:
            with session.begin():
                for record in records:
                    existing_code = db.session.scalar(
                        db.select(Link).where(Link.short_code == record.short_code)
                    )
                    existing_url = db.session.scalar(
                        db.select(Link).where(
                            Link.original_url == record.original_url, Link.owner_id.is_(None)
                        )
                    )

                    if existing_code:
                        if (
                            existing_code.original_url != record.original_url
                            or existing_code.click_count != record.click_count
                        ):
                            summary.conflicts += 1
                            raise LegacyImportError(
                                f"Conflito no código curto {record.short_code}"
                            )
                        summary.skipped += 1
                        continue

                    if existing_url:
                        summary.conflicts += 1
                        raise LegacyImportError(
                            f"URL já cadastrada com outro código: {record.short_code}"
                        )

                    db.session.add(
                        Link(
                            short_code=record.short_code,
                            original_url=record.original_url,
                            click_count=record.click_count,
                            created_at=null(),
                            updated_at=null(),
                        )
                    )
                    summary.imported += 1

                if dry_run:
                    raise _DryRun(summary)
        except _DryRun as result:
            return result.summary
        except Exception:
            db.session.rollback()
            raise

        return summary


class _DryRun(Exception):
    def __init__(self, summary):
        self.summary = summary
