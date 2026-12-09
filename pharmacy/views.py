from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import redirect, render
from django.shortcuts import get_object_or_404

from .forms import MedicineForm, MedicineUpdateForm, StockMovementForm
from .models import Medicine, StockMovement, Supplier

LOW_STOCK_THRESHOLD = 10

def index(request):
    return render(request, 'index.html', {
        'supplier_count': Supplier.objects.count(),
        'total_medicines': Medicine.objects.count(),
        'total_stock': Medicine.objects.aggregate(total=Sum('quantity'))['total'] or 0,
    })

def dashboard(request):
    low_stock_medicines = Medicine.objects.filter(
        quantity__lte=LOW_STOCK_THRESHOLD,
    ).select_related('supplier').order_by('quantity', 'name')[:5]
    context = {
        'total_medicines': Medicine.objects.count(),
        'total_suppliers': Supplier.objects.count(),
        'total_stock': Medicine.objects.aggregate(total=Sum('quantity'))['total'] or 0,
        'low_stock': Medicine.objects.filter(quantity__lte=LOW_STOCK_THRESHOLD).count(),
        'low_stock_medicines': low_stock_medicines,
        'recent_movements': StockMovement.objects.select_related(
            'medicine',
        ).order_by('-created_at', '-pk')[:8],
        'low_stock_threshold': LOW_STOCK_THRESHOLD,
    }
    return render(request, 'dashboard.html', context)

def medicine_list(request):
    medicines = Medicine.objects.select_related('supplier').order_by('name')
    return render(request, 'medicine/medicine_list.html', {
        'medicines': medicines,
        'low_stock_threshold': LOW_STOCK_THRESHOLD,
    })

def add_medicine(request):
    data = request.POST if request.method == 'POST' else None
    form = MedicineForm(data)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            medicine = form.save(commit=False)
            medicine.quantity = form.cleaned_data['initial_quantity']
            medicine.save()
            if medicine.quantity:
                StockMovement.objects.create(
                    medicine=medicine,
                    movement_type=StockMovement.STOCK_IN,
                    quantity=medicine.quantity,
                    note='Opening stock',
                )
        if medicine.quantity:
            messages.success(request, f'{medicine.name} was added with opening stock.')
        else:
            messages.success(request, f'{medicine.name} was added.')
        return redirect('medicine_list')

    return render(request, 'medicine/medicine_form.html', {
        'form': form,
        'page_title': 'Add medicine',
        'submit_label': 'Save medicine',
        'has_suppliers': Supplier.objects.exists(),
    })

def edit_medicine(request, pk):
    medicine = get_object_or_404(Medicine, pk=pk)
    data = request.POST if request.method == 'POST' else None
    form = MedicineUpdateForm(data, instance=medicine)
    if request.method == 'POST' and form.is_valid():
        updated_medicine = form.save()
        messages.success(request, f'{updated_medicine.name} was updated.')
        return redirect('medicine_list')

    return render(request, 'medicine/medicine_form.html', {
        'form': form,
        'page_title': f'Edit {medicine.name}',
        'submit_label': 'Save changes',
        'has_suppliers': Supplier.objects.exists(),
    })

def _record_stock_movement(request, movement_type):
    data = request.POST if request.method == 'POST' else None
    form = StockMovementForm(data)
    if request.method == 'POST' and form.is_valid():
        quantity = form.cleaned_data['quantity']
        with transaction.atomic():
            medicine = Medicine.objects.select_for_update().get(
                pk=form.cleaned_data['medicine'].pk,
            )
            if movement_type == StockMovement.STOCK_OUT and quantity > medicine.quantity:
                form.add_error(
                    'quantity',
                    f'Only {medicine.quantity} units are currently in stock.',
                )
            else:
                if movement_type == StockMovement.STOCK_IN:
                    medicine.quantity += quantity
                else:
                    medicine.quantity -= quantity
                medicine.save(update_fields=['quantity'])
                StockMovement.objects.create(
                    medicine=medicine,
                    movement_type=movement_type,
                    quantity=quantity,
                    note=form.cleaned_data['note'],
                )
                movement_name = 'Stock in' if movement_type == StockMovement.STOCK_IN else 'Stock out'
                messages.success(
                    request,
                    f'{movement_name} recorded for {medicine.name}.',
                )
                return redirect('stock_history')

    page_title = 'Stock in' if movement_type == StockMovement.STOCK_IN else 'Stock out'
    return render(request, 'stock/movement_form.html', {
        'form': form,
        'page_title': page_title,
        'movement_type': movement_type,
        'has_medicines': Medicine.objects.exists(),
    })

def stock_in(request):
    return _record_stock_movement(request, StockMovement.STOCK_IN)

def stock_out(request):
    return _record_stock_movement(request, StockMovement.STOCK_OUT)

def stock_history(request):
    movements = StockMovement.objects.select_related(
        'medicine',
    ).order_by('-created_at', '-pk')
    return render(request, 'stock/stock_history.html', {'movements': movements})

def supplier_list(request):
    suppliers = Supplier.objects.order_by('name')
    return render(request, 'supplier/supplier_list.html', {'suppliers': suppliers})

def add_supplier(request):
    if request.method == 'POST':
        Supplier.objects.create(
            name=request.POST.get('name'),
            telephone=request.POST.get('telephone'),
            email=request.POST.get('email'),
            address=request.POST.get('address')
        )

        messages.success(request, 'Supplier added successfully.')
        return redirect('supplier_list')

    return render(request, 'supplier/add_supplier.html')


# Create your views here.
