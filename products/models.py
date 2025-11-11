from django.db import models
from django.utils.text import slugify
from mptt.models import MPTTModel, TreeForeignKey
from django.core.exceptions import ValidationError
from django.urls import reverse
from dataclasses import dataclass
from products.managers import ProductManager



class BaseModel(models.Model):
    """
    یک مدل پایه abstract که فیلدهای created_at و updated_at را به سایر مدل‌ها اضافه می‌کند.
    """
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=("تاریخ ایجاد"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=("تاریخ بروزرسانی"))

    class Meta:
        abstract = True




class Category(MPTTModel, BaseModel):
    name = models.CharField(max_length=255, verbose_name="نام دسته")
    parent = TreeForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='children', 
        db_index=True,
        verbose_name="دسته بندی مادر"
    )
    slug = models.SlugField(max_length=255, unique=True, allow_unicode=True, verbose_name="نامک (Slug)")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    image = models.ImageField(null=True, blank=True, upload_to='categories_image/', verbose_name="تصویر")



    class MPTTMeta:
        order_insertion_by = ['name']


    class Meta:
        verbose_name = "دسته بندی"
        verbose_name_plural = "دسته بندی ها"
        ordering = ('name',)


    def __str__(self):
        ancestors = self.get_ancestors(include_self=True)
        return " -> ".join([cat.name for cat in ancestors])


    def clean(self):
        """
        این متد قبل از ذخیره‌سازی اجرا می‌شود (اگر به صورت دستی فراخوانی شود)
        و منحصر به فرد بودن اسلاگ را در سطح اپلیکیشن بررسی می‌کند.
        """
        super().clean()
        # اگر اسلاگ خالی بود، آن را از روی نام دسته بساز
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        else:
            # اگر اسلاگ به صورت دستی وارد شده بود، آن را استانداردسازی کن
            self.slug = slugify(self.slug, allow_unicode=True)

        # جستجو برای دسته‌بندی دیگری که همین اسلاگ را داشته باشد
        conflicting_categories = Category.objects.filter(slug=self.slug)
        
        # اگر در حال ویرایش یک دسته بندی موجود هستیم، خودش را از جستجو خارج کن
        if self.pk:
            conflicting_categories = conflicting_categories.exclude(pk=self.pk)
        
        # اگر دسته‌بندی دیگری با این اسلاگ پیدا شد، خطا بده
        if conflicting_categories.exists():
            raise ValidationError(
                (f"یک دسته‌بندی با نامک (slug) '{self.slug}' از قبل موجود است. لطفاً یک نامک دیگر انتخاب کنید."),
                code='unique_slug'
            )


    # <--- تغییر ۴: فراخوانی full_clean در متد save
    def save(self, *args, **kwargs):
        """
        با فراخوانی self.full_clean() قبل از save، مطمئن می‌شویم که تمام
        ولیدیشن‌های مدل (از جمله متد clean) اجرا می‌شوند.
        """
        self.full_clean()
        super().save(*args, **kwargs)


    def get_absolute_url(self):
        # 1. با یک کوئری بهینه، تمام اجداد به همراه خود دسته بندی را بگیر
        ancestors = self.get_ancestors(include_self=True)
        
        # 2. اسلاگ‌ها را از هر شیء در مسیر استخراج کن
        hierarchical_slug = "/".join([cat.slug for cat in ancestors])
        
        # 3. URL نهایی را با استفاده از reverse بساز
        return reverse('store:category_detail', kwargs={'hierarchical_slug': hierarchical_slug})
    

# 5-2-B
@dataclass
class PriceInfo:
    display_type: str  # 'single', 'sale', 'range'
    base_price: int | None
    final_price: int | None
    final_price_max: int | None


class Product(BaseModel):
    class ProductType(models.TextChoices):
        SIMPLE = 'simple', ('ساده')
        VARIABLE = 'variable', ('متغیر')

    product_type = models.CharField(max_length=15, choices=ProductType.choices, default=ProductType.SIMPLE, verbose_name="نوع محصول")
    shop = models.ForeignKey('shops.Shop', on_delete=models.CASCADE, related_name='products', verbose_name="فروشنده")
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL, # اگر دسته‌بندی حذف شد، محصول حذف نشود
        null=True, blank=True,
        related_name='products',
        help_text="دسته‌بندی",
        verbose_name=("دسته‌بندی"),
    )
    title = models.CharField(max_length=255, verbose_name="عنوان محصول")
    slug = models.SlugField(max_length=255, allow_unicode=True, blank=True, editable=False, verbose_name="نامک")
    description = models.TextField(blank=True, verbose_name="توضیحات محصول")
    
    price = models.DecimalField(max_digits=10, decimal_places=0, blank=True, null=True, verbose_name="قیمت اصلی")
    sale_price = models.DecimalField(max_digits=10, decimal_places=0, blank=True, null=True, verbose_name="قیمت فروش فوق العاده")
    
    manage_stock = models.BooleanField(default=False, verbose_name="مدیریت انبار؟")
    stock = models.PositiveIntegerField(default=0, blank=True, null=True, verbose_name="تعداد موجودی")

    is_active = models.BooleanField(default=True, verbose_name="فعال؟")

    objects = ProductManager()


    @property
    def sku(self):
        if self.product_type != self.ProductType.SIMPLE:
            return None

        if not self.id:
            return None
        
        return f"P-{self.id:07d}" # مثال: P-0000123


    class Meta:
        unique_together = ('shop', 'slug')
        ordering = ('-created_at',)
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"





    def __str__(self):
        return f"{self.title} ({self.shop.name})"
    




    def clean(self):
        super().clean()

        # 5-2-K
        # محصول ساده حتما باید قیمت پایه را داشته باشد
        if self.product_type == self.ProductType.SIMPLE:
            if self.price is None:
                raise ValidationError('محصولات ساده باید قیمت داشته باشند. لطفاً قیمت اصلی را وارد کنید.')
            
            if self.manage_stock and self.stock is None:
                raise ValidationError('وقتی مدیریت انبار فعال است، تعداد موجودی باید مشخص باشد.')

        
        # ۱. اسلاگ را *همیشه* از عنوان بازتولید کن
        self.slug = slugify(self.title, allow_unicode=True)

        # اگر اسلاگ خالی شد (مثلا عنوان فقط '!!!' بوده)
        if not self.slug:
            raise ValidationError(
                ("عنوان محصول معتبر نیست."),
                code='invalid_title'
            )
            
        # ۲. اعتبارسنجی صحیح چند-مستأجری (کد قبلی)
        if not self.shop:
            return

        conflicting_products_qs = Product.objects.filter(
            shop=self.shop,
            slug=self.slug
        )

        if self.pk:
            conflicting_products_qs = conflicting_products_qs.exclude(pk=self.pk)
        
        # ۳. بررسی برخورد و دادن ارور به کاربر
        if conflicting_products_qs.exists():
            raise ValidationError(
                (f"شما قبلاً محصولی با نام '{self.title}' (یا نام مشابه) ثبت کرده‌اید. لطفاً نام را کمی تغییر دهید."),
                code='unique_slug_from_title'
            )





    def save(self, *args, **kwargs):
        self.full_clean() # <<< CHANGE: فراخوانی clean قبل از save
        super().save(*args, **kwargs)





    def get_price_info(self):
        
        if self.product_type == self.ProductType.SIMPLE:

            # 5-2-J2
            if self.price is None:
                return PriceInfo(display_type='unavailable')
    

            if (self.sale_price is not None and
                self.sale_price < self.price):
                
                return PriceInfo(
                    display_type='sale',
                    final_price=self.sale_price,
                    base_price=self.price,
                )
            
            return PriceInfo(
                display_type='single',
                final_price=self.price
            )
            


        elif self.product_type == self.ProductType.VARIABLE:

            # 5-2-J3
            min_price = getattr(self, 'annotated_min_price', None)
            max_price = getattr(self, 'annotated_max_price', None)
            min_base_price = getattr(self, 'annotated_min_base_price', None)
            max_base_price = getattr(self, 'annotated_max_base_price', None)

            # 5-2-J5
            if min_price is None:
                return PriceInfo(display_type='unavailable')
            
            # 5-2-J6
            if min_price == max_price:

                # 5-2-J7
                is_on_sale = (
                min_base_price is not None and
                max_base_price is not None and
                min_base_price == max_base_price and
                min_price < min_base_price
                )

                if is_on_sale:
                    return PriceInfo(
                        display_type='sale',
                        final_price=min_price,
                        base_price=min_base_price)
                
                # 5-2-J8
                return PriceInfo(display_type='single', final_price=min_price)
            
            # 5-2-J9
            return PriceInfo(display_type='range', final_price=min_price, final_price_max=max_price)
        

        return PriceInfo(display_type='unavailable')



class Attribute(BaseModel):
    name = models.CharField(max_length=100, unique=True, verbose_name="نام ویژگی")


    class Meta:
        verbose_name = "ویژگی"
        verbose_name_plural = "ویژگی ها"


    def __str__(self):
        return self.name
    


class AttributeValue(BaseModel):
    attribute = models.ForeignKey(
        Attribute, 
        on_delete=models.CASCADE, 
        related_name='values',
        verbose_name="ویژگی"
    )
    value = models.CharField(max_length=100, verbose_name="مقدار")
    

    class Meta:
        unique_together = ('attribute', 'value')
        verbose_name = "مقدار ویژگی"
        verbose_name_plural = "مقادیر ویژگی"


    def __str__(self):
        return f"{self.attribute.name}: {self.value}"



class ProductVariant(BaseModel):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='variants',
        verbose_name="محصول",
    )
    attributes = models.ManyToManyField(
        AttributeValue,
        related_name='variants',
        verbose_name="ویژگی ها",
    )

    price = models.DecimalField(max_digits=10, decimal_places=0, verbose_name="قیمت",
        help_text="اگر قیمت این مدل با قیمت پایه متفاوت است، اینجا وارد کنید")
    sale_price = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True, verbose_name="قیمت فروش فوق العاده")
    
    # (اختیاری اما بسیار مفید)
    manage_stock = models.BooleanField(default=False, verbose_name="مدیریت انبار؟")
    stock = models.PositiveIntegerField(default=0, verbose_name="موجودی انبار")

    is_active = models.BooleanField(default=True, verbose_name="فعال؟")


    @property
    def sku(self):
        if not self.id:
            return None

        return f"V-{self.id:07d}"


    def __str__(self):
        """
        یک نمایش رشته‌ای مفید، خوانا و باثبات برای متغیر می‌سازد.
        این متد *باید* در admin.py بهینه‌سازی شود.
        """
        
        # ۱. اگر آبجکت هنوز در دیتابیس نیست، یک نام موقت برگردان
        if not self.pk:
            try:
                title = self.product.title
            except (Product.DoesNotExist, AttributeError):
                title = "محصول"
            return f"متغیر جدید برای {title}"

        # ۲. مقادیر ویژگی‌ها را بگیر
        #    (این کد فرض می‌کند که 'attributes' و 'product' در ادمین 
        #    prefetch/select_related شده‌اند)
        try:
            # واکشی مقادیر از M2M manager که از قبل prefetch شده
            # ما به attribute__name نیاز داریم تا ترتیب ثابت باشد
            attrs_list = sorted(
                self.attributes.all(), 
                key=lambda x: x.attribute.name
            )
            attrs_str = " | ".join(str(attr.value) for attr in attrs_list)
        except Exception:
            # اگر prefetch انجام نشده باشد، این بخش کند خواهد بود
            # (اما حداقل کار می‌کند)
            attrs_list = self.attributes.select_related('attribute')\
                                     .order_by('attribute__name')
            attrs_str = " | ".join(str(attr.value) for attr in attrs_list)

        # ۳. یک بازگشت (Fallback) در صورت نبودن ویژگی‌ها
        if not attrs_str:
            attrs_str = f"ID: {self.id}"
            
        # ۴. بازگرداندن رشته‌ی کامل با نام محصول
        try:
            title = self.product.title
        except Product.DoesNotExist:
            title = "[محصول حذف شده]"
            
        return f"{title} ({attrs_str})"



class ProductImage(BaseModel):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name="محصول"
    )
    image = models.ImageField(
        upload_to='products/', 
        verbose_name="تصویر محصول"
    )
    alt_text = models.CharField(
        max_length=150, 
        blank=True,
        help_text="متن جایگزین (مهم برای سئو)",
        verbose_name="متن جایگزین"
    )
    
    # فیلد صریح و اختصاصی برای مدیریت کاور
    is_cover = models.BooleanField(
        default=False,
        verbose_name="آیا تصویر کاور است؟",
        help_text="با انتخاب این گزینه، تصویر کاور قبلی (در صورت وجود) لغو می‌شود."
    )
    
    order = models.PositiveSmallIntegerField(
        default=0, 
        verbose_name="ترتیب نمایش",
        help_text="برای مرتب‌سازی تصاویر غیر-کاور"
    )
    
    class Meta:
        # همیشه کاور را در ابتدای لیست نمایش بده
        # سپس بقیه تصاویر را بر اساس ترتیبشان مرتب کن
        ordering = ('-is_cover', 'order', 'id')
        verbose_name = "تصویر محصول"
        verbose_name_plural = "تصاویر محصول"

    def __str__(self):
        return self.alt_text or f"Image {self.id} for {self.product.title}"

    def save(self, *args, **kwargs):
        """
        اطمینان حاصل می‌کند که فقط یک تصویر می‌تواند کاور باشد.
        """
        # اگر این تصویر به عنوان کاور علامت خورده است:
        if self.is_cover:
            # تمام تصاویر *دیگر* این محصول را پیدا کن
            # و آنها را 'is_cover=False' کن.
            ProductImage.objects.filter(product=self.product)\
                                .exclude(pk=self.pk)\
                                .update(is_cover=False)
        
        # اگر این تصویر کاور *نیست* و هیچ کاور دیگری هم برای محصول وجود ندارد:
        elif not self.is_cover:
            # بررسی کن آیا کاور دیگری وجود دارد یا نه
            if not ProductImage.objects.filter(product=self.product, is_cover=True).exclude(pk=self.pk).exists():
                # اگر هیچ کاور دیگری نبود، و این اولین تصویر بود (یا تنها تصویر شد)
                # می‌توانیم منطقی برای کاور خودکار بگذاریم، اما فعلا آن را
                # به عهده کاربر می‌گذاریم تا صریحا کاور را انتخاب کند.
                # این حالت امن‌تر است.
                pass 

        super().save(*args, **kwargs)