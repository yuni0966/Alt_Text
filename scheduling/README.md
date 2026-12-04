# Two-core scheduling exercise

Four independent, non-preemptive jobs take 6, 5, 4 and 3 milliseconds on either identical core. Each gene selects a core. Minimize the larger load. The longest job and half the total load give a lower bound of 9 ms. One feasible schedule assigns the first and last jobs to the same core.

The example uses binary tournaments, single-point crossover, independent mutation and one elite. The exhaustive comparison runs after the search. This teaching exercise excludes communication, unequal core speeds and precedence constraints. Its timing figures are arithmetic examples.
