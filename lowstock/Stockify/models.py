from django.db import models

class registration(models.Model):
    firstname=models.CharField(max_length=50,null=True,blank=True)
    address=models.CharField(max_length=100,null=True,blank=True)
    age=models.IntegerField(null=True,blank=True)
    gender=models.CharField(max_length=10,null=True,blank=True)
    phone=models.IntegerField(null=True,blank=True)
    email=models.EmailField(null=True,blank=True)
    password=models.CharField(max_length=10,null=True,blank=True)
    is_active = models.BooleanField(default=True)
    profilepic=models.ImageField(upload_to='profilepic/')
    def __str__(self):
        return self.firstname

class register_manager(models.Model):
    firstname=models.CharField(max_length=50,null=True,blank=True)
    age=models.IntegerField(null=True,blank=True)
    gender=models.CharField(max_length=10,null=True,blank=True)
    email=models.EmailField(null=True,blank=True)
    password=models.CharField(max_length=10,null=True,blank=True)
    profilepic=models.ImageField(upload_to='profilepic/')
    def __str__(self):
        return self.firstname

class customer(models.Model):
    cust_name=models.CharField(max_length=50,null=True,blank=True)
    phone=models.IntegerField(null=True,blank=True)
    def __str__(self):
        return self.cust_name
    
from django.core.mail import send_mail
from django.conf import settings
class product(models.Model):
    product_name = models.CharField(max_length=50, null=True, blank=True)
    stock = models.FloatField(null=True, blank=True)  
    stock_unit = models.CharField(
        max_length=20,
        choices=[('quantity', 'Quantity'), ('kilograms', 'Kilograms')],
        default='quantity' 
    )
    category = models.CharField(max_length=50, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True) 
    product_image = models.ImageField(upload_to='product_img/', null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    expire_date = models.DateField(null=True, blank=True)
    qr_code = models.FileField(upload_to='qr_codes/', blank=True, null=True)
    low_stock_threshold = models.IntegerField(default=5) 

    def __str__(self):
        return self.product_name
    
    def save(self, *args, **kwargs):
        if self.stock is not None and float(self.stock) < self.low_stock_threshold:
            self.send_low_stock_email()
        super(product, self).save(*args, **kwargs)

    def send_low_stock_email(self):
        users = registration.objects.all()
        managers = register_manager.objects.all()
        email_recipients = [user.email for user in users if user.email] + [manager.email for manager in managers if manager.email]

        subject = f"Low Stock Alert: {self.product_name}"
        message = f"The stock for {self.product_name} is below the low stock threshold of {self.low_stock_threshold}. Current stock: {self.stock}."
        from_email = settings.EMAIL_HOST_USER  
        send_mail(subject, message, from_email, email_recipients)
    
from django.utils import timezone

class Cart(models.Model):
    user = models.ForeignKey('customer', on_delete=models.CASCADE)
    product = models.ForeignKey('product', on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True) 
    date = models.DateField(blank=True, null=True, default=timezone.localdate)  

    class Meta:
        unique_together = ('user', 'product', 'date') 

    def __str__(self):
        return f"{self.product.product_name} in {self.user.cust_name}'s Cart"

from django.contrib.auth.hashers import make_password

class Admin(models.Model):
    username = models.CharField(max_length=255, unique=True) 
    password = models.CharField(max_length=128) 

    def save(self, *args, **kwargs):
        """Ensure password is hashed before saving."""
        if not self.pk or Admin.objects.get(pk=self.pk).password != self.password:
            self.password = make_password(self.password)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username 
  
