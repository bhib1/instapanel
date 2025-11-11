from django.contrib.auth.backends import BaseBackend
from accounts.models import CustomUser
from accounts.utils import normalize_phone_number
from django.core.exceptions import ValidationError

class PhoneAuthBackend(BaseBackend):
    """
    یک بک‌اند احراز هویت سفارشی.
    این بک‌اند به جای 'username'، با 'phone_number' احراز هویت می‌کند.
    """

    def authenticate(self, request, phone_number=None, password=None, **kwargs):
        """
        متد اصلی احراز هویت.
        """
        # اگر 'phone_number' ارسال نشده بود، ما کاری نداریم.
        if phone_number is None:
            return None
        
        try:
            normalized_phone = normalize_phone_number(phone_number)
        except ValidationError:
            # اگر کاربر چیزی مثل "abc" یا شماره نامعتبر وارد کرد،
            # احراز هویت به سادگی شکست می‌خورد.
            return None

        try:
            # ۱. کاربر را با شماره تلفن پیدا کن
            user = CustomUser.objects.get(phone_number=normalized_phone)
            
            # ۲. پسورد را چک کن و وضعیت 'is_active' را بررسی کن
            # ما فقط به کاربران فعال اجازه‌ی ورود می‌دهیم.
            if user.check_password(password) and user.is_active:
                return user
                
        except CustomUser.DoesNotExist:
            # ۳. اگر کاربری با این شماره وجود نداشت، None برگردان
            return None
        
        # ۴. اگر پسورد اشتباه بود
        return None

    def get_user(self, user_id):
        """
        این متد برای مدیریت سشن (Session) الزامی است.
        جنگو ID کاربر را در سشن ذخیره می‌کند و با این متد
        در هر ریکوئست، آبجکت کامل کاربر را بازیابی می‌کند.
        """
        try:
            return CustomUser.objects.get(pk=user_id)
        except CustomUser.DoesNotExist:
            return None