from django.db import models
from django.utils.text import slugify
from django.core.exceptions import ValidationError
from django.conf import settings



# 6-1-B
RESERVED_SHOP_SLUGS = {
    'admin', 'login', 'explore', 'api', 'products',
    'account', 'dashboard', 'profile', 'logout', 'register'
}



class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=("تاریخ ایجاد"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=("تاریخ بروزرسانی"))

    class Meta:
        abstract = True




class Shop(BaseModel):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='مالک')
    name = models.CharField(max_length=255, verbose_name="نام فارسی فروشگاه")
    slug = models.SlugField(max_length=255, unique=True, verbose_name="آدرس سایت فروشگاه",
            help_text="معمولا آیدی پیج اینستاگرام را می توانید بگذارید (حتما انگلیسی)")
    is_active = models.BooleanField(default=True, verbose_name="فعال؟")

    logo = models.ImageField(upload_to='shops-logo/', blank=True, null=True, verbose_name="لوگو فروشگاه")
    banner = models.ImageField(upload_to='shops-banner/', blank=True, null=True, verbose_name="بنر فروشگاه")
    bio = models.TextField(blank=True, verbose_name="بیوگرافی کوتاه در مورد فروشگاه")
    description = models.TextField(blank=True, verbose_name="توضیحات اختیاری")


    class Meta:
        ordering = ('-created_at',)
        verbose_name = "فروشگاه"
        verbose_name_plural = "فروشگاه ها"


    def __str__(self):
        return self.name
    


    # 6-1-A
    def clean(self):
        super().clean()

        self.slug = slugify(self.slug, allow_unicode=False)

        if not self.slug:
            raise ValidationError('آدرس سایت (اسلاگ) باید فقط شامل حروف انگلیسی، اعداد و خط تیره (-) باشد.')
        

        if self.slug in RESERVED_SHOP_SLUGS:
            raise ValidationError(f"استفاده از آدرس '{self.slug}' مجاز نیست. لطفاً آدرس دیگری انتخاب کنید.")
        




    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
