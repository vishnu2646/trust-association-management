from django.contrib import admin
from .models import Transaction, TransactionMode, TransactionCategory

# Register your models here.

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'transaction_ref_no',
        'transaction_type',
        'amount',
        'transaction_date',
        'transaction_mode',
        'description',
        'title',
        'transaction_by',
        'details',
        'bank_transaction',
    )

    list_display_links = ["title"]

    search_fields = (
        'transaction_ref_no',
        'transaction_type',
        'amount',
        'transaction_date',
        'transaction_mode',
        'description',
        'title',
        'transaction_by',
        'details',
    )

    ordering = ["-transaction_date", "-transaction_ref_no"]

    date_hierarchy = "transaction_date"

    readonly_fields = ("created_at",)

    list_per_page = 25

    fieldsets = (
        (
            "Transaction Details",
            {
                "fields": (
                    "transaction_ref_no",
                    "title",
                    "transaction_mode",
                    "amount",
                    "transaction_date",
                    "description",
                    'transaction_by'
                )
            },
        ),
        (
            "System Information",
            {
                "fields": ("created_at",),
            },
        ),
    )

@admin.register(TransactionMode)
class TransactionModeAdmin(admin.ModelAdmin):
    list_display = ['mode']
    list_display_links = ["mode"]
    search_fields = ['mode']
    ordering = ["-mode"]
    list_per_page = 25

@admin.register(TransactionCategory)
class TransactionCategoryAdmin(admin.ModelAdmin):
    list_display = ['transaction_type', 'transaction_name']
    list_display_links = ['transaction_type', "transaction_name"]
    search_fields = ['transaction_type', 'transaction_name']
    list_per_page = 25
