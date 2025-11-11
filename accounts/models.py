from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser, PermissionsMixin
)
from django.utils.translation import gettext_lazy as _
from accounts.managers import CustomUserManager

class CustomUser(AbstractBaseUser, PermissionsMixin):
    """
    مدل کاربر سفارشی که از AbstractBaseUser ارث می‌برد و
    از شماره تلفن به عنوان فیلد اصلی احراز هویت استفاده می‌کند.
    """
    
    # فیلد اصلی احراز هویت
    phone_number = models.CharField(
        _("شماره تلفن"), 
        max_length=20, 
        unique=True,
        help_text=_("ضروری مانند: 09123456789")
    )
    
    # فیلدهای دیگر که در REQUIRED_FIELDS گفتی
    email = models.EmailField(
        _("ایمیل"), 
        unique=True, 
        null=True
    )

    first_name = models.CharField(_("نام"), max_length=150, blank=True)
    last_name = models.CharField(_("نام خانوادگی"), max_length=150, blank=True)

    # فیلدهای الزامی که قبلاً در AbstractUser بودند ولی حالا باید خودمان اضافه کنیم
    is_staff = models.BooleanField(
        _('staff status'),
        default=False,
        help_text=_('Designates whether the user can log into this admin site.'),
    )

    is_active = models.BooleanField(
        _('فعال؟'),
        default=True,
        help_text=_(
            'Designates whether this user should be treated as active. '
            'Unselect this instead of deleting accounts.'
        ),
    )
    
    date_joined = models.DateTimeField(_('تاریخ عضویت'), auto_now_add=True)

    # اتصال مدیر سفارشی
    objects = CustomUserManager()

    # تعریف فیلد اصلی ورود
    USERNAME_FIELD = 'phone_number'
    
    # فیلدهایی که هنگام createsuperuser پرسیده می‌شود
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _('کاربر')
        verbose_name_plural = _('کاربران')

    def __str__(self):
        return self.phone_number

    def get_full_name(self):
        """
        نام کامل کاربر را برمی‌گرداند.
        """
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        """
        نام کوچک کاربر را برمی‌گرداند.
        """
        return self.first_name