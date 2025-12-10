from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(registration)
admin.site.register(register_manager)
admin.site.register(customer)
admin.site.register(product)
admin.site.register(Cart)
admin.site.register(Admin)