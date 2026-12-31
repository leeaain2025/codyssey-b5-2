"""실행: python -m unittest"""

import random
import unittest
from datetime import datetime, timedelta

from minigit.algorithms import find_ancestors, merge_sort, shortest_path, topological_order
from main import MiniGit
from minigit.repository import GitError


def random_graph(size):
    """부모가 0~3개인 임의의 커밋 그래프를 만든다. hash는 생성 순서와 무관하다."""
    names = [f"{n:04x}" for n in random.sample(range(65536), size)]
    return {
        name: random.sample(names[:i], min(i, random.choice([0, 1, 1, 2, 3])))
        for i, name in enumerate(names)
    }


def smallest_shortest_path(parents, start, goal):
    """모든 최단 경로를 나열해 비교하는 느리지만 단순한 정답 계산기."""
    links = {(a, b) for a in parents for b in parents[a]}
    links |= {(b, a) for a, b in links}
    paths = [[start]]
    while paths:
        found = ["->".join(path) for path in paths if path[-1] == goal]
        if found:
            return min(found).split("->")
        paths = [p + [b] for p in paths for a, b in links if a == p[-1] and b not in p]
    return None


class AlgorithmTest(unittest.TestCase):
    def setUp(self):
        random.seed(0)

    def test_merge_sort_is_correct_and_stable(self):
        for size in range(50):
            items = [(random.randrange(5), i) for i in range(size)]
            result = merge_sort(items, lambda x: x[0])
            self.assertEqual(set(result), set(items))
            # (값, 원래 위치)가 계속 커지면 값 순서와 안정성이 모두 지켜진 것이다.
            self.assertTrue(all(a < b for a, b in zip(result, result[1:])))

    def test_topological_order_puts_parents_first(self):
        for _ in range(200):
            graph = random_graph(10)
            shuffled = dict(random.sample(list(graph.items()), len(graph)))
            order = topological_order(shuffled)
            self.assertEqual(set(order), set(graph))
            for node, parents in graph.items():
                for parent in parents:
                    self.assertLess(order.index(parent), order.index(node))

    def test_shortest_path_matches_brute_force(self):
        for _ in range(500):
            graph = random_graph(8)
            start, goal = random.choices(list(graph), k=2)
            self.assertEqual(
                shortest_path(graph, start, goal), smallest_shortest_path(graph, start, goal)
            )

    def test_ancestors_has_no_duplicates(self):
        diamond = {"a": [], "b": ["a"], "c": ["a"], "d": ["b", "c"]}
        found = find_ancestors(diamond, "d")
        self.assertEqual((len(found), set(found)), (3, {"a", "b", "c"}))


class CommandTest(unittest.TestCase):
    def setUp(self):
        """PDF 예시와 같은 그래프: c0001 <- c0002(feature), c0001 <- c0003(main)"""
        self.app = MiniGit()
        for line in (
            'init "Alice Kim"', 'commit "Initial commit"', "branch feature", "switch feature",
            'commit "Add login feature"', "switch main", 'commit "Add payment feature"',
        ):
            self.app.execute(line)

    def check_error(self, line, message, app=None):
        with self.assertRaises(GitError) as caught:
            (app or self.app).execute(line)
        self.assertEqual(str(caught.exception), message)

    def test_branch_and_commit(self):
        self.assertEqual(self.app.repo.branches, {"main": "c0003", "feature": "c0002"})
        self.assertEqual(self.app.repo.commits["c0003"].parents, ("c0001",))

    def test_path(self):
        self.assertEqual(self.app.execute("PATH c0002 c0003"), "Path: c0002 -> c0001 -> c0003")
        self.assertEqual(self.app.execute("path c0001 c0001"), "Path: c0001")

    def test_search(self):
        self.assertEqual(
            self.app.execute('search "LOGIN"'), "Found 1 commit\n- c0002: Add login feature"
        )
        self.assertIn("Found 2 commits", self.app.execute("search feature"))
        self.assertIn("Found 1 commit\n", self.app.execute('search "feature login"'))
        self.assertIn("Found 3 commits", self.app.execute('SEARCH --author="Alice Kim"'))
        self.assertEqual(self.app.execute("search log"), "Found 0 commits")

    def test_log_sort(self):
        repo = self.app.repo
        repo.author = "Aaron"
        repo.commit("By Aaron")
        by_author = [c.hash for c in repo.log("author")]
        self.assertEqual(by_author, ["c0004", "c0001", "c0002", "c0003"])
        old = repo.commits["c0003"]
        object.__setattr__(old, "timestamp", datetime.now() - timedelta(days=1))
        self.assertEqual(repo.log("date")[0].hash, "c0003")

    def test_merge(self):
        self.app.execute("merge feature")
        self.assertEqual(self.app.repo.commits["c0004"].parents, ("c0003", "c0002"))
        self.assertEqual(self.app.execute("ancestors c0004").count("commit c"), 3)
        self.check_error("merge feature", "Already up to date.")

    def test_errors(self):
        for line in (
            "commit", "commit Add login", 'commit "open', 'commit ""', "log --sort-by=name",
            "log date", "search --author=", "search --name=x", "path c0001", 'branch "a b"',
        ):
            with self.subTest(line):
                self.check_error(line, "Invalid args")
        self.check_error("switch nope", "Unknown branch: nope")
        self.check_error("path c0001 zzz", "Unknown commit: zzz")
        self.check_error("ancestors zzz", "Unknown commit: zzz")
        self.check_error("branch feature", "Branch already exists: feature")
        self.check_error("push", "Unknown command: push")
        self.check_error("init Bob", "Already initialized")

    def test_before_first_commit(self):
        app = MiniGit()
        self.check_error("log", "Not initialized. Run: INIT <user_name>", app)
        app.execute("INIT Bob")
        self.check_error("branch dev", "No commits yet", app)
        self.assertEqual(app.execute("log"), "No commits yet")


if __name__ == "__main__":
    unittest.main()
