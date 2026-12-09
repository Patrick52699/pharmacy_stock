from django.contrib import admin
from .models import Medicine, StockMovement, Supplier


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'category',
        'quantity',
        'buying_price',
        'selling_price',
        'expiry_date',
        'supplier'
    )

    search_fields = ('name', 'category')

    list_filter = ('category', 'expiry_date')

    readonly_fields = ('quantity',)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'telephone', 'email')
    search_fields = ('name', 'email')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'medicine', 'movement_type', 'quantity', 'note')
    list_filter = ('movement_type', 'created_at')
    search_fields = ('medicine__name', 'note')
    readonly_fields = ('medicine', 'movement_type', 'quantity', 'note', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
