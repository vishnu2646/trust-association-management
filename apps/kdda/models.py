from django.db import models
from decimal import Decimal

# Create your models here.

class BaseModel(models.Model):
    user_id = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class TransactionMode(models.Model):
    mode = models.CharField(max_length=500)

    def __str__(self):
        return self.mode

class Transaction(BaseModel):
    TRANSACTION_CHOICES = [
        ("income", "Income"),
        ("expense", "Expense"),
    ]

    transaction_ref_no = models.CharField(max_length=100, unique=True)

    title = models.CharField(max_length=500)

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    transaction_date = models.DateField()

    transaction_by = models.CharField(
        max_length=255,
        blank=True,
        null=True,
    )

    description = models.TextField(
        blank=True,
        null=True,
    )

    details = models.TextField(
        blank=True,
        null=True,
    )

    transaction_reason = models.CharField(
        max_length=255,
        blank=True,
        null=True,
    )

    transaction_mode = models.ForeignKey(
        TransactionMode,
        on_delete=models.PROTECT,
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_CHOICES,
    )

    def __str__(self):
        return (
            f"{self.get_transaction_type_display()} - "
            f"{self.title} - ₹{self.amount}"
        )

    @property
    def is_cash_transaction(self):
        return not hasattr(self, "bank_transaction")


class BankTransaction(models.Model):
    transaction = models.OneToOneField(
        Transaction,
        on_delete=models.CASCADE,
        related_name="bank_transaction",
    )

    bank_name = models.CharField(max_length=255)

    bank_transaction_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    bank_transaction_date = models.DateField(
        blank=True,
        null=True,
    )

    def __str__(self):
        return f"{self.bank_name} ({self.bank_transaction_id})"

    def __str__(self):
        return f'{self.transaction_type} for {self.title} on {self.transaction_date} with amount of {self.amount}'

class OpeningInformation(models.Model):
    financial_year = models.CharField(max_length=500)
    starting_bank_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )  # Fixed typo: stating -> starting
    starting_balance_inHand = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )
    closing_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'kdda'

    def __str__(self):
        return f"{self.financial_year} year's cash in Hand is ₹{self.starting_balance_inHand} & cash at bank is ₹{self.starting_bank_balance}."

class TransactionCategory(models.Model):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSACTION_CHOICES = [(INCOME, "Income"), (EXPENSE, "Expense")]

    transaction_type = models.CharField(choices=TRANSACTION_CHOICES, max_length=500)
    transaction_name = models.CharField(max_length=500)

    def __str__(self):
        return f'{self.transaction_name} of type {self.get_transaction_type_display()}'
