from rest_framework import serializers


class SalesSerializer(serializers.Serializer):
    currency = serializers.CharField()
    tickets_sold = serializers.IntegerField()
    sold_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    refunds = serializers.IntegerField()
    refunded_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
