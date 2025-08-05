from __future__ import annotations


def dfs_iterative(start_node: str, visited: set[str], undirected_graph: dict[str, set[str]]) -> set[str]:
    """Iterative depth-first search to explore all nodes in current tree"""
    current_tree = set()
    stack = [start_node]

    while stack:
        node = stack.pop()

        if node not in visited:
            visited.add(node)
            current_tree.add(node)

            # Add all unvisited neighbors to stack
            for neighbor in undirected_graph.get(node, set()):
                if neighbor not in visited:
                    stack.append(neighbor)

    return current_tree

def _build_undirected_graph(graph: dict[str, set[str]]) -> dict[str, set[str]]:
    undirected_graph = {node: set() for node in graph}

    for node, neighbors in graph.items():
        for neighbor in neighbors:
            undirected_graph[node].add(neighbor)
            undirected_graph[neighbor].add(node)

    return undirected_graph

def find_all_trees(graph: dict[str, set[str]]) -> list[set[str]]:
    """Find all trees in a disconnected forest represented as a directed adjacency dictionary.

    Args:
        graph: Dictionary mapping node names to sets of adjacent nodes (directed edges)

    Returns:
        List of sets, where each set contains the nodes of one tree

    """
    # First, create an undirected version by combining forward and backward edges
    undirected_graph = _build_undirected_graph(graph)

    visited = set()
    trees = []

    # Find all connected components (trees)
    for node in undirected_graph:
        if node not in visited:
            trees.append(dfs_iterative(node, visited, undirected_graph))

    return trees
