"""Process-local FP32 arithmetic while preserving packed four-bit parameters."""
from collections import Counter
import mlx.core as mx
from mlx.utils import tree_flatten


def promote_floating_parameters(model):
    before = dict(tree_flatten(model.parameters()))
    integer = {k: v for k, v in before.items() if not mx.issubdtype(v.dtype, mx.floating)}
    trainable_before = {k for k, _ in tree_flatten(model.trainable_parameters())}
    model.set_dtype(mx.float32)
    after = dict(tree_flatten(model.parameters()))
    if set(after) != set(before):
        raise ValueError('Promotion changed parameter names')
    if any(after[k] is not value for k, value in integer.items()):
        raise ValueError('Packed integer tensor changed during promotion')
    if any(value.dtype != mx.float32 for value in after.values() if mx.issubdtype(value.dtype, mx.floating)):
        raise ValueError('A floating parameter was not promoted')
    if trainable_before != {k for k, _ in tree_flatten(model.trainable_parameters())}:
        raise ValueError('Promotion changed trainability')
    mx.eval(model.parameters())
    return {'before_dtypes': dict(Counter(str(v.dtype) for v in before.values())),
            'after_dtypes': dict(Counter(str(v.dtype) for v in after.values())),
            'packed_integer_tensors_unchanged': len(integer),
            'trainable_tensor_set_unchanged': True,
            'scope': 'Only in-memory floating tensors; packed weights and files unchanged'}
