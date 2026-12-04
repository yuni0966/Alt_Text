"""Independent teaching example. Four jobs, two identical cores, no dependencies."""
import argparse
import itertools
import random

TIMES = (6, 5, 4, 3)


def loads(plan):
    return tuple(sum(t for t, j in zip(TIMES, plan) if j == k) for k in (1, 2))


def makespan(plan):
    return max(loads(plan))


def search(seed, size=6, generations=25):
    rng = random.Random(seed)
    pop = [tuple(rng.choice((1, 2)) for _ in TIMES) for _ in range(size)]
    lower = max(max(TIMES), (sum(TIMES) + 1) // 2)

    def select():
        return min(rng.sample(pop, 2), key=makespan)

    for generation in range(generations + 1):
        best = min(pop, key=makespan)
        print(f"Generation {generation}: {best}, loads {loads(best)}, time {makespan(best)} ms")
        if makespan(best) == lower or generation == generations:
            return best
        children = [best]
        while len(children) < size:
            a, b = select(), select()
            cut = rng.randrange(1, len(TIMES))
            child = a[:cut] + b[cut:]
            children.append(tuple(3 - x if rng.random() < 0.12 else x for x in child))
        pop = children


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7)
    best = search(parser.parse_args().seed)
    # Exhaustive verification is deliberately outside the search.
    optimum = min(map(makespan, itertools.product((1, 2), repeat=len(TIMES))))
    print(f"Exact optimum: {optimum} ms. Search gap: {makespan(best) - optimum} ms.")

