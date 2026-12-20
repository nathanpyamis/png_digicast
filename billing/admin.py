from django.contrib import admin

from .models import Invoice, InvoiceLine, Quotation, QuotationLine


class QuotationLineInline(admin.TabularInline):
    model = QuotationLine
    extra = 0


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 0


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ["number", "date", "company_name", "project_vessel", "status"]
    list_filter = ["status", "date"]
    search_fields = ["number", "company_name", "project_vessel"]
    inlines = [QuotationLineInline]


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["number", "date", "due_date", "company_name", "status"]
    list_filter = ["status", "date"]
    search_fields = ["number", "company_name", "project_vessel"]
    inlines = [InvoiceLineInline]
