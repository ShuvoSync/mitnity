from django.db import models


class CountryChoices(models.TextChoices):
    AE = "AE", "United Arab Emirates"
    BD = "BD", "Bangladesh"
    IN = "IN", "India"
    PK = "PK", "Pakistan"
    US = "US", "United States"
    UK = "UK", "United Kingdom"
    CA = "CA", "Canada"


class GenderChoices(models.TextChoices):
    MALE = "male", "Male"
    FEMALE = "female", "Female"
    OTHER = "other", "Other"
