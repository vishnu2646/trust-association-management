from django.urls import path
from . import views as KDDAViews

app_name = "kdda"

urlpatterns = [
    path('association/dashboard', KDDAViews.DashbaordView.as_view(), name="association-dashboard"),
    path('association/transactions', KDDAViews.TransactionView.as_view(), name="association-transaction"),
    path('api/load-more-transactions/', KDDAViews.LoadMoreTransactionsView.as_view(), name='load-more-transactions'),
    path('association/transactions/<str:transaction_type>/add', KDDAViews.TransactionCreateView.as_view(), name="association-transaction-add"),
    path('association/<int:transaction_id>/delete', KDDAViews.TransactionDeleteView.as_view(), name="association-transaction-delete"),
    path('association/<int:transaction_id>/update', KDDAViews.TransactionUpdateView.as_view(), name="association-transaction-update"),
    path('association/categories', KDDAViews.CategoriesView.as_view(), name="association-categories"),
    path('association/reports', KDDAViews.ReportView.as_view(), name="association-report"),
    path('association/opening', KDDAViews.OpeningView.as_view(), name="association-opening"),
    path("association/opening/<int:opening_id>/update/", KDDAViews.OpeningView.as_view(), name="association-opening-update"),
]
