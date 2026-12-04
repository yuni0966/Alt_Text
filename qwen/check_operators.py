"""Small CPU forward checks on synthetic tensors. No base model, tuning or downloaded assets."""
import torch
from modules.operators import RICCSelector, RRCE, SAGRPlanner, validate_plan


@torch.no_grad()
def check():
    torch.manual_seed(7)
    a = RICCSelector().eval()
    out = a(torch.randn(2, 256), torch.randn(3, 256), torch.zeros(2, 2, 4))
    assert out["effect"].shape == (3,) and torch.isfinite(out["energy"]).all()
    print("A: finite joint score and three source effects")
    b = RRCE(128).eval()
    h = torch.randn(4, 128)
    updated, info = b(h, torch.randn(3, 384), torch.zeros(4, 3, 9),
                      torch.randn(4, 384), torch.randn(3, 4, 384), torch.zeros(3, 4))
    assert torch.equal(updated, h) and info["route_weights"].shape == (4, 3)
    print("B: zero-initialized correction preserves the hidden state")
    c = SAGRPlanner().eval()
    plan = dict(assignments=[0, 1], modes=[0, 2])
    validate_plan(plan, 2, 2)
    energy = c(torch.randn(2, 384), torch.eye(2), torch.eye(4)[[0, 2]], torch.randn(384))
    assert torch.isfinite(energy).all()
    try:
        validate_plan(dict(assignments=[0, 0], modes=[0, 2]), 2, 2)
    except ValueError:
        print("C: finite planning score and rejection of an empty block")
    else:
        raise AssertionError("An empty block passed the plan validator")


if __name__ == "__main__":
    check()

