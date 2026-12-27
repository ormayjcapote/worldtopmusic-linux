"""WorldTopMusic for CachyOS Linux — Native GTK4 + Libadwaita + GStreamer Edition."""

from urllib.parse import urlencode

__app_name__ = "WorldTopMusic"
__app_id__ = "org.cachyos.worldtopmusic"
__version__ = "1.0.0"

DEVELOPER_PAYPAL_EMAIL = "ormayjcapote@gmail.com"


def build_paypal_donate_url(amount_usd: int | None = None, lang: str = "es") -> str:
    """Build a direct PayPal donation URL for the developer account."""
    item_name = (
        "Donation to WorldTopMusic for CachyOS Linux"
        if lang == "en"
        else "Donación a WorldTopMusic para CachyOS Linux"
    )
    params = {
        "business": DEVELOPER_PAYPAL_EMAIL,
        "currency_code": "USD",
        "item_name": item_name,
    }
    if amount_usd is not None and amount_usd > 0:
        params["amount"] = str(int(amount_usd))
    return f"https://www.paypal.com/donate/?{urlencode(params)}"
