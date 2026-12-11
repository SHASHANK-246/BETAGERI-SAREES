from django import forms
from .models import Product


class ProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            "category",
            "name",
            "description",
            "fabric",
            "weave_type",
            "colour",
            "saree_length",
            "blouse_piece",
            "price",
            "stock",
            "cover_image",
        ]

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4}
            ),

            "saree_length": forms.NumberInput(
                attrs={"step": "0.01"}
            ),

            "price": forms.NumberInput(
                attrs={"step": "0.01"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = (
            self.fields["category"].queryset.filter(
                is_active=True
            )
        )   

        self.fields["price"].min_value = 0.01
        self.fields["stock"].min_value = 0
        self.fields["saree_length"].min_value = 0.01