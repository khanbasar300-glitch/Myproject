# Minimal PIL.Image stub. ReportLab imports `Image` at the top of
# `reportlab.lib.utils`. As long as the import succeeds, text-only
# PDF generation works without Pillow being installed.

class Image:  # noqa: D401 - placeholder type
    """Stub class. Not a real PIL Image."""


def open(*args, **kwargs):
    raise RuntimeError(
        "PIL stub: real Pillow is required to embed images. "
        "This generator only produces text/tables."
    )
