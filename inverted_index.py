"""검색용 역색인."""


class InvertedIndex:
    """keyword -> hash 목록, author -> hash 목록을 관리한다."""

    def __init__(self):
        self.keywords = {}
        self.authors = {}

    @staticmethod
    def tokenize(text):
        """소문자로 바꾸고 공백으로 나눈 뒤, 순서를 유지하며 중복 단어를 없앤다."""
        return list(dict.fromkeys(text.lower().split()))

    def add(self, commit):
        """새 커밋 하나를 두 색인에 반영한다."""
        for token in self.tokenize(commit.message):
            self.keywords.setdefault(token, []).append(commit.hash)
        self.authors.setdefault(commit.author, []).append(commit.hash)

    def by_keyword(self, text):
        """text의 모든 단어를 포함하는 커밋의 hash 목록을 반환한다."""
        first, *others = [self.keywords.get(token, []) for token in self.tokenize(text)]
        for hashes in map(set, others):
            first = [commit_hash for commit_hash in first if commit_hash in hashes]
        return first

    def by_author(self, name):
        """작성자 이름이 정확히 일치하는 커밋의 hash 목록을 반환한다."""
        return self.authors.get(name, [])
