# Mini Git

커밋 그래프, 탐색, 정렬, 역색인을 직접 구현한 CLI 프로그램이다. 파일 내용은 추적하지 않으며, 데이터는 실행 중에만 메모리에 유지된다.

## 실행

Python 3.10 이상이 필요하며 추가로 설치할 라이브러리는 없다.

```
python main.py               # 실행
python -m unittest           # 테스트
```

## 명령어

명령어는 대소문자를 구분하지 않는다. 공백이 있는 값은 따옴표로 감싼다.

| 명령어                                        | 기능                                                  |
| --------------------------------------------- | ----------------------------------------------------- |
| `INIT <user_name>`                            | 저장소를 초기화하고 `main` 브랜치와 사용자를 설정한다 |
| `BRANCH <branch_name>`                        | 현재 커밋을 가리키는 브랜치를 만든다                  |
| `SWITCH <branch_name>`                        | HEAD를 지정한 브랜치로 옮긴다                         |
| `COMMIT <message>`                            | 현재 HEAD를 부모로 하는 커밋을 만든다                 |
| `LOG`                                         | 모든 커밋을 부모가 먼저 나오도록 출력한다             |
| `LOG --sort-by=date` / `LOG --sort-by=author` | 날짜 또는 작성자 오름차순으로 출력한다                |
| `PATH <commit1> <commit2>`                    | 최단 경로를 출력한다. 없으면 `No path`                |
| `ANCESTORS <commit_hash>`                     | 모든 조상 커밋을 출력한다                             |
| `SEARCH <keyword>`                            | 메시지에 키워드가 있는 커밋을 출력한다                |
| `SEARCH --author=<name>`                      | 해당 작성자의 커밋을 출력한다                         |
| `MERGE <branch_name>`                         | 부모가 2개인 커밋을 만든다 (보너스)                   |
| `EXIT` / `QUIT`                               | 종료한다                                              |

## 실행 예시

실제 실행 결과이다. 시각은 실행할 때마다 달라진다.

```
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> commit "Initial commit"
[main c0001] Initial commit

mini-git> branch feature
Created branch: feature

mini-git> switch feature
Switched to branch: feature

mini-git> commit "Add login feature"
[feature c0002] Add login feature

mini-git> switch main
Switched to branch: main

mini-git> commit "Add payment feature"
[main c0003] Add payment feature

mini-git> log
commit c0001 (Alice, 2026-12-31 07:52:03)
    Initial commit
commit c0002 (Alice, 2026-12-31 07:52:03) [feature]
    Add login feature
commit c0003 (Alice, 2026-12-31 07:52:03) [main]
    Add payment feature

mini-git> path c0002 c0003
Path: c0002 -> c0001 -> c0003

mini-git> search "login"
Found 1 commit
- c0002: Add login feature

mini-git> merge feature
[main c0004] Merge branch 'feature' into main

mini-git> ancestors c0004
commit c0003 (Alice, 2026-12-31 07:52:03)
    Add payment feature
commit c0002 (Alice, 2026-12-31 07:52:03) [feature]
    Add login feature
commit c0001 (Alice, 2026-12-31 07:52:03)
    Initial commit

mini-git> switch unknown
Unknown branch: unknown

mini-git> exit
```

## 오류 메시지

오류가 나도 프로그램은 종료되지 않고 다음 명령을 기다린다.

| 메시지                                   | 상황                                               |
| ---------------------------------------- | -------------------------------------------------- |
| `Invalid args`                           | 인자의 개수나 형식이 잘못됨, 따옴표를 닫지 않음    |
| `Unknown branch: <name>`                 | 없는 브랜치                                        |
| `Unknown commit: <hash>`                 | 없는 커밋                                          |
| `Unknown command: <name>`                | 없는 명령어                                        |
| `Branch already exists: <name>`          | 이미 있는 브랜치를 다시 생성                       |
| `No commits yet`                         | 커밋이 없는 상태에서 `BRANCH`, `MERGE`, `LOG` 실행 |
| `Not initialized. Run: INIT <user_name>` | `INIT` 전에 다른 명령 실행                         |
| `Already initialized`                    | `INIT` 재실행                                      |
| `Already up to date.`                    | 합칠 새 커밋이 없는 `MERGE`                        |

## 파일 구성

| 파일                        | 역할                                  |
| --------------------------- | ------------------------------------- |
| `main.py`                   | 명령 해석, 결과 출력, REPL            |
| `minigit/repository.py`     | 커밋, 브랜치, HEAD 관리               |
| `minigit/algorithms.py`     | 정렬, 위상 정렬, 최단 경로, 조상 탐색 |
| `minigit/inverted_index.py` | 키워드/작성자 역색인                  |
| `test_mini_git.py`          | 자동 테스트                           |

## 핵심 원리

- **커밋 그래프가 DAG인 이유**: 자식이 부모를 가리키므로 방향이 있다. 부모는 자식보다 먼저 만들어지고 이후 바뀌지 않으므로 순환이 없다.
- **부모 우선 로그**: 부모가 모두 출력된 커밋만 대기열에 넣는 위상 정렬(Kahn 알고리즘)을 사용한다.
- **최단 경로**: 부모 연결을 무방향으로 보고 BFS로 찾는다. 이웃을 사전순으로 방문하므로 최단 경로가 여러 개면 사전순으로 가장 작은 경로가 선택된다.
- **조상 탐색**: 부모 방향으로 DFS를 수행하고, 방문 기록으로 중복 출력을 막는다.
- **정렬**: 병합 정렬을 직접 구현했다. 값이 같으면 왼쪽 항목을 먼저 선택하므로 안정 정렬이다.
- **역색인**: 커밋할 때 `단어 -> 커밋 hash 목록`과 `작성자 -> 커밋 hash 목록`을 갱신한다. 검색할 때는 모든 커밋을 순회하지 않고 이 목록만 조회한다.

## 구현 범위

- 표준 정렬 API(`sorted()`, `list.sort()` 등)와 그래프 전용 라이브러리를 사용하지 않는다.
- 파일 내용 추적, 네트워크 통신, 파일 저장은 구현하지 않는다.
- 보너스 과제 중 merge만 구현했다. diff와 정렬 성능 비교는 포함하지 않는다.

## 설계에서 정한 것

선택지를 비교한 자세한 근거는 [DECISIONS.md](DECISIONS.md)에 있다.

| 항목                | 결정                                  | 이유                                  |
| ------------------- | ------------------------------------- | ------------------------------------- |
| 커밋 hash           | `c0001`부터 증가하는 번호             | 번호가 반복되지 않아 중복이 없다      |
| 정렬                | 병합 정렬                             | 최악에도 O(n log n)이고 안정 정렬이다 |
| 정렬 동률           | 먼저 만든 커밋이 앞                   | 안정 정렬이 생성 순서를 유지한다      |
| `LOG` 범위          | 모든 브랜치                           | 갈라진 그래프 전체를 확인할 수 있다   |
| `LOG`의 `[이름]`    | 그 커밋을 현재 가리키는 브랜치        | 브랜치가 이름표임을 보여 준다         |
| `ANCESTORS`         | 자기 자신은 제외                      | 조상은 부모 방향의 커밋만 뜻한다      |
| 키워드 검색         | 단어 전체 일치, 여러 단어는 모두 포함 | 공백으로 나눈 단어를 색인의 키로 쓴다 |
| 작성자 검색         | 대소문자까지 정확히 일치              | 이름은 식별자로 본다                  |
| 첫 커밋 전 `BRANCH` | 오류                                  | 가리킬 커밋이 없다                    |
| `INIT` 재실행       | 오류                                  | 실수로 기록을 지우지 않는다           |

## 시간복잡도

V는 커밋 수, E는 부모 연결 수, k는 검색 결과 수이다.

| 기능                        | 알고리즘        | 시간복잡도                  |
| --------------------------- | --------------- | --------------------------- |
| hash로 커밋 찾기            | 해시맵(`dict`)  | 평균 O(1)                   |
| `LOG`                       | 위상 정렬(Kahn) | O(V + E)                    |
| `LOG --sort-by`             | 병합 정렬       | 평균/최악 O(V log V)        |
| `PATH`                      | BFS             | O(V + E) + 이웃 정렬 비용   |
| `ANCESTORS`                 | DFS             | 탐색 O(V + E)               |
| `SEARCH` (단어 1개, 작성자) | 역색인          | 평균 O(k), 순회 검색은 O(V) |
