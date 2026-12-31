"""정렬과 그래프 탐색 알고리즘. 저장소나 화면 출력에 의존하지 않는다.

그래프는 {커밋 hash: [부모 hash, ...]} 형태의 dict로 받는다.
"""

from collections import deque


def merge_sort(items, key=lambda item: item):
    """key 기준 오름차순으로 정렬한 새 list를 반환한다.

    병합 정렬: 평균/최악 O(n log n), 추가 메모리 O(n), 안정 정렬.
    """
    if len(items) <= 1:
        return list(items)
    middle = len(items) // 2
    left = merge_sort(items[:middle], key)
    right = merge_sort(items[middle:], key)

    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        # 오른쪽이 "더 작을 때만" 오른쪽을 고른다. 같으면 왼쪽이 먼저이므로 안정 정렬이다.
        if key(right[j]) < key(left[i]):
            merged.append(right[j])
            j += 1
        else:
            merged.append(left[i])
            i += 1
    return merged + left[i:] + right[j:]


def topological_order(parents):
    """부모가 항상 자식보다 먼저 나오는 순서를 반환한다. Kahn 알고리즘, O(V + E)."""
    children = {node: [] for node in parents}
    for node, node_parents in parents.items():
        for parent in node_parents:
            children[parent].append(node)

    remaining = {node: len(node_parents) for node, node_parents in parents.items()}
    queue = deque(node for node, count in remaining.items() if count == 0)
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for child in children[node]:
            remaining[child] -= 1
            if remaining[child] == 0:  # 부모가 모두 출력된 커밋만 대기열에 넣는다.
                queue.append(child)
    return order


def shortest_path(parents, start, goal):
    """부모 연결을 무방향으로 보고 최단 경로를 BFS로 찾는다. 없으면 None.

    이웃을 사전순으로 방문하고 처음 도착한 경로만 남기므로,
    최단 경로가 여러 개면 사전순으로 가장 작은 경로가 선택된다.
    """
    neighbors = {node: list(node_parents) for node, node_parents in parents.items()}
    for node, node_parents in parents.items():
        for parent in node_parents:
            neighbors[parent].append(node)

    previous = {start: None}  # 방문 기록과 경로 복원을 겸한다.
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = previous[node]
            return path[::-1]
        for neighbor in merge_sort(neighbors[node]):
            if neighbor not in previous:
                previous[neighbor] = node
                queue.append(neighbor)
    return None


def find_ancestors(parents, start):
    """start에서 도달 가능한 모든 조상을 DFS로 찾는다(자기 자신 제외). O(V + E)."""
    visited, order, stack = {start}, [], [start]
    while stack:
        for parent in parents[stack.pop()]:
            if parent not in visited:
                visited.add(parent)
                order.append(parent)
                stack.append(parent)
    return order
