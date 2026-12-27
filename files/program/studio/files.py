"""Where the picture program and its models are."""

import os

import config

HERE = config.HERE


M = os.path.join(HERE, "models", "pictures")


SD = os.environ.get("AI_STUDIO") or os.path.join(
    HERE, "engines", "pictures", "sd-cli.exe" if os.name == "nt" else "sd-cli"
)


def first(*parts):
    """The model file whose name holds all these words."""
    return (
        next(
            (
                os.path.join(M, f)
                for f in sorted(os.listdir(M))
                if all(p in f.lower() for p in parts) and not f.endswith(".part")
            ),
            "",
        )
        if os.path.isdir(M)
        else ""
    )


def can(kind="image"):
    return os.path.exists(SD) and all(
        [first("z-image"), first("qwen3-4b"), first("ae.safetensors")]
        + ([first("ti2v-5b"), first("umt5"), first("taew2_2") or first("wan2.2_vae")] if kind == "video" else [])
    )
