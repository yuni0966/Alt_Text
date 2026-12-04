"""Frozen paid-column vector execution; the R7 adapter uses vector=True."""
import numpy as np
import torch

class VectorQuery:
    def __init__(self, c, law, core):
        self.c, self.law, self.core = c, law, core
        D = core.D
        self.H = np.asarray(c["words"], dtype=np.int8)
        self.groups = D.measurement_groups(c)
        self.m = len(self.groups)
        self.all = (1 << self.m) - 1
        self.valid, self.pi = D.complete(c), law.pi(c)
        self.support = np.array([D.fact(w, c["query"]) == "S" for w in c["words"]])
        self.scope = (c["n"], c["sensor"], c["registered"], c["interference"])
        signatures = [D.signature(c, k) for k in D.allowed(c)]
        fields = [i for i in range(5) if all(s[i] == signatures[0][i] for s in signatures)] + [5]
        self.bound = self.gaps(D.allowed(c)[0], fields)
        self.possible = self.mask(self.bound)

    def field_gap(self, field, val):
        key = (*self.scope, field, val)
        if key not in self.law.cache:
            inp = self.core.B.kernel_feature(self.c, field, val)
            with torch.no_grad():
                lp = self.law.channel(torch.tensor(inp, device="cuda"))[:self.core.B.FIELDS[field]]
            self.law.cache[key] = lp.double().cpu().numpy()
            self.law.logical["kernel_compilation_NN_rows"] += 1
            self.law.logical["kernel_compilation_MAC"] += 19*128 + 128*128 + 128*3
        lp = self.law.cache[key]
        return np.max(lp) - lp[self.c["observation"][field]]

    def gaps(self, state, fields):
        gaps = np.zeros(len(self.H), dtype=np.float64)
        masks = self.core.D.field_masks(self.c, state)
        for f in fields:
            if f == 5 or masks[f] is None:
                gaps += self.field_gap(f, 0 if f == 5 else 2)
            else:
                mask, inverse = masks[f]
                cols = [i for i in range(self.c["n"]) if mask & (1 << i)]
                vals = np.bitwise_xor.reduce(self.H[:, cols], axis=1) ^ inverse
                lo, hi = int(vals.min()), int(vals.max())
                if lo == hi:
                    gaps += self.field_gap(f, lo)
                else:
                    gaps += np.where(vals, self.field_gap(f, 1), self.field_gap(f, 0))
        return gaps

    def mask(self, gaps):
        ok = gaps <= self.core.RAW
        return int(np.any(ok & self.support)) + 2 * int(np.any(ok & ~self.support))

    def verify(self, group, physical_cache=False):
        return self.mask(self.gaps(self.groups[group][0], range(6))), None, None

    def proof(self, visited, lower):
        upper = lower if visited == self.all else self.possible
        return upper, self.valid and lower == upper

def trajectory(c, law, core, seed, vector=True):
    q = VectorQuery(c, law, core) if vector else core.Query(c, law)
    return q, core.rollout(q, "PRIOR-NR", seed, 0)[0]

def outcome(c, law, core, seed):
    _, path = trajectory(c, law, core, seed)
    row = path[-1]
    return row["lo"], bool(row["proof"]), row["steps"]
