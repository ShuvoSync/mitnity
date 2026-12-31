import uuid

from rest_framework import serializers

MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


class SafeImageField(serializers.ImageField):
    """Checks size and real content, and replaces the user's file name."""

    def to_internal_value(self, data):
        if getattr(data, "size", 0) > MAX_IMAGE_BYTES:
            raise serializers.ValidationError("The image must be 5 MB or smaller.")
        file = super().to_internal_value(data)
        extension = IMAGE_TYPES.get(file.image.format)
        if extension is None:
            raise serializers.ValidationError("Use a JPG, PNG or WebP image.")
        file.name = f"{uuid.uuid4().hex}.{extension}"
        return file
