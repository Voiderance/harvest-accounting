import django.db.models.deletion
import django.db.models.functions.text
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Crop',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, unique=True, verbose_name='Название культуры')),
            ],
            options={
                'ordering': ['name', 'pk'],
                'constraints': [models.CheckConstraint(condition=models.Q(models.Q(('name', ''), _negated=True), ('name', django.db.models.functions.text.Trim('name'))), name='harvest_crop_name_not_blank')],
            },
        ),
        migrations.CreateModel(
            name='StorageLocation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, unique=True, verbose_name='Место хранения')),
                ('note', models.TextField(blank=True, default='', max_length=800, verbose_name='Примечание')),
            ],
            options={
                'ordering': ['name', 'pk'],
                'constraints': [models.CheckConstraint(condition=models.Q(models.Q(('name', ''), _negated=True), ('name', django.db.models.functions.text.Trim('name'))), name='harvest_storage_name_not_blank')],
            },
        ),
        migrations.CreateModel(
            name='HarvestBatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('harvest_date', models.DateField(db_index=True, verbose_name='Дата сбора')),
                ('initial_quantity', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Собрано, кг')),
                ('unit_cost', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Учётная стоимость, руб./кг')),
                ('crop', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='batches', to='harvest.crop')),
                ('storage', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='batches', to='harvest.storagelocation')),
            ],
            options={
                'ordering': ['-harvest_date', '-pk'],
            },
        ),
        migrations.CreateModel(
            name='Movement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('operation_type', models.CharField(choices=[('sale', 'Продажа'), ('loss', 'Потеря')], max_length=4, verbose_name='Вид операции')),
                ('quantity', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Масса, кг')),
                ('operation_date', models.DateField(verbose_name='Дата операции')),
                ('loss_reason', models.CharField(blank=True, choices=[('spoilage', 'Порча'), ('damage', 'Повреждение'), ('other', 'Другая причина')], max_length=8, null=True, verbose_name='Причина потери')),
                ('comment', models.TextField(blank=True, default='', max_length=800, verbose_name='Комментарий')),
                ('batch', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='movements', to='harvest.harvestbatch')),
            ],
            options={
                'ordering': ['-operation_date', '-pk'],
                'constraints': [models.CheckConstraint(condition=models.Q(('quantity__gt', 0), ('quantity__lte', Decimal('9999999999.99'))), name='harvest_movement_mass_in_range'), models.CheckConstraint(condition=models.Q(models.Q(('loss_reason__isnull', True), ('operation_type', 'sale')), models.Q(('loss_reason__in', ['spoilage', 'damage', 'other']), ('loss_reason__isnull', False), ('operation_type', 'loss')), _connector='OR'), name='harvest_movement_kind_reason_match')],
            },
        ),
        migrations.AddConstraint(
            model_name='harvestbatch',
            constraint=models.CheckConstraint(condition=models.Q(('initial_quantity__gt', 0), ('initial_quantity__lte', Decimal('9999999999.99'))), name='harvest_batch_mass_in_range'),
        ),
        migrations.AddConstraint(
            model_name='harvestbatch',
            constraint=models.CheckConstraint(condition=models.Q(('unit_cost__gte', 0), ('unit_cost__lte', Decimal('9999999999.99'))), name='harvest_batch_cost_in_range'),
        ),
    ]
