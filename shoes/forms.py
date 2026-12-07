from django.forms import ModelForm
from shoes.models import Shoe, ShoeImage, ShoeBrand, AccountConfig
from django import forms
from django.forms.models import modelformset_factory
from django.forms import inlineformset_factory
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.core.files.images import get_image_dimensions
from PIL import Image


# Unused class.
class SearchForm(ModelForm):
     class Meta:
         model = Shoe
         fields = ['season', 'color', 'size', 'model', 'style', 'toe', 'slingback', 'platform', 'superior', 'favourite']

class ShoeAdminForm(ModelForm):


    class Meta:
         model = Shoe
         fields = '__all__'
         widgets = {'user': forms.CheckboxSelectMultiple(),'cart_user': forms.CheckboxSelectMultiple(),'favourite_user': forms.CheckboxSelectMultiple(),'urgent_user': forms.CheckboxSelectMultiple(),'ordered_user': forms.CheckboxSelectMultiple(),'delivered_user': forms.CheckboxSelectMultiple(),'terminated_user': forms.CheckboxSelectMultiple(),'info':  forms.Textarea(attrs={"rows": 2, "cols": 80}),'url':  forms.Textarea(attrs={"rows": 2, "cols": 80}),}

class ShoeForm(ModelForm):

    class Meta:
         model = Shoe
         exclude = ['user', 'available', 'cart_user', 'favourite_user', 'urgent_user', 'ordered_user', 'delivered_user', 'terminated_user']
         widgets = {'info': forms.Textarea(attrs={"rows": 2, "cols": 80}),}
         

class ShoeAdminSearchForm(ModelForm):
    FILTER_SEAS_CHOICES = (('', '---------'), ("AW", "AW"), ("SS", "SS"), ("All Seasons", "All Seasons"),)
    season = forms.ChoiceField(choices=FILTER_SEAS_CHOICES, required=False)
    id = forms.CharField(widget=forms.TextInput(attrs={'placeholder': 'codes eg: 15 21 140'}), required=False)
    plateauFilter = forms.BooleanField(required=False, label="plateauFilter")
    class Meta:
         model = Shoe
         fields = '__all__'
         widgets = {'user': forms.CheckboxSelectMultiple(),'cart_user': forms.CheckboxSelectMultiple(),'favourite_user': forms.CheckboxSelectMultiple(),'urgent_user': forms.CheckboxSelectMultiple(),'ordered_user': forms.CheckboxSelectMultiple(),'delivered_user': forms.CheckboxSelectMultiple(),'terminated_user': forms.CheckboxSelectMultiple(),'info':  forms.Textarea(attrs={"rows": 2, "cols": 80}),}

class ShoeSearchForm(ModelForm):
    FILTER_SEAS_CHOICES = (('', '---------'), ("AW", "AW"), ("SS", "SS"), ("All Seasons", "All Seasons"),)
    season = forms.ChoiceField(choices=FILTER_SEAS_CHOICES, required=False)
    id = forms.CharField(widget=forms.TextInput(attrs={'placeholder': 'codes eg: 15 21 140'}), required=False)
    plateauFilter = forms.BooleanField(required=False, label="plateauFilter")
    class Meta:
         model = Shoe
         exclude = ['user', 'available', 'cart_user', 'favourite_user', 'urgent_user', 'ordered_user', 'delivered_user', 'terminated_user']
         widgets = {'info': forms.Textarea(attrs={"rows": 2, "cols": 80}),}
         

class ImageParseForm(forms.ModelForm):
    class Meta:
        model = ShoeImage
        fields = ['image']
        widgets = {'image': forms.ClearableFileInput(attrs={"accept": "image/png"})}
    def clean_image(self):
        picture = self.cleaned_data.get("image")
        if not picture:
            raise forms.ValidationError("no picture")
        else:
            im = Image.open(picture)
            if im.format != "PNG":
                raise ValidationError("format not supported")
            w, h = get_image_dimensions(picture)
            if w != h:
                raise forms.ValidationError("this is not a squared image")
            if picture.size > 8*1024*1024:
                raise ValidationError("Image file too large ( > 8mb )")
        return picture

ShoeImageFormSet = modelformset_factory(ShoeImage, form=ImageParseForm, extra=3)
ShoeImageInlineFormset = inlineformset_factory(Shoe, ShoeImage, form=ImageParseForm,)

class ShoeOrderForm(forms.Form):
    order = forms.ChoiceField(choices=(('', '---------'), ('-pk', 'ID'), ('-year', 'Newer'),('year', 'Older'), ('-heel_height', 'High Heel'), ('heel_height', 'Low Heel'), ('comfort', 'Comfort'), ('ordered', 'Common')), required=False)

class ShoeBrandForm(ModelForm):
    class Meta:
         model = ShoeBrand
         fields = '__all__'

class BrandForm(forms.Form):
    brand = forms.ModelChoiceField(queryset = ShoeBrand.objects.all(), widget=forms.RadioSelect )
    
class CartAddForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['id']
    cart = forms.BooleanField(required=False)

class FavouriteAddForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['id']
    favourite = forms.BooleanField(required=False)

class UrgentAddForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['id']
    urgent = forms.BooleanField(required=False)

from django.db.models import Exists, OuterRef

class ShoeCartsForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['cart_user', 'urgent_user', 'ordered_user', 'delivered_user', 'terminated_user', 'id']
        widgets = {'id': forms.HiddenInput(),'cart_user': forms.CheckboxSelectMultiple(),'urgent_user': forms.CheckboxSelectMultiple(),}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cart_user'].queryset = self.fields['cart_user'].queryset.annotate(selected=Exists(self.instance.cart_user.filter(pk=OuterRef('pk')))).order_by('-selected')
        self.fields['urgent_user'].queryset = self.fields['urgent_user'].queryset.annotate(selected=Exists(self.instance.urgent_user.filter(pk=OuterRef('pk')))).order_by('-selected')
        self.fields['ordered_user'].queryset = self.fields['ordered_user'].queryset.annotate(selected=Exists(self.instance.ordered_user.filter(pk=OuterRef('pk')))).order_by('-selected')
        self.fields['delivered_user'].queryset = self.fields['delivered_user'].queryset.annotate(selected=Exists(self.instance.delivered_user.filter(pk=OuterRef('pk')))).order_by('-selected')

    def clean(self):
        cleaned_data = super().clean()
        delivered_users = cleaned_data.get("delivered_user")  # fill the field name
        ordered_users = cleaned_data.get("ordered_user")  # fill the field name
        cart_users = cleaned_data.get("cart_user")  # fill the field name
        urgent_users = cleaned_data.get("urgent_user")  # fill the field name
        
        errors = []
        valid_user_pks = []
        for user in delivered_users:
            if user not in ordered_users:
                errors.append(
                    ValidationError('User %(name)s is not in list of users who made order',
                                    params={'name': user.username}),
                ) 
            else:
                valid_user_pks.append(user.pk)  
        
        if errors:
       
            self.data = self.data.copy()
            self.fields['delivered_user'].value = User.objects.none()
    
           # self.fields['delivered_user'].queryset = User.objects.all()
            
        
        for user in urgent_users:
            if user not in cart_users:
                errors.append(
                    ValidationError('User %(name)s is not in list of users in the cart',
                                    params={'name': user.username}),
                ) 
        if errors:
            raise ValidationError(errors)

class ShoeFavouriteForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['favourite_user', 'id']
        widgets = {'id': forms.HiddenInput(),'favourite_user': forms.CheckboxSelectMultiple(),}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['favourite_user'].queryset = self.fields['favourite_user'].queryset.annotate(selected=Exists(self.instance.favourite_user.filter(pk=OuterRef('pk')))).order_by('-selected')

class ShoeOrdersForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['id']
        widgets = {'id': forms.HiddenInput()}
    terminated = forms.BooleanField(required=False)

class ShoeOrdersAdminForm(ModelForm):
    class Meta:
        model = Shoe
        fields = ['ordered_user', 'id', 'delivered_user', 'terminated_user']
        widgets = {'id': forms.HiddenInput()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ordered_user'].queryset = self.fields['ordered_user'].queryset.annotate(selected=Exists(self.instance.ordered_user.filter(pk=OuterRef('pk')))).order_by('-selected')
        self.fields['delivered_user'].queryset = self.fields['delivered_user'].queryset.annotate(selected=Exists(self.instance.delivered_user.filter(pk=OuterRef('pk')))).order_by('-selected')
        self.fields['terminated_user'].queryset = self.fields['terminated_user'].queryset.annotate(selected=Exists(self.instance.terminated_user.filter(pk=OuterRef('pk')))).order_by('-selected')
    terminated = forms.BooleanField(required=False)


class ConfForm(ModelForm):
    class Meta:
         model = AccountConfig
         fields = ['paginate', 'season_conf', 'order_conf', 'dark_mode', 'infinite_scroll' ]