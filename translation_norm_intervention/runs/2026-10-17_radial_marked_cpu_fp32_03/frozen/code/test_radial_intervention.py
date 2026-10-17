"""Tensor/hook tests only; not tests of pretrained translation behavior."""
import pytest
import torch
from torch import nn
from radial_intervention import RadialScale


class IdentityBlock(nn.Module):
    def forward(self, hidden_states, **kwargs):
        return hidden_states


def sample():
    return torch.tensor([[[1., 2., 3.], [3., 4., 0.], [2., -1., 5.]]])


def test_only_selected_position_changes_and_input_is_not_mutated():
    block, x = IdentityBlock(), sample()
    clean = x.clone()
    with RadialScale(block, 1, 0.5, 3) as intervention:
        out = block(x)
    assert torch.equal(x, clean)
    assert torch.equal(out[:, [0, 2]], clean[:, [0, 2]])
    assert torch.equal(out[:, 1], 0.5 * clean[:, 1])
    assert intervention.log.norm_ratio == pytest.approx(0.5)
    assert intervention.log.cosine_before_after == pytest.approx(1.)


def test_keyword_input():
    block, x = IdentityBlock(), sample()
    with RadialScale(block, 1, 2., 3):
        out = block(hidden_states=x)
    assert torch.equal(out[:, 1], 2. * x[:, 1])


def test_scale_one_is_exact_no_op():
    for dtype in (torch.float32, torch.float64):
        block = IdentityBlock()
        x = sample().to(dtype) / 7.0
        with RadialScale(block, 1, 1., 3):
            out = block(x)
        assert torch.equal(x, out)


def test_one_shot_and_cleanup():
    block, x = IdentityBlock(), sample()
    with RadialScale(block, 1, 0.5, 3) as intervention:
        first = block(x)
        later = block(x[:, :1])  # Simulate a subsequent one-token decode call.
    assert torch.equal(first[:, 1], 0.5 * x[:, 1])
    assert torch.equal(later, x[:, :1])
    assert intervention.calls == 2 and intervention.interventions == 1
    assert torch.equal(block(x), x)


@pytest.mark.parametrize("scale", [0., -1., float("nan"), float("inf")])
def test_invalid_scale_rejected(scale):
    with pytest.raises(ValueError):
        RadialScale(IdentityBlock(), 1, scale, 3)


def test_wrong_length_rejected_and_hook_removed():
    block, x = IdentityBlock(), sample()
    with pytest.raises(ValueError):
        with RadialScale(block, 1, 0.5, 4):
            block(x)
    assert torch.equal(block(x), x)


def test_unused_intervention_rejected():
    with pytest.raises(RuntimeError):
        with RadialScale(IdentityBlock(), 1, 0.5, 3):
            pass


def test_rmsnorm_scale_invariance_and_residual_direction_change_toy():
    # Algebra illustration, not learned/model data.
    h = torch.tensor([10., 0.], dtype=torch.float64)
    update = torch.tensor([0., 2.], dtype=torch.float64)
    def rms(x):
        return x / torch.sqrt(x.square().mean() + 1e-12)
    assert torch.allclose(rms(h), rms(0.5 * h), atol=1e-10, rtol=1e-10)
    assert not torch.allclose(rms(h + update), rms(0.5 * h + update))
