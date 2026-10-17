"""Small CPU check of hook isolation, zeroing, and representable norm matching."""
import types
import torch
from components import Intervention


def main():
    module=torch.nn.Linear(8,8,bias=False,dtype=torch.bfloat16)
    with torch.no_grad():module.weight.copy_(torch.eye(8,dtype=torch.bfloat16))
    model=types.SimpleNamespace(model=types.SimpleNamespace(layers=[
        types.SimpleNamespace(mlp=types.SimpleNamespace(down_proj=module))]))
    selection={'candidates':[{'block':1,'coordinate':0},{'block':1,'coordinate':1}]}
    x=torch.tensor([[[3,4,1,2,5,6,7,8],[6,8,4,1,3,5,2,9]]],dtype=torch.bfloat16)
    for mode in ['sham','target_zero','random_zero','random_energy']:
        random_set={1:[2,3]} if mode.startswith('random') else None
        with torch.inference_mode(),Intervention(model,selection,mode,random_set) as hook:
            y=module(x)
        if mode=='sham':assert torch.equal(x,y)
        if mode=='target_zero':assert not y[...,:2].any() and torch.equal(x[...,2:],y[...,2:])
        if mode=='random_zero':assert not y[...,2:4].any() and torch.equal(x[...,:2],y[...,:2])
        if mode=='random_energy':
            assert torch.equal(x[...,:2],y[...,:2])
            assert torch.allclose((y.float()-x.float()).norm(dim=-1),x[...,:2].float().norm(dim=-1),rtol=.01)
        assert not module._forward_pre_hooks
        print(mode,'PASS')
    print('This representable toy does not establish norm accuracy for arbitrary BF16 inputs.')


if __name__=='__main__':main()
