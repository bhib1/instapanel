import phonenumbers
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError

def normalize_phone_number(phone_number_str: str, region: str = "IR") -> str:
    """
    شماره تلفن را می‌گیرد، آن را تجزیه، اعتبارسنجی و
    به فرمت استاندارد E.164 نرمال‌سازی می‌کند.

    Args:
        phone_number_str: رشته شماره تلفن ورودی (مثلا: "0912..." یا "+1...").
        region: کد منطقه‌ای (ISO 3166-1 alpha-2) برای کمک به حدس
                فرمت شماره‌هایی که کد کشور ندارند (مثلا "IR" برای ایران).

    Returns:
        رشته نرمال‌شده در فرمت E.164 (مثلا: "+989123456789").

    Raises:
        ValidationError: اگر شماره قابل تجزیه یا نامعتبر باشد.
    """
    if not phone_number_str:
        raise ValidationError(_("شماره تلفن نمی‌تواند خالی باشد."), code='invalid')

    try:
        # ۱. تجزیه شماره با کمک کد منطقه
        parsed_phone = phonenumbers.parse(phone_number_str, region)
    
    except phonenumbers.NumberParseException as e:
        # ۲. اگر قابل تجزیه نبود (مثلا: "abcde")
        # ما از ValidationError استفاده می‌کنیم چون این ابزار ممکن است
        # در Form ها یا Serializer ها هم استفاده شود.
        raise ValidationError(_("فرمت شماره تلفن نامعتبر است."), code='invalid')

    # ۳. بررسی اینکه آیا شماره بر اساس الگوهای منطقه "معتبر" است
    # (نه فقط "ممکن")
    if not phonenumbers.is_valid_number(parsed_phone):
        raise ValidationError(_("شماره تلفن وارد شده معتبر نیست."), code='invalid')

    # ۴. بازگرداندن فرمت استاندارد و جهانی E.164
    normalized_phone = phonenumbers.format_number(
        parsed_phone, 
        phonenumbers.PhoneNumberFormat.E164
    )
    
    return normalized_phone