import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from miaulink import create_app
from miaulink.services.legacy_import import LegacyImportService

app = create_app()


def main():
    parser = argparse.ArgumentParser(description="Importa registros legados do urls.json")
    parser.add_argument("json_file", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="simula sem gravar")
    args = parser.parse_args()

    with app.app_context():
        summary = LegacyImportService().import_file(args.json_file, dry_run=args.dry_run)
    print(f"importados: {summary.imported}")
    print(f"ignorados: {summary.skipped}")
    print(f"conflitos: {summary.conflicts}")
    print(f"erros: {len(summary.errors)}")


if __name__ == "__main__":
    main()
