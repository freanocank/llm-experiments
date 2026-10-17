"""Patch controls with matched locations and displacement lengths."""
import torch

MODES = ("term_src", "term_self", "term_rand_delta", "term_donor_delta", "term_zero")


def control_vectors(original, source, donor, generator):
    original32, source32, donor32 = original.float(), source.float(), donor.float()
    distance = (source32 - original32).norm()
    random = torch.randn(original.shape, generator=generator, dtype=torch.float32).to(original.device)

    def at_distance(direction):
        norm = direction.norm()
        if distance.item() == 0:
            return original.clone()
        if norm.item() == 0:
            raise ValueError("跨术语对照方向为零，无法匹配干预距离。")
        return (original32 + direction / norm * distance).to(original.dtype)

    return {
        "term_src": source,
        "term_self": original.clone(),
        "term_rand_delta": at_distance(random),
        "term_donor_delta": at_distance(donor32 - original32),
        "term_zero": torch.zeros_like(original),  # Deliberately destructive, NOT matched.
    }
