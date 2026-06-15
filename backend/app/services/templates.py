"""Default Telegram message templates (Persian) and rendering helper."""

from __future__ import annotations

WARNING_TEMPLATE = """⚠️ اخطار: تعداد کاربر متصل به سرویس {service_name} بیش از حد مجاز است

📌 شما {grace_minutes} دقیقه فرصت دارید تا افراد دیگر را قطع کنید در غیر این صورت سرویس شما مسدود خواهد شد

🔐 اگر شما اطلاعی از افراد متصل ندارید کافی است در بخش سرویس ها کلید اتصال را تغییر دهید

✅ اگر شما اقدام به تغییر اینترنت خود کرده اید یا آیپی شما تغییر کرده است این پیام را نادیده بگیرید

👥 آیپی های متصل 👇
{connected_ips}

{support_username}"""

BLOCK_TEMPLATE = """⛔️ سرویس {service_name} ، به دلیل اتصال کاربر بیش از حد مجاز ، به مدت {block_minutes} دقیقه مسدود شد

🔐 اگر شما اطلاعی از افراد متصل ندارید کافی است در بخش سرویس ها کلید اتصال را تغییر دهید و {block_minutes} دقیقه بعد ، از سرویس خود استفاده کنید

✅ لطفا بابت مسدودی به پیوی پشتیانی مراجعه نفرمایید

👥 آیپی های متصل👇
{connected_ips}

{support_username}"""

UNBLOCK_TEMPLATE = """✅ رفع مسدودی سرویس {service_name} با موفقیت انجام شد و هم اکنون میتونید از سرویس استفاده نمایید.

⚠️ توجه:
در صورت {max_violations} بار تکرار ، سرویس شما به طور کامل مسدود خواهد شد.

تعداد دفعات مسدودی سرویس {service_name} :
{violation_count} بار ⛔️"""


def render(template: str, **kwargs) -> str:
    """Safe template rendering: missing keys are left as-is rather than raising."""

    class _Default(dict):
        def __missing__(self, key):  # noqa: D401
            return "{" + key + "}"

    return template.format_map(_Default(**kwargs))


def format_ip_list(ips: list[str]) -> str:
    if not ips:
        return "-"
    return "\n".join(f"- {ip}" for ip in ips)
