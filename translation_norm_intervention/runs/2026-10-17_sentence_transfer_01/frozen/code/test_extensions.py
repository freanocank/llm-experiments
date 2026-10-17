"""Tests for scientific controls: geometry, dtype equivalence and hook lifetime."""
import copy
import unittest
import torch
from torch import nn

from restoration import VectorHook, restored_vector
from streaming_cpu import FloatLinear, FloatEmbedding, convert_storage


class ExtensionTests(unittest.TestCase):
    def test_restoration_keeps_the_intended_component(self):
        a = torch.tensor([3.,4.,2.]); b = torch.tensor([-2.,1.,4.])
        norm = restored_vector(a,b,"norm")
        direction = restored_vector(a,b,"direction")
        self.assertTrue(torch.allclose(norm.norm(),b.norm()))
        self.assertTrue(torch.allclose(norm/norm.norm(),a/a.norm()))
        self.assertTrue(torch.allclose(direction.norm(),a.norm()))
        self.assertTrue(torch.allclose(direction/direction.norm(),b/b.norm()))
        self.assertTrue(torch.equal(restored_vector(a,b,"full"),b))
        self.assertTrue(torch.equal(restored_vector(a,b,"none"),a))

    def test_zero_and_nonfinite_are_rejected(self):
        for invalid in [torch.zeros(3),torch.tensor([float('nan'),1.,2.])]:
            with self.assertRaises(ValueError): restored_vector(invalid,torch.ones(3),"norm")

    def test_fp32_linear_matches_conventional_cast_exactly(self):
        torch.manual_seed(0)
        base=nn.Linear(7,5).bfloat16()
        conventional=copy.deepcopy(base).float()
        stream=FloatLinear(base)
        for length in [1,5,11]:
            x=torch.randn(1,length,7)
            self.assertTrue(torch.equal(conventional(x),stream(x)))
        self.assertEqual(base.weight.dtype,torch.bfloat16)

    def test_fp32_embedding_matches_and_keeps_storage(self):
        base=nn.Embedding(13,7).bfloat16()
        ids=torch.tensor([[1,2,9]])
        self.assertTrue(torch.equal(copy.deepcopy(base).float()(ids),FloatEmbedding(base)(ids)))
        self.assertEqual(base.weight.dtype,torch.bfloat16)

    def test_hook_is_local_and_removed_before_decode(self):
        block=nn.Identity(); x=torch.arange(12,dtype=torch.float32).reshape(1,3,4)+1
        with VectorHook(block,1,3,torch.tensor([4.,3.,2.,1.]),"full") as hook:
            out=block(x)
            self.assertTrue(torch.equal(out[:,0],x[:,0]))
            self.assertTrue(torch.equal(out[:,2],x[:,2]))
            self.assertTrue(torch.equal(x,torch.arange(12,dtype=torch.float32).reshape(1,3,4)+1))
        self.assertEqual(hook.calls,1)
        self.assertTrue(torch.equal(block(x),x))
        self.assertEqual(len(block._forward_hooks),0)

    def test_nested_conversion_preserves_forward(self):
        module=nn.Sequential(nn.Embedding(13,7),nn.Linear(7,5)).bfloat16()
        reference=copy.deepcopy(module).float()
        converted=convert_storage(module)
        self.assertEqual(converted,{"linear":1,"embedding":1})
        self.assertTrue(torch.equal(module(torch.tensor([[1,4]])),reference(torch.tensor([[1,4]]))))


if __name__ == '__main__': unittest.main()
