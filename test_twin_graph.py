"""Compare the paired-eye predicate with truth tables on abstract graphs."""

import unittest
from itertools import combinations, product
from random import Random

from go_twin import forces_eye


def truth_table(neighbors, links):
    """Every endpoint selection must surround at least one unpaired vertex."""
    endpoints = {p for link in links for p in link}
    candidates = [adj for p, adj in neighbors.items() if p not in endpoints and len(adj) <= 2]
    for choices in product(*links):
        selected = set(choices)
        if not any(adj <= selected for adj in candidates):
            return False
    return True


def graph(links, neighborhoods):
    """Create simple undirected graphs with the specified unpaired vertices."""
    adjacent = {p: set() for link in links for p in link}
    start = max(adjacent, default=0) + 1
    for vertex, group in enumerate(neighborhoods, start):
        adjacent[vertex] = set(group)
        for other in group:
            adjacent[other].add(vertex)
    return {p: frozenset(group) for p, group in adjacent.items()}


class TwinGraph(unittest.TestCase):
    def check(self, neighbors, links):
        self.assertIs(forces_eye(neighbors, links), truth_table(neighbors, links), (neighbors, links))

    def test_isolated_points_and_excluded_endpoints(self):
        self.check({}, ())
        self.check({42: frozenset()}, ())
        links = ((4, 19),)
        self.check(graph(links, []), links)
        self.check(graph(links, [()]), links)
        self.check(graph(links, [(4, 19)]), links)
        self.check(graph(links, [(4,), (19,)]), links)
        # Neither of these unpaired neighbors can be selected.
        self.check({4: frozenset(), 19: frozenset(),
                    21: frozenset({22}), 22: frozenset({21})}, links)

    def test_all_two_pair_neighborhood_families(self):
        links = ((0, 17), (31, 104))
        endpoints = [0, 17, 31, 104]
        groups = [(p,) for p in endpoints] + list(combinations(endpoints, 2))
        # All 1,024 subsets of the possible unary and binary conditions.
        for enabled in product((False, True), repeat=len(groups)):
            adjacent = graph(links, [group for group, present in zip(groups, enabled) if present])
            self.check(adjacent, links)

    def test_every_assignment_can_have_a_different_eye(self):
        links = ((7, 10), (4, 23))
        all_choices = list(product(*links))
        self.assertTrue(forces_eye(graph(links, all_choices), links))
        for missing in all_choices:
            remaining = [group for group in all_choices if group != missing]
            self.assertFalse(forces_eye(graph(links, remaining), links))
        # Even complete coverage by degree-three terms is out of scope.
        triples = links + ((61, 3),)
        self.assertFalse(forces_eye(graph(triples, product(*triples)), triples))

    def test_endpoint_order_and_implication_chains(self):
        links = tuple((3 * i, 3 * i + 2) for i in range(8))
        groups = [(links[0][0],)]
        groups.extend((a[1], b[0]) for a, b in zip(links, links[1:]))
        groups.append((links[-1][1],))
        for pairing in (links, tuple((b, a) for a, b in reversed(links))):
            self.check(graph(links, groups), pairing)
            for skipped in range(len(groups)):
                self.check(graph(links, groups[:skipped] + groups[skipped+1:]), pairing)

    def test_irregular_graphs_include_edges_between_unpaired_points(self):
        rng = Random(3809)
        for _ in range(400):
            count = rng.randint(1, 7)
            labels = rng.sample(range(600), 2 * count + rng.randint(1, 12))
            links = tuple(zip(labels[:count], labels[count:2*count]))
            adjacent = {p: set() for p in labels}
            for p, q in combinations(labels, 2):
                if rng.random() < 0.15:
                    adjacent[p].add(q)
                    adjacent[q].add(p)
            self.check({p: frozenset(group) for p, group in adjacent.items()}, links)


if __name__ == "__main__":
    unittest.main()
