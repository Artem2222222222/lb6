from django.contrib import admin

from .models import Order, OrderItem, OrderStatusLog, PromoCode


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "price", "quantity")


class OrderStatusLogInline(admin.TabularInline):
    model = OrderStatusLog
    extra = 0
    readonly_fields = ("from_status", "to_status", "changed_by", "comment", "created_at")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("pk", "user", "status", "delivery_method", "total", "created_at")
    list_filter = ("status", "delivery_method", "created_at")
    search_fields = ("full_name", "phone", "email")
    list_select_related = ("user", "promo_code")
    readonly_fields = ("subtotal", "discount", "delivery_cost", "total", "created_at", "updated_at")
    inlines = [OrderItemInline, OrderStatusLogInline]


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_percent", "is_active", "used_count", "valid_until")
    list_filter = ("is_active",)
    search_fields = ("code",)
