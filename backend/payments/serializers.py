from rest_framework import serializers


class SoldTypeSerializer(serializers.Serializer):
    name = serializers.CharField()
    price = serializers.DecimalField(max_digits=8, decimal_places=2)
    valid = serializers.IntegerField(help_text="Tickets that are not cancelled")


class SalesSerializer(serializers.Serializer):
    currency = serializers.CharField()
    received_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    refunded_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    net_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    tickets = SoldTypeSerializer(many=True)
