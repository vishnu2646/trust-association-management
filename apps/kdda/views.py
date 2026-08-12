from decimal import InvalidOperation
import json

from datetime import datetime, date

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction as db_transaction
from django.db.models import Sum
from django.template.loader import render_to_string
from django.http import JsonResponse
from django.views import View as Djviews
from django.views.generic import TemplateView

from rest_framework.views import APIView, View

from .models import *

# Create your views here.
class TransactionView(TemplateView):
    template_name = "kdda/transactions.html"
    paginate_by = 10  # Load 10 transactions per page

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get all transactions ordered by most recent first
        all_transactions = Transaction.objects.using('kdda_db').select_related(
            'transaction_mode'
        ).prefetch_related('bank_transaction').order_by('-id')

        # Calculate totals
        income_total = Transaction.objects.using('kdda_db').filter(
            transaction_type='income'
        ).aggregate(total=Sum('amount'))['total'] or 0

        expense_total = Transaction.objects.using('kdda_db').filter(
            transaction_type='expense'
        ).aggregate(total=Sum('amount'))['total'] or 0

        context.update({
            "title": "Transaction",
            "transactions": all_transactions,
            "income_total": income_total,
            "expense_total": expense_total,
            "net_balance": income_total - expense_total,
            "transaction_count": all_transactions.count(),
            "total_transactions": all_transactions.count(),
            "paginate_by": self.paginate_by,
        })
        return context

class LoadMoreTransactionsView(View):
    """AJAX endpoint to load more transactions"""
    paginate_by = 10

    def get(self, request, *args, **kwargs):
        try:
            page = int(request.GET.get('page', 2))
            transaction_type = request.GET.get('type', None)

            # Get all transactions
            transactions = Transaction.objects.using('kdda_db').prefetch_related('bank_transaction').order_by('-id')
            print(transactions)
            # Filter by type if provided
            if transaction_type and transaction_type in ['income', 'expense']:
                transactions = transactions.filter(transaction_type=transaction_type)

            # Calculate pagination
            start = (page - 1) * self.paginate_by
            end = start + self.paginate_by
            paginated_transactions = list(transactions[start:end])

            # Check if there are more transactions
            total_count = transactions.count()
            has_more = total_count > end

            # Debug logging
            print(f"Page: {page}, Start: {start}, End: {end}")
            print(f"Total transactions: {total_count}")
            print(f"Paginated count: {len(paginated_transactions)}")
            print(f"Has more: {has_more}")

            # Render transactions using template
            html_content = ""
            for transaction in paginated_transactions:
                html_content += render_to_string('kdda/partials/transaction_row.html', {
                    'transaction': transaction,
                })

            return JsonResponse({
                'html': html_content,
                'has_more': has_more,
                'next_page': page + 1,
                'count': len(paginated_transactions),
            })

        except Exception as e:
            print(f"Error in LoadMoreTransactionsView: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'error': str(e),
                'html': '',
                'has_more': False,
            }, status=500)

class TransactionCreateView(Djviews):
    def get(self, request, transaction_type):
        if transaction_type == 'income':
            return self.income(request, transaction_type)
        elif transaction_type == 'expense':
            return self.expense(request, transaction_type)

    def income(self, request, transaction_type):
        modes = TransactionMode.objects.using('kdda_db').all()
        categoriesList = TransactionCategory.objects.using('kdda_db').filter(transaction_type='income')
        context = {
            "title": "Income",
            "modes": modes,
            'categoriesList': categoriesList,
            'transaction_type': transaction_type
        }
        return render(request, 'kdda/form.html', context)

    def expense(self, request, transaction_type):
        modes = TransactionMode.objects.using('kdda_db').all()
        categoriesList = TransactionCategory.objects.using('kdda_db').filter(transaction_type='expense')
        context = {
            "title": "Expense",
            "modes": modes,
            'categoriesList': categoriesList,
            'transaction_type': transaction_type
        }
        return render(request, 'kdda/form.html', context)

    def post(self, request, transaction_type):
        User = get_user_model()
        user = User.objects.get(username="sysadmin")

        try:
            with db_transaction.atomic(using='kdda_db'):
                # Extract form data
                transaction_ref_no = request.POST.get('transaction_ref_no')
                title = request.POST.get('title')
                amount = request.POST.get('amount')
                transaction_date = request.POST.get('transaction_date')
                transaction_by = request.POST.get('transaction_by')
                details = request.POST.get('details')
                transaction_reason = request.POST.get('transaction_reason')
                transaction_mode_id = request.POST.get('transaction_mode')
                bank_name = request.POST.get('bank_name')
                bank_transaction_id = request.POST.get('bank_transaction_id')
                bank_transaction_date = request.POST.get('bank_transaction_date')

                # Get transaction mode
                transaction_mode = TransactionMode.objects.using('kdda_db').get(id=transaction_mode_id)

                # Create Transaction
                trans = Transaction.objects.using('kdda_db').create(
                    transaction_ref_no=transaction_ref_no,
                    title=title,
                    amount=amount,
                    transaction_date=transaction_date,
                    transaction_by=transaction_by,
                    details=details,
                    transaction_reason=transaction_reason,
                    transaction_mode=transaction_mode,
                    transaction_type=transaction_type,
                    user_id = user.id
                )

                # Create BankTransaction if mode is not Cash
                if transaction_mode.mode != 'Cash':
                    BankTransaction.objects.using('kdda_db').create(
                        transaction=trans,
                        bank_name=bank_name,
                        bank_transaction_id=bank_transaction_id,
                        bank_transaction_date=bank_transaction_date,
                    )

                messages.success(request, f'{transaction_type.capitalize()} transaction created successfully!')
                return redirect('kdda:association-transaction')

        except Exception as e:
            messages.error(request, f'Error creating transaction: {str(e)}')
            return redirect('kdda:association-transaction-add', transaction_type=transaction_type)

class TransactionUpdateView(Djviews):
    def get(self, request, transaction_id):
        """Show edit form"""
        transaction = get_object_or_404(
            Transaction.objects.using('kdda_db').select_related(
                'transaction_mode', 'bank_transaction'
            ),
            id=transaction_id
        )
        modes = TransactionMode.objects.using('kdda_db').all()
        categoriesList = TransactionCategory.objects.using('kdda_db').filter(
            transaction_type=transaction.transaction_type
        )

        context = {
            'transaction': transaction,
            'modes': modes,
            'categoriesList': categoriesList,
            'title': transaction.get_transaction_type_display(),
            'is_edit': True,
        }
        return render(request, 'kdda/form.html', context)

    def post(self, request, transaction_id):
        """Update transaction"""
        try:
            transaction = Transaction.objects.using('kdda_db').select_related(
                'bank_transaction'
            ).get(id=transaction_id)

            with db_transaction.atomic(using='kdda_db'):
                # Update transaction fields
                transaction.transaction_ref_no = request.POST.get('transaction_ref_no')
                transaction.title = request.POST.get('title')
                transaction.amount = request.POST.get('amount')
                transaction.transaction_date = request.POST.get('transaction_date')
                transaction.transaction_by = request.POST.get('transaction_by')
                transaction.details = request.POST.get('details')
                transaction.transaction_reason = request.POST.get('transaction_reason')

                transaction_mode_id = request.POST.get('transaction_mode')
                transaction.transaction_mode = TransactionMode.objects.using('kdda_db').get(
                    id=transaction_mode_id
                )
                transaction.save(using='kdda_db')

                # Handle bank transaction
                bank_name = request.POST.get('bank_name')
                transaction_mode = transaction.transaction_mode

                if transaction_mode.mode != 'Cash':
                    # Create or update bank transaction
                    bank_trans, created = BankTransaction.objects.using('kdda_db').get_or_create(
                        transaction=transaction
                    )
                    bank_trans.bank_name = bank_name
                    bank_trans.bank_transaction_id = request.POST.get('bank_transaction_id')
                    bank_trans.bank_transaction_date = request.POST.get('bank_transaction_date')
                    bank_trans.save(using='kdda_db')
                else:
                    # Delete bank transaction if switching to Cash
                    if hasattr(transaction, 'bank_transaction'):
                        transaction.bank_transaction.delete()

                messages.success(request, 'Transaction updated successfully!')
                return redirect('kdda:association-transaction')

        except Exception as e:
            messages.error(request, f'Error updating transaction: {str(e)}')
            return redirect('kdda:association-transaction', transaction_id=transaction_id)

class TransactionDeleteView(View):
    def get(self, request, transaction_id, *args, **kwargs):
        """Delete transaction"""
        try:
            transaction = get_object_or_404(
                Transaction.objects.using("kdda_db"),
                id=transaction_id
            )

            transaction.delete(using="kdda_db")

            messages.success(request, 'Transaction deleted successfully!')
            return redirect('kdda:association-transaction')

        except Transaction.DoesNotExist as e:
            messages.error(request, f'Error deleting transaction: {str(e)}')
            return redirect('kdda:association-transaction')

class ReportView(TemplateView):
    template_name = "kdda/reports.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["title"] = "Reports"

        start_year = datetime.now().year

        opening = OpeningInformation.objects.using("kdda_db").get(
            financial_year=f"May {start_year} - Apr {start_year + 1}"
        )

        context["opening"] = opening

        # Total income
        income_list_total = (
            Transaction.objects.using("kdda_db")
            .filter(transaction_type="income")
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        # Opening balances + current incomes total
        total_income = (
            income_list_total
            + opening.starting_balance_inHand
            + opening.starting_bank_balance
        )

        income_by_title = (
            Transaction.objects
            .using("kdda_db")
            .filter(transaction_type="income")
            .values("title")
            .annotate(total_amount=Sum("amount"))
            .order_by("-total_amount")
        )

        # Expense Calculations
        expense_list_total = (
            Transaction.objects.using("kdda_db")
            .filter(transaction_type="expense")
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        cash_in_hand_expense = total_income - (expense_list_total + opening.closing_balance)

        expense_by_title = (
            Transaction.objects
            .using("kdda_db")
            .filter(transaction_type="expense")
            .values("title")
            .annotate(total_amount=Sum("amount"))
            .order_by("-total_amount")
        )

        context["total_income"] = total_income
        context['income_list_total'] = income_list_total
        context['income_by_title'] = income_by_title

        context['cash_in_hand_expense'] = cash_in_hand_expense
        context['expense_list_total'] = expense_list_total
        context['expense_by_total'] = expense_by_title

        return context

class DashbaordView(TemplateView):
    template_name = 'kdda/dashbaord.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        current_date = date.today()

        start_year = (
            current_date.year
            if current_date.month >= 5
            else current_date.year - 1
        )

        opening = OpeningInformation.objects.using("kdda_db").filter(
            financial_year=f"May {start_year} - Apr {start_year + 1}"
        ).first()

        transactions = Transaction.objects.using('kdda_db').select_related(
                    'transaction_mode'
                ).prefetch_related('bank_transaction').order_by('-id')[:3]

        context["title"] = "Dashboard"
        bank_balance = opening.starting_bank_balance
        hand_balance = opening.starting_balance_inHand
        bank_balance_exp = opening.closing_balance

        context['starting_bank_balance_whole'] = int(bank_balance)
        context['starting_bank_balance_decimal'] = f"{bank_balance:.2f}".split(".")[1]

        context['starting_balance_inHand_whole'] = int(hand_balance)
        context['starting_balance_inHand_decimal'] = f"{hand_balance:.2f}".split(".")[1]

        context['bank_balance_exp_whole'] = int(bank_balance_exp)
        context['bank_balance_exp_decimal'] = f"{bank_balance_exp:.2f}".split(".")[1]

        percentage = calculate_percentage(opening.starting_bank_balance, opening.closing_balance)
        context['percentage'] = percentage

        context["opening"] = opening
        context['transactions'] = transactions

        return context

class CategoriesView(TemplateView):
    template_name = "kdda/categories.html"

    # ---------- read ----------

    def get_categories(self, cat_type):
        return TransactionCategory.objects.using("kdda_db").filter(
            transaction_type=cat_type
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Categories"
        context["income_categories"] = self.get_categories(TransactionCategory.INCOME)
        context["expense_categories"] = self.get_categories(TransactionCategory.EXPENSE)
        return context

    def get(self, request, *args, **kwargs):
        query = request.GET.get("q", "").strip()
        context = self.get_context_data(search_query=query)
        if query:
            context["income_categories"] = context["income_categories"].filter(
                transaction_name__icontains=query
            )
            context["expense_categories"] = context["expense_categories"].filter(
                transaction_name__icontains=query
            )
        return self.render_to_response(context)

    # ---------- write ----------

    def post(self, request, *args, **kwargs):
        handlers = {
            "create": self._create_category,
            "update": self._update_category,
            "delete": self._delete_category,
        }
        handler = handlers.get(request.POST.get("action"))

        if handler is None:
            messages.error(request, "Invalid action requested.")
            return redirect("association-categories")

        return handler(request)

    def _validated_payload(self, request):
        """Shared validation for create/update so it isn't written twice."""
        transaction_name = (request.POST.get("transaction_name") or "").strip()
        transaction_type = request.POST.get("transaction_type")
        valid_types = dict(TransactionCategory.TRANSACTION_CHOICES)

        if not transaction_name:
            return None, "Category name is required."
        if transaction_type not in valid_types:
            return None, "Invalid category type."

        return {
            "transaction_name": transaction_name,
            "transaction_type": transaction_type,
        }, None

    def _create_category(self, request):
        payload, error = self._validated_payload(request)
        if error:
            messages.error(request, error)
            return redirect("kdda:association-categories")

        TransactionCategory.objects.using("kdda_db").create(**payload)
        messages.success(request, "Category created successfully.")
        return redirect("kdda:association-categories")

    def _update_category(self, request):
        category_id = request.POST.get("category_id")
        payload, error = self._validated_payload(request)
        if error:
            messages.error(request, error)
            return redirect("kdda:association-categories")

        updated = (
            TransactionCategory.objects.using("kdda_db")
            .filter(pk=category_id)
            .update(**payload)
        )
        if updated:
            messages.success(request, "Category updated successfully.")
        else:
            messages.error(request, "Category not found.")
        return redirect("kdda:association-categories")

    def _delete_category(self, request):
        category_id = request.POST.get("category_id")
        deleted, _ = (
            TransactionCategory.objects.using("kdda_db")
            .filter(pk=category_id)
            .delete()
        )
        if deleted:
            messages.success(request, "Category deleted successfully.")
        else:
            messages.error(request, "Category not found.")
        return redirect("kdda:association-categories")

class OpeningView(TemplateView):
    template_name = "kdda/opening.html"

    def get(self, request, opening_id=None, *args, **kwargs):
        context = {}

        if opening_id:
            opening = get_object_or_404(
                OpeningInformation.objects.using("kdda_db"),
                id=opening_id
            )

            context["opening"] = opening
            context["is_edit"] = True

        return self.render_to_response(context)

    def post(self, request, opening_id=None, *args, **kwargs):

        financial_year = request.POST.get(
            "financial_year", ""
        ).strip()

        cash_at_bank_exp = request.POST.get(
            "cash_at_bank_exp", "0"
        ).strip()

        cash_in_hand = request.POST.get(
            "cash_in_hand", "0"
        ).strip()

        cash_at_bank = request.POST.get(
            "cash_at_bank", "0"
        ).strip()

        if not financial_year:
            messages.error(
                request,
                "Financial year is required!"
            )

            if opening_id:
                return redirect(
                    "kdda:association-opening-update",
                    opening_id=opening_id
                )

            return redirect(
                "kdda:association-opening"
            )

        try:
            closing_balance = Decimal(
                cash_at_bank_exp or "0"
            )

            starting_balance_inHand = Decimal(
                cash_in_hand or "0"
            )

            starting_bank_balance = Decimal(
                cash_at_bank or "0"
            )

        except InvalidOperation:
            messages.error(
                request,
                "Invalid amount entered."
            )

            if opening_id:
                return redirect(
                    "kdda:association-opening-update",
                    opening_id=opening_id
                )

            return redirect(
                "kdda:association-opening"
            )

        try:
            with db_transaction.atomic(using="kdda_db"):

                if opening_id:
                    # UPDATE
                    opening = get_object_or_404(
                        OpeningInformation.objects.using("kdda_db"),
                        id=opening_id
                    )

                    opening.financial_year = financial_year
                    opening.closing_balance = closing_balance
                    opening.starting_balance_inHand = (
                        starting_balance_inHand
                    )
                    opening.starting_bank_balance = (
                        starting_bank_balance
                    )

                    opening.save(using="kdda_db")

                    message = (
                        "Opening information updated successfully!"
                    )

                else:
                    # CREATE
                    OpeningInformation.objects.using(
                        "kdda_db"
                    ).create(
                        financial_year=financial_year,
                        closing_balance=closing_balance,
                        starting_balance_inHand=(
                            starting_balance_inHand
                        ),
                        starting_bank_balance=(
                            starting_bank_balance
                        ),
                    )

                    message = (
                        "Opening information created successfully!"
                    )

            messages.success(request, message)

            return redirect(
                "kdda:association-dashboard"
            )

        except Exception as e:
            messages.error(
                request,
                f"Error saving opening information: {str(e)}"
            )

            if opening_id:
                return redirect(
                    "kdda:association-opening-update",
                    opening_id=opening_id
                )

            return redirect(
                "kdda:association-opening"
            )

def calculate_percentage(price1, price2):
    starting = price1
    closing = price2

    if starting:
        percentage_change = (
            (closing - starting) / closing
        ) * Decimal("100")
    else:
        percentage_change = Decimal("0")

    return percentage_change
