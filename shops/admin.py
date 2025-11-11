from django.contrib import admin
from shops.models import Shop
from jalali_date.admin import ModelAdminJalaliMixin




@admin.register(Shop)
class ShopAdmin(ModelAdminJalaliMixin, admin.ModelAdmin):
    list_display = ('owner', 'name', 'slug', 'is_active', 'created_at')
    list_editable = ('is_active', )
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'slug', 'owner__email')
    readonly_fields = ('created_at', 'updated_at')

    inlines = ()

