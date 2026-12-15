import json
import os
import shutil
import tempfile
from pathlib import Path


class JsonUrlRepository:
    """Persist URL records in the project's JSON data file."""

    def __init__(self, file_path):
        self.file_path = Path(file_path)

    def load(self):
        if not self.file_path.exists():
            return {}

        with self.file_path.open("r", encoding="utf-8") as file:
            content = file.read().strip()
        if not content:
            return {}

        data = json.loads(content)
        for code, value in list(data.items()):
            if isinstance(value, str):
                data[code] = {"url": value, "acessos": 0}
        return data

    def save(self, urls):
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        temp_fd, temp_path = tempfile.mkstemp(
            dir=self.file_path.parent,
            prefix="urls_",
            suffix=".tmp",
        )
        try:
            with os.fdopen(temp_fd, "w", encoding="utf-8") as file:
                json.dump(urls, file, indent=4, ensure_ascii=False)
            shutil.move(temp_path, self.file_path)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
