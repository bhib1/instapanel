from django.contrib.auth.models import BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from accounts.utils import normalize_phone_number

class CustomUserManager(BaseUserManager):
    def create_user(self, phone_number, password=None, **extra_fields):
        """
        یک کاربر با شماره تلفن و پسورد (اختیاری) می‌سازد.
        """

        try:
            normalized_phone = normalize_phone_number(phone_number)
        except ValidationError as e:
            # اگر شماره نامعتبر بود، ساخت کاربر باید شکست بخورد
            raise ValueError(_(f"شماره تلفن نامعتبر است: {e.args[0]}"))

        # اگر ایمیل داده شده، آن را نرمال‌سازی کن
        if 'email' in extra_fields:
            extra_fields['email'] = self.normalize_email(extra_fields['email'])

        user = self.model(phone_number=normalized_phone, **extra_fields)
        user.set_password(password) # پسورد را هش می‌کند
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password, **extra_fields):
        """
        یک سوپریوزر می‌سازد. پسورد برای سوپریوزر الزامی است.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True) # سوپریوزر باید فعال باشد

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
            
        if not password:
            raise ValueError(_('Superuser must have a password.'))

        return self.create_user(phone_number, password, **extra_fields)