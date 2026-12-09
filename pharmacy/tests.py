from django.test import TestCase
from django.urls import reverse

from .models import Medicine, StockMovement, Supplier


class SupplierViewsTests(TestCase):
    def test_homepage_shows_inventory_snapshot(self):
        response = self.client.get(reverse('index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Inventory snapshot')
        self.assertEqual(response.context['supplier_count'], 0)
        self.assertEqual(response.context['total_medicines'], 0)
        self.assertEqual(response.context['total_stock'], 0)

    def test_supplier_list_displays_suppliers(self):
        Supplier.objects.create(
            name='North Pharmacy Supplies',
            telephone='12345',
            email='supplier@example.com',
            address='Main Street',
        )

        response = self.client.get(reverse('supplier_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'North Pharmacy Supplies')

    def test_add_supplier_redirects_to_supplier_list(self):
        response = self.client.post(
            reverse('add_supplier'),
            {
                'name': 'New Supplier',
                'telephone': '12345',
                'email': 'new@example.com',
                'address': 'Main Street',
            },
            follow=True,
        )

        self.assertRedirects(response, reverse('supplier_list'))
        self.assertContains(response, 'Supplier added successfully.')
        self.assertTrue(Supplier.objects.filter(name='New Supplier').exists())


class MedicineStockWorkflowTests(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(
            name='Test Supplier',
            telephone='12345',
            email='test@example.com',
            address='Main Street',
        )

    def create_medicine(self, quantity=5):
        return Medicine.objects.create(
            name='Test Medicine',
            category='General',
            quantity=quantity,
            buying_price='2.00',
            selling_price='3.50',
            expiry_date='2030-01-01',
            supplier=self.supplier,
        )

    def test_dashboard_shows_inventory_metrics(self):
        self.create_medicine(quantity=4)

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_medicines'], 1)
        self.assertEqual(response.context['total_stock'], 4)
        self.assertEqual(response.context['low_stock'], 1)

    def test_add_medicine_records_opening_stock(self):
        response = self.client.post(
            reverse('medicine_add'),
            {
                'name': 'New Medicine',
                'category': 'General',
                'buying_price': '1.25',
                'selling_price': '2.50',
                'expiry_date': '2030-01-01',
                'supplier': self.supplier.pk,
                'initial_quantity': 7,
            },
        )

        self.assertRedirects(response, reverse('medicine_list'))
        medicine = Medicine.objects.get(name='New Medicine')
        self.assertEqual(medicine.quantity, 7)
        self.assertTrue(StockMovement.objects.filter(
            medicine=medicine,
            movement_type=StockMovement.STOCK_IN,
            quantity=7,
            note='Opening stock',
        ).exists())

    def test_add_medicine_prompts_for_supplier_when_none_exist(self):
        self.supplier.delete()

        response = self.client.get(reverse('medicine_add'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Add a supplier before creating a medicine record.')

    def test_stock_in_and_out_update_quantity_and_history(self):
        medicine = self.create_medicine(quantity=5)

        stock_in_response = self.client.post(
            reverse('stock_in'),
            {'medicine': medicine.pk, 'quantity': 3, 'note': 'Delivery'},
        )
        self.assertRedirects(stock_in_response, reverse('stock_history'))
        medicine.refresh_from_db()
        self.assertEqual(medicine.quantity, 8)

        stock_out_response = self.client.post(
            reverse('stock_out'),
            {'medicine': medicine.pk, 'quantity': 2, 'note': 'Dispensed'},
        )
        self.assertRedirects(stock_out_response, reverse('stock_history'))
        medicine.refresh_from_db()
        self.assertEqual(medicine.quantity, 6)
        self.assertEqual(
            list(medicine.stock_movements.order_by('movement_type').values_list(
                'movement_type',
                'quantity',
            )),
            [(StockMovement.STOCK_IN, 3), (StockMovement.STOCK_OUT, 2)],
        )
        history_response = self.client.get(reverse('stock_history'))
        self.assertContains(history_response, 'Delivery')
        self.assertContains(history_response, 'Dispensed')

    def test_stock_out_cannot_reduce_quantity_below_zero(self):
        medicine = self.create_medicine(quantity=5)

        response = self.client.post(
            reverse('stock_out'),
            {'medicine': medicine.pk, 'quantity': 6, 'note': 'Too many'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Only 5 units are currently in stock.')
        medicine.refresh_from_db()
        self.assertEqual(medicine.quantity, 5)
        self.assertFalse(medicine.stock_movements.exists())
