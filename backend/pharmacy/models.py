# pharmacy/models.py  ← FIXED VERSION
# Changes:
#   1. Added 'composition' field — needed for AI recommendation system
#   2. Added more medicine categories
#   3. Added requires_prescription field

from django.db import models


class Medicine(models.Model):
    CATEGORY_CHOICES = [
        ('Pain Relief',    'Pain Relief'),
        ('Antibiotic',     'Antibiotic'),
        ('Vitamins',       'Vitamins'),
        ('Antacid',        'Antacid'),
        ('Antihistamine',  'Antihistamine'),
        ('Antidiabetic',   'Antidiabetic'),
        ('Cardiovascular', 'Cardiovascular'),
        ('Dermatology',    'Dermatology'),
        ('Eye/Ear Drops',  'Eye/Ear Drops'),
        ('Syrup',          'Syrup'),
        ('Other',          'Other'),
    ]

    name        = models.CharField(max_length=100)
    price       = models.FloatField()
    stock       = models.IntegerField(default=0)
    description = models.TextField(blank=True)
    category    = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Other')
    image       = models.ImageField(upload_to='medicines/', null=True, blank=True)

    # KEY FIELD for AI recommendation — stores the active ingredients
    # Example: "Paracetamol 500mg", "Amoxicillin 250mg"
    composition = models.TextField(blank=True, null=True,
                                   help_text="Active ingredients, e.g. 'Paracetamol 500mg'")

    requires_prescription = models.BooleanField(default=False)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'medicines'

    def __str__(self):
        return self.name