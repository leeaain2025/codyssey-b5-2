"""Mini Git 실행 파일. 명령을 해석하고 결과를 출력하는 REPL."""

"""
이 함수에 진입하기 전에 먼저 검증되어야 할 부분을 앞단에 배치하던지 외부로 빼내던지
그 함수의 에러를 핸들링 하는 부분은 하단에 가야

client -> DTO -> server reques DTO(validate) -> controller -> service
""" 

# 렉서, 파서, 토크나이저
import shlex

from minigit.repository import GitError, Repository


class MiniGit:
    """입력 한 줄을 받아 출력할 문자열을 반환한다."""

    def __init__(self):
        self.repo = None
        # 명령어: (실행 함수, 허용하는 인자 개수)
        self.commands = {
            "INIT": (self.init, (1,)),
            "BRANCH": (self.branch, (1,)),
            "SWITCH": (self.switch, (1,)),
            "COMMIT": (self.commit, (1,)),
            "MERGE": (self.merge, (1,)),
            "LOG": (self.log, (0, 1)),
            "PATH": (self.path, (2,)),
            "ANCESTORS": (self.ancestors, (1,)),
            "SEARCH": (self.search, (1,)),
        }


    def execute(self, line):  # lex_and_excute 이런 이름이 더 나을 듯
        # 이 메서드의 책임이 너무 많음

        # 여기에 repo exist validation부터 먼저 오는게 ...

        """파싱 -> 검사 -> 실행. 잘못된 입력이면 GitError를 일으킨다."""
        try:
            name, *args = shlex.split(line)  # 따옴표 안의 공백을 보존한다.
        except ValueError:  # 닫히지 않은 따옴표
            raise GitError("Invalid args") from None
        
        if name.upper() not in self.commands:
            raise GitError(f"Unknown command: {name}")
        handler, arg_counts = self.commands[name.upper()]
        
        if len(args) not in arg_counts or not all(arg.strip() for arg in args):
            raise GitError("Invalid args")
        
        if self.repo is None and handler != self.init:
            raise GitError("Not initialized. Run: INIT <user_name>")
        
        return handler(*args)

    def init(self, user_name):
        """INIT: 저장소를 만들고 사용자를 설정한다."""
        if self.repo is not None:
            raise GitError("Already initialized")
        self.repo = Repository(user_name)
        return f"Initialized repository.\nCurrent branch: main\nCurrent user: {user_name}"

    def branch(self, name):
        """BRANCH: 현재 커밋을 가리키는 브랜치를 만든다."""
        if len(name.split()) > 1:  # 공백은 사용자명/메시지/키워드에만 허용된다.
            raise GitError("Invalid args")
        self.repo.branch(name)
        return f"Created branch: {name}"

    def switch(self, name):
        """SWITCH: HEAD를 옮긴다."""
        self.repo.switch(name)
        return f"Switched to branch: {name}"

    def commit(self, message):
        """COMMIT: 커밋을 만들고 hash를 보여 준다."""
        return self._created(self.repo.commit(message))

    def merge(self, name):
        """MERGE: 부모가 2개인 커밋을 만든다(보너스)."""
        return self._created(self.repo.merge(name))

    def log(self, option=None):
        """LOG: 옵션이 없으면 부모 우선, 있으면 지정한 기준으로 출력한다."""
        if option is None:
            return self._format(self.repo.log())
        flag, _, sort_by = option.partition("=")
        if flag != "--sort-by" or sort_by not in ("date", "author"):
            raise GitError("Invalid args")
        return self._format(self.repo.log(sort_by))

    def path(self, start, goal):
        """PATH: 최단 경로 또는 No path를 출력한다."""
        path = self.repo.path(start, goal)
        return f"Path: {' -> '.join(path)}" if path else "No path"

    def ancestors(self, commit_hash):
        """ANCESTORS: 모든 조상 커밋을 출력한다."""
        return self._format(self.repo.ancestors(commit_hash), "No ancestors")

    def search(self, query):
        """SEARCH: 키워드 또는 --author=<name>으로 찾는다."""
        flag, _, author = query.partition("=")
        if flag == "--author" and author.strip():
            found = self.repo.search(author=author)
        elif query.startswith("--"):
            raise GitError("Invalid args")
        else:
            found = self.repo.search(keyword=query)
        title = f"Found {len(found)} commit{'' if len(found) == 1 else 's'}"
        return "\n".join([title, *(f"- {c.hash}: {c.message}" for c in found)])

    def _created(self, commit):
        return f"[{self.repo.head} {commit.hash}] {commit.message}"

    def _format(self, commits, empty="No commits yet"):
        """커밋 목록을 출력 형식으로 바꾼다. [이름]은 그 커밋을 가리키는 브랜치다."""
        lines = []
        for c in commits:
            labels = [name for name, tip in self.repo.branches.items() if tip == c.hash]
            suffix = f" [{', '.join(labels)}]" if labels else ""
            lines.append(f"commit {c.hash} ({c.author}, {c.timestamp:%Y-%m-%d %H:%M:%S}){suffix}")
            lines.append(f"    {c.message}")
        return "\n".join(lines) or empty


def main():
    """exit/quit을 입력할 때까지 명령을 반복해서 처리한다."""
    app = MiniGit()
    while True:
        try:
            line = input("mini-git ▶︎ ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if line.lower() in ("exit", "quit"):
            break
        if line:
            try:
                print(app.execute(line))
            except GitError as error:
                print(error)


if __name__ == "__main__":
    main()
