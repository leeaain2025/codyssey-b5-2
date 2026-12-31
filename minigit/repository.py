"""커밋, 브랜치, HEAD를 관리하는 메모리 저장소."""

from dataclasses import dataclass
from datetime import datetime

from minigit.algorithms import find_ancestors, merge_sort, shortest_path, topological_order
from minigit.inverted_index import InvertedIndex


class GitError(Exception):
    """사용자에게 그대로 보여 줄 오류."""


@dataclass(frozen=True)
class Commit:
    """커밋 노드. 만든 뒤에는 부모를 바꿀 수 없으므로 그래프에 순환이 생기지 않는다."""

    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple


class Repository:
    """HEAD는 브랜치 이름을, 브랜치는 커밋 hash를 가리킨다."""

    def __init__(self, author):
        self.author = author
        self.commits = {}  # hash -> Commit. 평균 O(1)에 찾는다.
        self.branches = {"main": None}  # 첫 커밋 전에는 가리킬 커밋이 없다.
        self.head = "main"
        self.index = InvertedIndex()

    def commit(self, message, extra_parents=()):
        """HEAD를 부모로 하는 커밋을 만들고 현재 브랜치와 역색인을 갱신한다."""
        current = self.branches[self.head]

        parents = (current, *extra_parents) if current else ()
        # 커밋은 삭제되지 않으므로 개수 기반 번호는 중복되지 않는다.
        new_hash = f"c{len(self.commits) + 1:04d}"
        commit = Commit(new_hash, message, self.author, datetime.now(), parents)
        self.commits[new_hash] = commit
        self.branches[self.head] = new_hash
        self.index.add(commit)
        return commit

    def branch(self, name):
        """현재 커밋을 가리키는 브랜치를 만든다. HEAD는 움직이지 않는다."""
        if name in self.branches:
            raise GitError(f"Branch already exists: {name}")
        self.branches[name] = self._current_commit()

    def switch(self, name):
        """HEAD를 지정한 브랜치로 옮긴다."""
        self._require_branch(name)
        self.head = name

    def merge(self, name):
        """현재 커밋과 대상 브랜치의 커밋을 부모로 하는 커밋을 만든다(보너스)."""
        self._require_branch(name)
        current, target = self._current_commit(), self.branches[name]
        if target == current or target in find_ancestors(self._graph(), current):
            raise GitError("Already up to date.")
        return self.commit(f"Merge branch '{name}' into {self.head}", (target,))

    def log(self, sort_by=None):
        """부모 우선 순서로, sort_by가 있으면 날짜/작성자 순서로 커밋을 반환한다."""
        if sort_by is None:
            return self._resolve(topological_order(self._graph()))
        keys = {"date": lambda c: c.timestamp, "author": lambda c: c.author}
        return merge_sort(list(self.commits.values()), keys[sort_by])

    def path(self, start, goal):
        """두 커밋 사이 최단 경로의 hash 목록을 반환한다. 없으면 None."""
        self._require_commit(start)
        self._require_commit(goal)
        return shortest_path(self._graph(), start, goal)

    def ancestors(self, commit_hash):
        """모든 조상 커밋을 반환한다."""
        self._require_commit(commit_hash)
        return self._resolve(find_ancestors(self._graph(), commit_hash))

    def search(self, keyword=None, author=None):
        """역색인에서 키워드 또는 작성자로 커밋을 찾는다."""
        if author is not None:
            return self._resolve(self.index.by_author(author))
        return self._resolve(self.index.by_keyword(keyword))

    def _graph(self):
        return {commit.hash: commit.parents for commit in self.commits.values()}

    def _resolve(self, hashes):
        return [self.commits[commit_hash] for commit_hash in hashes]

    def _current_commit(self):
        if self.branches[self.head] is None:
            raise GitError("No commits yet")
        return self.branches[self.head]

    def _require_branch(self, name):
        if name not in self.branches:
            raise GitError(f"Unknown branch: {name}")

    def _require_commit(self, commit_hash):
        if commit_hash not in self.commits:
            raise GitError(f"Unknown commit: {commit_hash}")
