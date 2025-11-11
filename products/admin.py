from django.contrib import admin
from jalali_date.admin import ModelAdminJalaliMixin
from products.models import Category, Attribute, AttributeValue, Product, ProductImage, ProductVariant
from mptt.admin import DraggableMPTTAdmin
from django.utils.html import format_html




class AttributeValueInline(admin.TabularInline):
    model = AttributeValue
    extra = 1


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ('image_preview', 'image', 'alt_text', 'is_cover', 'position')
    readonly_fields = ('image_preview',)
    ordering = ('order',)

    def image_preview(self, obj):
        if obj.image:
            return format_html(f'<img src="{obj.image.url}" style="max-height: 80px; max-width: 80px;" />')
        return "بدون تصویر"
    image_preview.short_description = "پیش‌نمایش"



class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 0
    fields = ('__str__', 'attributes', 'price', 'sale_price', 'manage_stock', 'stock')
    autocomplete_fields = ('attributes',)


    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # این خط، تله N+1 در __str__ را خنثی می‌کند
        return qs.prefetch_related('attributes__attribute')




@admin.register(Category)
class CategoryAdmin(ModelAdminJalaliMixin, DraggableMPTTAdmin):
    # <<< NO CHANGE: این بخش عالی بود
    list_display = ('tree_actions', 'indented_title', 'slug')
    list_display_links = ('indented_title',)
    search_fields = ('name',)



@admin.register(Attribute)
class AttributeAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    inlines = (AttributeValueInline,)



@admin.register(AttributeValue)
class AttributeValueAdmin(admin.ModelAdmin):
    list_display = ('attribute', 'value')
    search_fields = ('value', 'attribute__name')
    list_filter = ('attribute',)
    autocomplete_fields = ('attribute',)
    ordering = ('attribute__name', 'value')



@admin.register(Product)
class ProductAdmin(ModelAdminJalaliMixin, admin.ModelAdmin):
    list_display = ('display_cover_image', 'title', 'shop', 'display_price', 'display_stock', 'category', 'is_active', 'created_at')
    list_filter = ('shop', 'category', 'is_active')
    search_fields = ('shop__name', 'title')
    readonly_fields = ('created_at', 'updated_at', 'sku', 'slug')
    ordering = ('-created_at',)
    autocomplete_fields = ('category',)
    inlines = (ProductImageInline, ProductVariantInline)


    # 5-3-H
    def get_queryset(self, request):

        # ما "موتور" پایه را می‌گیریم:
        qs = super().get_queryset(request) # (که همان ProductManager/QuerySet ماست)

        # و اکنون قطعات مورد نیاز خود را به آن زنجیر می‌کنیم:
        return qs.with_price_data()\
                .with_stock_data()\
                .with_cover_image()
        


    

    def display_price(self, obj):
        price_info = obj.get_price_info()

        if price_info.display_type == 'single':
            return format_html(f'<strong>{price_info.final_price:,} تومان</strong>')
        
        elif price_info.display_type == 'sale':
            return format_html(
                f'<del>{price_info.base_price:,}</del><br> \
                <strong>{price_info.final_price:,} تومان</strong>'
            )
        
        elif price_info.display_type == 'range':
            return format_html(f'{price_info.final_price:,} - {price_info.final_price_max:,} تومان')
        
        elif price_info.display_type == 'unavailable':
            return format_html('<span style="color: red;">ناموجود</span>')
        
    display_price.short_description = 'قیمت نهایی'





    # 5-3-I
    def display_stock(self, obj):
        # 'annotated_stock' قبلاً توسط get_queryset محاسبه شده است
        stock_val = obj.annotated_stock
        
        if stock_val is None:
            # برای محصول ساده یا متغیری که موجودی ندارد
            return 0
        return stock_val
    
    display_stock.short_description = 'موجودی'





    # 5-3-J
    def display_cover_image(self, obj):
        # این کوئری نمی‌زند، چون در get_queryset واکشی (prefetch) شده است
        images = obj.images.all() 
        if images:
            # به لطف Meta.ordering در مدل، images[0] همیشه کاور است
            cover = images[0]
            return format_html(
                f'<img src="{cover.image.url}" style="height: 50px; width: 50px; object-fit: cover;"/>'
            )
        return "---"
    display_cover_image.short_description = 'کاور'





@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'price', 'sale_price', 'stock', 'is_active')
    list_filter = ('product__category', 'product__shop')
    search_fields = ('product__title', 'attributes__value')


    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('product')\
                .prefetch_related('attributes__attribute')