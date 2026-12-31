import uuid

from PIL import Image
from rest_framework import serializers

MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


class SafeImageField(serializers.ImageField):
    """Checks size and real content, and replaces the user's file name."""

    def to_internal_value(self, data):
        if getattr(data, "size", 0) > MAX_IMAGE_BYTES:
            raise serializers.ValidationError("The image must be 5 MB or smaller.")
        # Only these readers may touch the file. The ones for rare formats are
        # where most security holes in image libraries are found.
        try:
            kind = Image.open(data, formats=list(IMAGE_TYPES)).format
            data.seek(0)
        except Exception:
            raise serializers.ValidationError("Use a JPG, PNG or WebP image.")
        file = super().to_internal_value(data)
        file.name = f"{uuid.uuid4().hex}.{IMAGE_TYPES[kind]}"
        return file
