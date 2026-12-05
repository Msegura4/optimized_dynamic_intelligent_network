import json
import os
from abc import ABC, abstractmethod
from datetime import datetime
from github import Github, GithubException


class ConfigRepository(ABC):
    @abstractmethod
    def commit(self, filename: str, kb_id: str) -> None:
        pass

    @abstractmethod
    def list_documents(self) -> list[dict]:
        pass


class LocalConfigRepository(ConfigRepository):
    def __init__(self, rag_id: str, odin_version: str, chunking: str):
        self.rag_id = rag_id
        self.config_path = os.path.join("generator/config/tracker_rags_state", f"{rag_id}.json")
        os.makedirs("generator/config/tracker_rags_state", exist_ok=True)

        if not os.path.exists(self.config_path):
            self._write({
                "rag_id": rag_id,
                "odin_version": odin_version,
                "index_version": {
                    "embedding": "distiluse-base-multilingual-cased-v2",
                    "chunking": chunking,
                },
                "documents": [],
            })

    def commit(self, filename: str, kb_id: str) -> None:
        state = self._read()
        state["documents"].append({
            "filename": filename,
            "kb_id": kb_id,
            "indexed_at": datetime.utcnow().isoformat(),
        })
        self._write(state)

    def list_documents(self) -> list[dict]:
        return self._read().get("documents", [])

    def _read(self) -> dict:
        with open(self.config_path, "r") as config_file:
            return json.load(config_file)

    def _write(self, state: dict) -> None:
        with open(self.config_path, "w") as config_file:
            json.dump(state, config_file, indent=2, ensure_ascii=False)


class GitConfigRepository(ConfigRepository):
    CONFIG_FILE = "config.json"

    def __init__(self, rag_id: str, odin_version: str, chunking: str, github_token: str, github_owner: str):
        self.rag_id = rag_id
        self.repo_name = f"odin-config-{rag_id}"
        github = Github(github_token)
        self.user = github.get_user(github_owner)

        initial_state = {
            "rag_id": rag_id,
            "odin_version": odin_version,
            "index_version": {
                "embedding": "distiluse-base-multilingual-cased-v2",
                "chunking": chunking,
            },
            "documents": [],
        }

        try:
            self.repo = self.user.get_repo(self.repo_name)
        except GithubException:
            self.repo = github.get_user().create_repo(
                self.repo_name,
                private=True,
                auto_init=False,
                description=f"ODIN config repo for {rag_id}",
            )
            self.repo.create_file(
                self.CONFIG_FILE,
                f"init: create config for {rag_id}",
                json.dumps(initial_state, indent=2, ensure_ascii=False),
            )

    def commit(self, filename: str, kb_id: str) -> None:
        file = self.repo.get_contents(self.CONFIG_FILE)
        state = json.loads(file.decoded_content)
        state["documents"].append({
            "filename": filename,
            "kb_id": kb_id,
            "indexed_at": datetime.utcnow().isoformat(),
        })
        self.repo.update_file(
            self.CONFIG_FILE,
            f"index: add {filename} to {kb_id}",
            json.dumps(state, indent=2, ensure_ascii=False),
            file.sha,
        )

    def list_documents(self) -> list[dict]:
        file = self.repo.get_contents(self.CONFIG_FILE)
        return json.loads(file.decoded_content).get("documents", [])
