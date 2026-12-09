
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Supplier(models.Model):
    name = models.CharField(max_length=100)
    telephone = models.CharField(max_length=20)
    email = models.EmailField()
    address = models.CharField(max_length=200)

    def __str__(self):
        return self.name


class Medicine(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField(default=0)
    buying_price = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    expiry_date = models.DateField()

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE
    )

    def __str__(self):
        return self.name


class StockMovement(models.Model):
    STOCK_IN = 'IN'
    STOCK_OUT = 'OUT'
    MOVEMENT_TYPES = [
        (STOCK_IN, 'Stock in'),
        (STOCK_OUT, 'Stock out'),
    ]

    medicine = models.ForeignKey(
        Medicine,
        on_delete=models.PROTECT,
        related_name='stock_movements',
    )
    movement_type = models.CharField(max_length=3, choices=MOVEMENT_TYPES)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at', '-pk')
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name='stock_movement_quantity_gt_zero',
            ),
        ]

    def __str__(self):
        return f'{self.get_movement_type_display()}: {self.quantity} x {self.medicine}'
