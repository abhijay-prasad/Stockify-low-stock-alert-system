from django.shortcuts import render,redirect,get_object_or_404
from .models import registration,register_manager,customer,product,Cart
import qrcode
import os
from django.core.files import File
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from datetime import datetime, timedelta, date
from django.core.paginator import Paginator
from django.db.models import Sum, F
from django.contrib.auth import logout
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages
from django.http import JsonResponse

def main_index(request):
    return render(request,'main_index.html')

def about(request):
    return render(request, 'about.html')

def cust_about(request):
    return render(request, 'cust_about.html')

def faq(request):
    return render(request, 'faq.html')

def terms(request):
    return render(request, 'terms.html')

def how(request):
    return render(request, 'how.html')

def privacy_policy(request):
    return render(request, 'privacy.html')

def register(request):
    if request.method=='POST':
        firstname=request.POST.get('firstname')
        address=request.POST.get('address')
        age=request.POST.get('age')
        gender=request.POST.get('gender')
        phone=request.POST.get('phone')
        email=request.POST.get('email')
        password=request.POST.get('password')
        profilepic=request.FILES.get('profilepic')
        if registration.objects.filter(email=email).exists():
            msg = "This email is already registered."
            return render(request, 'register.html', {"msg": msg})
        registration(firstname=firstname, address=address, age=age, gender=gender, phone=phone, email=email, password=password, profilepic=profilepic).save() 
        return redirect('man_userlist') 
    return render(request,'register.html')

def login(request):
    if request.session.get('staff_email'):
        return redirect('staff_index')

    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            user = registration.objects.get(email=email, password=password)

            if user.is_active:
                request.session['staff_email'] = user.email
                request.session['staff_logged_in'] = True  
                return redirect('staff_index') 
            else:
                msg = "Your account is inactive. Please contact the Manager or Admin."
                return render(request, 'login.html', {"msg": msg})

        except registration.DoesNotExist:
            msg = "Invalid email or password."
            return render(request, 'login.html', {"msg": msg})

    return render(request, 'login.html')

def profile(request):
    if 'staff_email' not in request.session:
        return redirect('login') 

    mail = request.session['staff_email']
    try:
        user = registration.objects.get(email=mail)  
    except registration.DoesNotExist:
        return redirect('login')  

    return render(request, 'profile.html', {'user': user}) 

def edit(request,eid):
    edit=registration.objects.get(id=eid)
    if request.method=="POST":
        name=request.POST.get('firstname')
        address=request.POST.get('address')
        age=request.POST.get('age')
        gender=request.POST.get('gender')
        phone=request.POST.get('phone')
        email=request.POST.get('email')
        password=request.POST.get('password')
        image=request.FILES.get('profilepic')
        edit.firstname=name
        edit.address=address
        edit.age=age
        edit.gender=gender
        edit.phone=phone
        edit.email=email
        edit.password=password
        if image is not None:
            edit.profilepic=image
        im=edit.profilepic
        edit.profilepic=im
        edit.save()
        return redirect('profile')
    return render(request,'edit.html',{'edit':edit})

from django.db.models import Q

def user_list(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')

    if request.method == "POST":
        user_id = request.POST.get('user_id')
        user = get_object_or_404(registration, id=user_id)

        if 'toggle_status' in request.POST:
            user.is_active = not user.is_active
            user.save()
            messages.success(request, f"User {user.firstname}'s status updated successfully.")

    search_query = request.GET.get('search', '')
    if search_query:
        users = registration.objects.filter(
            Q(firstname__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    else:
        users = registration.objects.all()

    return render(request, 'userdisplay.html', {'users': users, 'search_query': search_query})

def delete_list(request, did):
    user = get_object_or_404(registration, id=did)
    user.delete()
    messages.success(request, "User deleted successfully.")
    return redirect('user_list')

from django.contrib.auth.hashers import check_password
from .models import Admin

def admin_log(request):
    if request.method == "POST":
        uname = request.POST.get('username') 
        psword = request.POST.get('password')  

        try:
            admin = Admin.objects.get(username=uname)
            
            if check_password(psword, admin.password):
                request.session['is_admin_logged_in'] = True  
                return redirect('admin_dash')  
            else:
                return render(request, 'admin_login.html', {'msg': 'Invalid username or password'}) 
        except Admin.DoesNotExist:
            return render(request, 'admin_login.html', {'msg': 'Invalid username or password'})  

    return render(request, 'admin_login.html')

def admin_dash(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')

    total_users = registration.objects.count()
    total_products = product.objects.count()
    orders_today = Cart.objects.filter(created_at__date=date.today()).count()
    revenue_today = Cart.objects.filter(created_at__date=date.today()).aggregate(
        total_revenue=Sum(F('quantity') * F('product__price'))
    )['total_revenue'] or 0  

    low_stock_products = product.objects.filter(stock__lt=F('low_stock_threshold'))
    products = product.objects.all()

    first_time_login = False
    if not request.session.get('has_visited', False): 
        first_time_login = True
        request.session['has_visited'] = True  

    context = {
        'total_users': total_users,
        'total_products': total_products,
        'orders_today': orders_today,
        'revenue_today': revenue_today,
        'low_stock_products': low_stock_products,
        'products': products,
        'first_time_login': first_time_login, 
    }
    
    return render(request, 'admin_dashboard.html', context)

def admin_logout(request):
    if 'is_admin_logged_in' in request.session:
        del request.session['is_admin_logged_in']
    
    if 'has_visited' in request.session:
        del request.session['has_visited'] 
    
    if 'username' in request.session:
        del request.session['username'] 

    return redirect('main_index')

def admin_product_add(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')  # Redirect if not logged in

    today = date.today()

    if request.method == 'POST':
        product_name = request.POST.get('product_name')
        stock = request.POST.get('stock')  
        stock_unit = request.POST.get('stock_unit') 
        category = request.POST.get('category')
        price = request.POST.get('price')
        description = request.POST.get('description')
        expire_date = request.POST.get('expire_date')
        product_image = request.FILES.get('product_image')
        low_stock_threshold = request.POST.get('low_stock_threshold')

        try:
            stock = float(stock) 
        except ValueError:
            return render(request, 'admin_product_add.html', {'error_message': 'Stock must be a valid number.'})

        try:
            price = float(price) 
        except ValueError:
            return render(request, 'admin_product_add.html', {'error_message': 'Price must be a valid number.'})

        try:
            low_stock_threshold = int(low_stock_threshold) 
        except ValueError:
            return render(request, 'admin_product_add.html', {'error_message': 'Low stock threshold must be an integer.'})
        
        if expire_date:
            try:
                expire_date = date.fromisoformat(expire_date)  
                if expire_date < today:
                    return render(request, 'admin_product_add.html', {'error_message': "Expire date cannot be in the past. Please select today's date or later."})
            except ValueError:
                return render(request, 'admin_product_add.html', {'error_message': 'Invalid expiration date format.'})
        else:
            expire_date = None  

        is_low_stock = stock < low_stock_threshold

        product_instance = product(
            product_name=product_name,
            stock=stock,
            stock_unit=stock_unit, 
            category=category,
            price=price,
            description=description,
            expire_date=expire_date,
            product_image=product_image,
            low_stock_threshold=low_stock_threshold
        )
        product_instance.save()  

        qr_data = f"Product Id: {product_instance.id}\nProduct Name: {product_name}\nStock: {stock} {stock_unit}\nCategory: {category}\nPrice: {price}\nDescription: {description}\nExpire Date: {expire_date if expire_date else 'N/A'}"
        img = qrcode.make(qr_data)

        qr_file_name = f"{product_name}_qr.png"
        qr_disk_path = os.path.join('D:\\qr\\', qr_file_name)  
        img.save(qr_disk_path)

        with open(qr_disk_path, 'rb') as qr_file:
            product_instance.qr_code.save(qr_file_name, File(qr_file))  

        product_instance.save() 

        return redirect('admin_product_view')

    return render(request, 'admin_product_add.html')

def admin_product_view(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')  # Redirect if not logged in

    selected_category = request.GET.get('category', '')
    product_name = request.GET.get('product_name', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    stock_status = request.GET.get('stock_status', '')
    sort_by = request.GET.get('sort_by', '')

    products = product.objects.all()

    if selected_category:
        products = products.filter(category__icontains=selected_category)

    if product_name:
        products = products.filter(product_name__icontains=product_name)

    if min_price:
        try:
            min_price = float(min_price)
            products = products.filter(price__gte=min_price)
        except ValueError:
            pass 

    if max_price:
        try:
            max_price = float(max_price)
            products = products.filter(price__lte=max_price)
        except ValueError:
            pass  

    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            products = products.filter(expire_date__gte=start_date)
        except ValueError:
            pass  

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            products = products.filter(expire_date__lte=end_date)
        except ValueError:
            pass 

    if stock_status:
        if stock_status == 'low':
            products = products.filter(stock__lt=F('low_stock_threshold'))
        elif stock_status == 'in_stock':
            products = products.filter(stock__gte=1)
        elif stock_status == 'out_of_stock':
            products = products.filter(stock__lte=0)

    if sort_by:
        if sort_by == 'price_asc':
            products = products.order_by('price')
        elif sort_by == 'price_desc':
            products = products.order_by('-price')
        elif sort_by == 'date_newest':
            products = products.order_by('-expire_date')
        elif sort_by == 'date_oldest':
            products = products.order_by('expire_date')

    paginator = Paginator(products, 40)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = product.objects.values_list('category', flat=True).distinct()

    base_url = request.GET.copy()
    base_url.pop('page', None)

    return render(request, 'admin_product_view.html', {
        'products': page_obj,  
        'categories': categories,  
        'selected_category': selected_category,
        'product_name': product_name,
        'min_price': min_price,
        'max_price': max_price,
        'start_date': start_date,
        'end_date': end_date,
        'stock_status': stock_status,
        'sort_by': sort_by,
        'pagination_url': base_url.urlencode(),
    })
    
   
def admin_product_edit(request, eid):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')  # Redirect if not logged in

    edit = get_object_or_404(product, id=eid)
    today = date.today() 

    if request.method == "POST":
        product_name = request.POST.get('product_name')
        stock = request.POST.get('stock')
        stock_unit = request.POST.get('stock_unit')
        category = request.POST.get('category')
        price = request.POST.get('price')
        description = request.POST.get('description')
        expire_date = request.POST.get('expire_date')
        product_image = request.FILES.get('product_image')
        low_stock_threshold = request.POST.get('low_stock_threshold')

        try:
            price = float(price) if price else 0.0
        except ValueError:
            price = 0.0 

        try:
            low_stock_threshold = int(low_stock_threshold) if low_stock_threshold else 0
        except ValueError:
            low_stock_threshold = 0 

        if expire_date:
            expire_date = date.fromisoformat(expire_date)  
            if expire_date < today: 
                expire_date = today
        else:
            expire_date = None 

        edit.product_name = product_name
        edit.stock = stock
        edit.stock_unit = stock_unit 
        edit.category = category
        edit.price = price
        edit.description = description
        edit.expire_date = expire_date
        edit.low_stock_threshold = low_stock_threshold  

        if product_image:
            edit.product_image = product_image

        qr_data = (
            f"Product Id: {eid}\n"
            f"Product Name: {product_name}\n"
            f"Stock: {stock} {stock_unit}\n"  
            f"Category: {category}\n"
            f"Price: {price}\n"
            f"Description: {description}\n"
            f"Expire Date: {expire_date if expire_date else 'None'}"
        )
        img = qrcode.make(qr_data)

        qr_file_name = f"{product_name}_qr.png"
        qr_disk_path = os.path.join('D:\\qr\\', qr_file_name) 

        img.save(qr_disk_path)

        with open(qr_disk_path, 'rb') as qr_file:
            edit.qr_code.save(qr_file_name, File(qr_file))  

        edit.save()
        return redirect('admin_product_view')

    return render(request, 'admin_product_edit.html', {'edit': edit}) 

def admin_delete_product(request, eid):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')  # Redirect if not logged in

    product_to_delete = product.objects.get(id=eid)
    product_to_delete.delete()
    return redirect('admin_product_view')


def manager_register(request):
    if request.method=='POST':
        firstname=request.POST.get('firstname')
        age=request.POST.get('age')
        gender=request.POST.get('gender')
        email=request.POST.get('email')
        password=request.POST.get('password')
        profilepic=request.FILES.get('profilepic')
        if register_manager.objects.filter(email=email).exists():
            msg = "This email is already registered."
            return render(request, 'manager_register.html', {"msg": msg})
        register_manager(firstname=firstname, age=age, gender=gender, email=email, password=password, profilepic=profilepic).save() 
        return redirect('manager_list') 
    return render(request,'manager_register.html')

def manager_login(request):
    if request.session.get('manager_email'):
        return redirect('man_index2')

    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            user = register_manager.objects.get(email=email)
            if password == password:
                request.session['manager_email'] = user.email
                request.session['manager_logged_in'] = True
                return redirect('man_index2')
            else:
                msg = "Invalid email or password."
                return render(request, 'manager_login.html', {"msg": msg})

        except register_manager.DoesNotExist:
            msg = "Invalid email or password."
            return render(request, 'manager_login.html', {"msg": msg})

    return render(request, 'manager_login.html')

def manager_profile(request):
    if 'manager_email' in request.session:
        mail = request.session['manager_email']
        try:
            user = register_manager.objects.get(email=mail)
            return render(request, 'manager_profile.html', {'user': user})
        except register_manager.DoesNotExist:
            return redirect('manager_login') 
    else:
        return redirect('manager_login')

def manager_edit(request,eid):
    edit=register_manager.objects.get(id=eid)
    if request.method=="POST":
        name=request.POST.get('firstname')
        age=request.POST.get('age')
        gender=request.POST.get('gender')
        email=request.POST.get('email')
        password=request.POST.get('password')
        image=request.FILES.get('profilepic')
        edit.firstname=name
        edit.age=age
        edit.gender=gender
        edit.email=email
        edit.password=password
        if image is not None:
            edit.profilepic=image
        im=edit.profilepic
        edit.profilepic=im
        edit.save()
        return redirect('manager_profile')
    return render(request,'manager_edit.html',{'edit':edit})

def manager_list(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')

    search_query = request.GET.get('search', '')
    if search_query:
        users = register_manager.objects.filter(
            firstname__icontains=search_query
        ) | register_manager.objects.filter(
            email__icontains=search_query
        )
    else:
        users = register_manager.objects.all()

    return render(request, 'manager_list.html', {'users': users, 'search_query': search_query})

def manager_delete(request, did):
    try:
        manager = register_manager.objects.get(id=did)
        manager.delete()
        messages.success(request, 'Manager deleted successfully.')
    except register_manager.DoesNotExist:
        messages.error(request, 'Manager not found.')

    return redirect('manager_list')

def contact(request):
    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        
        try:
            managers = register_manager.objects.all()  
            manager_emails = [manager.email for manager in managers if manager.email] 
            
            if not manager_emails:
                messages.error(request, "No manager emails are available.")
                return redirect('contact') 

            subject = f"Message from {name}"
            full_message = f"Name: {name}\nEmail: {email}\n\nMessage:\n{message}"
            send_mail(
                subject,
                full_message,
                'stockify404@gmail.com', 
                manager_emails,  
                fail_silently=False,
            )

            reply_subject = "Thank you for contacting Stockify"
            reply_message = (
                f"Dear {name},\n\n"
                f"Thank you for reaching out to us. Your message has been received, "
                f"and we will get back to you as soon as possible.\n\n"
                f"Your Message:\n{message}\n\n"
                f"Best regards,\nStockify Team"
            )
            send_mail(
                reply_subject,
                reply_message,
                'stockify404@gmail.com', 
                [email],  
                fail_silently=False,
            )

            messages.success(request, "Your message has been sent successfully!")
        except Exception as e:
            messages.error(request, f"An error occurred: {e}")

        return redirect('cust_main')  

    return render(request, 'contact.html')

def cust_reg(request):
    if request.method == 'POST':
        cust_name = request.POST.get('cust_name')
        phone = request.POST.get('phone')

        if cust_name and phone:
            if customer.objects.filter(phone=phone).exists():
                msg = "This phone number is already registered."
                return render(request, 'cust_reg.html', {"msg": msg})

            if customer.objects.filter(cust_name=cust_name).exists():
                msg = "This name is already taken."
                return render(request, 'cust_reg.html', {"msg": msg})

            new_customer = customer(cust_name=cust_name, phone=phone)
            new_customer.save()
            return redirect('cust_login')
        else:
            msg = "Please provide both name and phone."
            return render(request, 'cust_reg.html', {"msg": msg})
    
    return render(request, 'cust_reg.html')

        
def cust_login(request):
    if request.method == 'POST':
        cust_name = request.POST.get('cust_name')
        phone = request.POST.get('phone')

        if cust_name and phone:
            try:
                user = customer.objects.get(cust_name=cust_name, phone=phone)
                
                request.session['cust_name'] = user.cust_name
                request.session['phone'] = user.phone 
                
                next_page = request.GET.get('next', 'cust_main')
                return redirect(next_page)
            except customer.DoesNotExist:
                msg = "Invalid name or phone number"
                return render(request, 'cust_login.html', {"msg": msg})
        else:
            msg = "Please enter both name and phone number"
            return render(request, 'cust_login.html', {"msg": msg})

    return render(request, 'cust_login.html')

def cust_main(request):
    if 'phone' not in request.session:
        return redirect('cust_login') 
    return render(request, 'cust_main.html')

def logout_user(request):
    request.session.flush()
    return redirect('main_index')

def man_index2(request):
    if not request.session.get('manager_email'):
        return redirect('manager_login') 
    
    return render(request, 'man_index2.html')


def manager_logout(request):
    if 'manager_email' in request.session:
        del request.session['manager_email']
    
    logout(request)
    return redirect('main_index')

def man_userlist(request):
    if 'manager_email' not in request.session:
        return redirect('manager_login')

    if request.method == 'POST' and 'toggle_status' in request.POST:
        user_id = request.POST.get('user_id')
        user = get_object_or_404(registration, id=user_id)
        user.is_active = not user.is_active
        user.save()

    users = registration.objects.all()
    return render(request, 'man_userlist.html', {'users': users})


def delete_user(request,did):
    x=registration.objects.get(id=did)
    x.delete()
    return redirect('man_userlist')

def staff_index(request):
    if not request.session.get('staff_email'):
        return redirect('login')
    
    return render(request, 'staff_index.html')

def logout_view(request):
    if 'staff_email' in request.session:
        del request.session['staff_email'] 
    request.session.flush()  
    return redirect('main_index') 


def man_dash(request):
    if 'manager_email' not in request.session:
        return redirect('manager_login')

    low_stock_products = product.objects.filter(stock__lt=F('low_stock_threshold'))
    expiring_products = product.objects.filter(expire_date__lte=timezone.now() + timedelta(days=30))

    total_products = product.objects.count()
    low_stock_count = low_stock_products.count()
    expiring_count = expiring_products.count()
    stock_data = [product.stock for product in low_stock_products]  
    product_names = [product.product_name for product in low_stock_products]

    total_sales = Cart.objects.annotate(
        total_price=F('product__price') * F('quantity')
    ).aggregate(total_sales=Sum('total_price'))['total_sales']
    
    total_sales = total_sales if total_sales is not None else 0

    context = {
        'total_products': total_products,
        'low_stock_count':low_stock_count,
        'expiring_count': expiring_count,
        'low_stock_products': low_stock_products,
        'expiring_products': expiring_products,
        'stock_data': stock_data,
        'product_names': product_names,
        'total_sales': total_sales
    }

    return render(request, 'manager_dash.html', context)

def staff_dash(request):
    if not request.session.get('staff_email'):
        return redirect('login')
    
    # Existing queries for low stock, expiring products, etc.
    low_stock_products = product.objects.filter(stock__lt=F('low_stock_threshold'))
    low_stock_count = low_stock_products.count()
    expiring_count = product.objects.filter(expire_date__lte=timezone.now() + timedelta(days=30)).count()
    total_items_count = product.objects.count()
    stock_data = [product.stock for product in low_stock_products]
    product_names = [product.product_name for product in low_stock_products]

    # Monthly sales data (calculating total sales for each month)
    one_month_ago = timezone.now() - timedelta(days=30)
    monthly_sales_data = Cart.objects.filter(date__gte=one_month_ago) \
        .values('date') \
        .annotate(total_sales=Sum(F('quantity') * F('product__price'))) \
        .order_by('date')

    # Format the data for the chart
    sales_months = [sale['date'].strftime('%b %Y') for sale in monthly_sales_data]
    sales_amounts = [sale['total_sales'] for sale in monthly_sales_data]

    context = {
        'low_stock_count': low_stock_count,
        'expiring_count': expiring_count,
        'total_items_count': total_items_count,
        'low_stock_products': low_stock_products,
        'stock_data': stock_data,
        'product_names': product_names,
        'sales_months': sales_months,
        'sales_amounts': sales_amounts,
    }

    return render(request, 'staff_dash.html', context)

def product_add(request):
    if 'staff_email' not in request.session or not request.session.get('staff_logged_in'):
        return redirect('login') 

    today = date.today()

    if request.method == 'POST':
        product_name = request.POST.get('product_name')
        stock = request.POST.get('stock')  
        stock_unit = request.POST.get('stock_unit') 
        category = request.POST.get('category')
        price = request.POST.get('price')
        description = request.POST.get('description')
        expire_date = request.POST.get('expire_date')
        product_image = request.FILES.get('product_image')
        low_stock_threshold = request.POST.get('low_stock_threshold')

        try:
            stock = float(stock) 
        except ValueError:
            return render(request, 'product_add.html', {'error_message': 'Stock must be a valid number.'})

        try:
            price = float(price) 
        except ValueError:
            return render(request, 'product_add.html', {'error_message': 'Price must be a valid number.'})

        try:
            low_stock_threshold = int(low_stock_threshold) 
        except ValueError:
            return render(request, 'product_add.html', {'error_message': 'Low stock threshold must be an integer.'})
        
        if expire_date:
            try:
                expire_date = date.fromisoformat(expire_date)  
                if expire_date < today:
                    return render(request, 'product_add.html', {'error_message': "Expire date cannot be in the past. Please select today's date or later."})
            except ValueError:
                return render(request, 'product_add.html', {'error_message': 'Invalid expiration date format.'})
        else:
            expire_date = None  

        is_low_stock = stock < low_stock_threshold

        product_instance = product(
            product_name=product_name,
            stock=stock,
            stock_unit=stock_unit, 
            category=category,
            price=price,
            description=description,
            expire_date=expire_date,
            product_image=product_image,
            low_stock_threshold=low_stock_threshold
        )
        product_instance.save()  

        qr_data = f"Product Id: {product_instance.id}\nProduct Name: {product_name}\nStock: {stock} {stock_unit}\nCategory: {category}\nPrice: {price}\nDescription: {description}\nExpire Date: {expire_date if expire_date else 'N/A'}"
        img = qrcode.make(qr_data)

        qr_file_name = f"{product_name}_qr.png"
        qr_disk_path = os.path.join('D:\\qr\\', qr_file_name)  
        img.save(qr_disk_path)

        with open(qr_disk_path, 'rb') as qr_file:
            product_instance.qr_code.save(qr_file_name, File(qr_file))  

        product_instance.save() 

        return redirect('product_view')

    return render(request, 'product_add.html')

def product_view(request):
    if not request.session.get('staff_email', False):
        return redirect('login') 

    selected_category = request.GET.get('category', '')
    product_name = request.GET.get('product_name', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    stock_status = request.GET.get('stock_status', '')
    sort_by = request.GET.get('sort_by', '')

    products = product.objects.all()

    if selected_category:
        products = products.filter(category__icontains=selected_category)

    if product_name:
        products = products.filter(product_name__icontains=product_name)

    if min_price:
        try:
            min_price = float(min_price)
            products = products.filter(price__gte=min_price)
        except ValueError:
            pass 

    if max_price:
        try:
            max_price = float(max_price)
            products = products.filter(price__lte=max_price)
        except ValueError:
            pass  
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            products = products.filter(expire_date__gte=start_date)
        except ValueError:
            pass  
    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            products = products.filter(expire_date__lte=end_date)
        except ValueError:
            pass 
    if stock_status:
        if stock_status == 'low':
            products = products.filter(stock__lt=F('low_stock_threshold'))
        elif stock_status == 'in_stock':
            products = products.filter(stock__gte=1)
        elif stock_status == 'out_of_stock':
            products = products.filter(stock__lte=0)

    if sort_by:
        if sort_by == 'price_asc':
            products = products.order_by('price')
        elif sort_by == 'price_desc':
            products = products.order_by('-price')
        elif sort_by == 'date_newest':
            products = products.order_by('-expire_date')
        elif sort_by == 'date_oldest':
            products = products.order_by('expire_date')

    paginator = Paginator(products, 40)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = product.objects.values_list('category', flat=True).distinct()

    base_url = request.GET.copy()
    base_url.pop('page', None)

    return render(request, 'product_view.html', {
        'products': page_obj,  
        'categories': categories,  
        'selected_category': selected_category,
        'product_name': product_name,
        'min_price': min_price,
        'max_price': max_price,
        'start_date': start_date,
        'end_date': end_date,
        'stock_status': stock_status,
        'sort_by': sort_by,
        'pagination_url': base_url.urlencode(),
    })


def product_edit(request, eid):
    edit = get_object_or_404(product, id=eid)
    today = date.today() 
    if request.method == "POST":
        product_name = request.POST.get('product_name')
        stock = request.POST.get('stock')
        stock_unit = request.POST.get('stock_unit')
        category = request.POST.get('category')
        price = request.POST.get('price')
        try:
            price = float(price) if price else 0.0
        except ValueError:
            price = 0.0 
        description = request.POST.get('description')
        expire_date = request.POST.get('expire_date')
        product_image = request.FILES.get('product_image')
        low_stock_threshold = request.POST.get('low_stock_threshold')

        try:
            low_stock_threshold = int(low_stock_threshold) if low_stock_threshold else 0
        except ValueError:
            low_stock_threshold = 0 

        if expire_date:
            expire_date = date.fromisoformat(expire_date)  
            if expire_date < today: 
                expire_date = today
        else:
            expire_date = None 

        edit.product_name = product_name
        edit.stock = stock
        edit.stock_unit = stock_unit 
        edit.category = category
        edit.price = price
        edit.description = description
        edit.expire_date = expire_date
        edit.low_stock_threshold = low_stock_threshold  

        if product_image:
            edit.product_image = product_image

        qr_data = (
            f"Product Id: {eid}\n"
            f"Product Name: {product_name}\n"
            f"Stock: {stock} {stock_unit}\n"  
            f"Category: {category}\n"
            f"Price: {price}\n"
            f"Description: {description}\n"
            f"Expire Date: {expire_date if expire_date else 'None'}"
        )
        img = qrcode.make(qr_data)

        qr_file_name = f"{product_name}_qr.png"
        qr_disk_path = os.path.join('D:\\qr\\', qr_file_name) 

        img.save(qr_disk_path)

        with open(qr_disk_path, 'rb') as qr_file:
            edit.qr_code.save(qr_file_name, File(qr_file))  

        edit.save()
        return redirect('product_view')

    return render(request, 'product_edit.html', {'edit': edit})

def delete_product(request,did):
    x=product.objects.get(id=did)
    x.delete()
    return redirect('product_view')

def calender(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')
    return render(request,'calender.html')

def man_productview(request):
    if 'manager_email' not in request.session:
        return redirect('manager_login') 

    selected_category = request.GET.get('category', '')
    product_name = request.GET.get('product_name', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')
    stock_status = request.GET.get('stock_status', '')
    sort_by = request.GET.get('sort_by', '')

    manview = product.objects.all()

    if selected_category:
        manview = manview.filter(category__icontains=selected_category)

    if product_name:
        manview = manview.filter(product_name__icontains=product_name)

    if min_price:
        try:
            manview = manview.filter(price__gte=float(min_price))  
        except ValueError:
            pass 

    if max_price:
        try:
            manview = manview.filter(price__lte=float(max_price))  
        except ValueError:
            pass 

    if start_date:
        try:
            start_date_obj = datetime.strptime(start_date, '%Y-%m-%d')
            manview = manview.filter(expire_date__gte=start_date_obj)  
        except ValueError:
            pass  

    if end_date:
        try:
            end_date_obj = datetime.strptime(end_date, '%Y-%m-%d')
            manview = manview.filter(expire_date__lte=end_date_obj)  
        except ValueError:
            pass 

    if stock_status:
        if stock_status == 'low':
            manview = manview.filter(stock__lt=F('low_stock_threshold')) 
        elif stock_status == 'in_stock':
            manview = manview.filter(stock__gte=F('low_stock_threshold'))  
        elif stock_status == 'out_of_stock':
            manview = manview.filter(stock=0)  

    if sort_by:
        if sort_by == 'price_asc':
            manview = manview.order_by('price')
        elif sort_by == 'price_desc':
            manview = manview.order_by('-price')
        elif sort_by == 'date_newest':
            manview = manview.order_by('-expire_date')
        elif sort_by == 'date_oldest':
            manview = manview.order_by('expire_date')

    paginator = Paginator(manview, 40)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = product.objects.values_list('category', flat=True).distinct()

    return render(request, 'man_productview.html', {
        'manview': page_obj,
        'categories': categories,
        'selected_category': selected_category,
        'product_name': product_name,
        'min_price': min_price,
        'max_price': max_price,
        'start_date': start_date,
        'end_date': end_date,
        'stock_status': stock_status,
        'sort_by': sort_by,
    })

def man_productedit(request, eid):
    if 'manager_email' not in request.session:
        return redirect('manager_login') 
    manedit = get_object_or_404(product, id=eid)
    today = date.today()

    if request.method == "POST":
        product_name = request.POST.get('product_name')
        stock = request.POST.get('stock')
        stock_unit = request.POST.get('stock_unit')
        category = request.POST.get('category')
        price = request.POST.get('price')
        description = request.POST.get('description')
        expire_date = request.POST.get('expire_date')
        product_image = request.FILES.get('product_image')
        low_stock_threshold = request.POST.get('low_stock_threshold')
        try:
            price = float(price) if price else 0.0
        except ValueError:
            price = 0.0 

        try:
            stock = int(stock) if stock else manedit.stock 
        except ValueError:
            stock = manedit.stock  
        try:
            low_stock_threshold = int(low_stock_threshold) if low_stock_threshold else 10
        except ValueError:
            low_stock_threshold = 10 

        if expire_date:
            try:
                expire_date = date.fromisoformat(expire_date)  
                if expire_date < today:
                    expire_date = today 
            except ValueError:
                expire_date = None  
        else:
            expire_date = None

        manedit.product_name = product_name
        manedit.stock = stock
        manedit.stock_unit = stock_unit
        manedit.category = category
        manedit.price = price
        manedit.description = description
        manedit.expire_date = expire_date
        manedit.low_stock_threshold = low_stock_threshold

        if product_image:
            manedit.product_image = product_image

        qr_data = f"Product Id: {eid}\nProduct Name: {product_name}\nStock: {stock} {stock_unit}\nCategory: {category}\nPrice: ₹{price}\nDescription: {description}\nExpire Date: {expire_date if expire_date else 'None'}"
        img = qrcode.make(qr_data)

        qr_file_name = f"{product_name}_qr.png"
        qr_disk_path = os.path.join('D:', 'qr', qr_file_name)  

        img.save(qr_disk_path)

        with open(qr_disk_path, 'rb') as qr_file:
            manedit.qr_code.save(qr_file_name, File(qr_file))

        manedit.save()

        return redirect('man_productview')

    return render(request, 'man_productedit.html', {'manedit': manedit})


def man_deleteproduct(request,did):
    x=product.objects.get(id=did)
    x.delete()
    return redirect('man_productview')

def qr_camera(request):
    if 'phone' not in request.session:
        return redirect('cust_login')
    return render(request,'qr_camera.html')

import logging

logger = logging.getLogger(__name__)

def get_product_details(request, product_id):
    try:
        product_obj = product.objects.get(id=product_id) 
        
        product_data = {
            'product_name': product_obj.product_name,
            'price': product_obj.price,
            'expire_date': product_obj.expire_date.strftime('%Y-%m-%d') if product_obj.expire_date else None,
            'description': product_obj.description,
            'category': product_obj.category,
            'image': product_obj.product_image.url if product_obj.product_image else None,  
        }
        
        return JsonResponse({'success': True, 'product': product_data})

    except product.DoesNotExist:
        logger.error(f"Product with ID {product_id} not found")
        return JsonResponse({'success': False, 'message': 'Product not found'})
    
    except Exception as e:
        logger.error(f"Error fetching product details for ID {product_id}: {e}")
        return JsonResponse({'success': False, 'message': 'An error occurred'})

from django.views.decorators.csrf import csrf_exempt
import json
from . import models
import logging

logger = logging.getLogger(__name__)

@csrf_exempt
def add_to_cart(request):
    if request.method == 'POST':
        cust_name = request.session.get('cust_name')

        if not cust_name:
            return JsonResponse({'success': False, 'message': 'User not logged in'})

        try:
            user = models.customer.objects.get(cust_name=cust_name)

            try:
                payload = json.loads(request.body)
                scanned_products = payload.get('products', [])
            except json.JSONDecodeError:
                return JsonResponse({'success': False, 'message': 'Invalid JSON payload'})

            if not isinstance(scanned_products, list) or not scanned_products:
                return JsonResponse({'success': False, 'message': 'Invalid or empty product data'})

            for item in scanned_products:
                product_id = item.get('productId')
                quantity = item.get('quantity', 1)

                if not isinstance(quantity, int) or quantity <= 0:
                    return JsonResponse({'success': False, 'message': 'Invalid quantity'})

                try:
                    product = models.product.objects.get(id=product_id)

                    if product.stock >= quantity:
                        product.stock -= quantity
                        product.save()

                        # Get current date
                        current_date = timezone.localdate()

                        # Create a new cart entry for the product and user for today
                        cart_item, created = models.Cart.objects.get_or_create(user=user, product=product, date=current_date)

                        if not created:
                            cart_item.quantity += quantity
                        else:
                            cart_item.quantity = quantity

                        cart_item.save() 
                    else:
                        return JsonResponse({'success': False, 'message': f'Not enough stock for {product.product_name}'})

                except models.product.DoesNotExist:
                    return JsonResponse({'success': False, 'message': f'Product ID {product_id} not found'})

            return JsonResponse({'success': True, 'message': 'All products added to cart'})
        except models.customer.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'User not found'})

    return JsonResponse({'success': False, 'message': 'Invalid request method'})


def generate_pdf(request):
    from .models import product
    low_stock_products = product.objects.all()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="low_stock_products.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 16)
    p.drawString(200, height - 40, "Products with Stock ")

    p.setFont("Helvetica-Bold", 12)
    p.drawString(30, height - 80, "Product Name")
    p.drawString(300, height - 80, "Category")
    p.drawString(400, height - 80, "Price")
    p.drawString(500, height - 80, "Stock Count")

    y_position = height - 100
    p.setFont("Helvetica", 10)

    if low_stock_products.exists():  
        for product in low_stock_products:
            y_position -= 20
            p.drawString(30, y_position, product.product_name or "")
            p.drawString(300, y_position, product.category or "")
            p.drawString(400, y_position, str(product.price or ""))
            p.drawString(500, y_position, str(product.stock or ""))

            if y_position < 50:
                p.showPage()
                p.setFont("Helvetica-Bold", 16)
                p.drawString(200, height - 40, "Products with Stock ")
                y_position = height - 80
                p.setFont("Helvetica-Bold", 12)
                p.drawString(30, y_position, "Product Name")
                p.drawString(300, y_position, "Category")
                p.drawString(400, y_position, "Price")
                p.drawString(500, y_position, "Stock Count")
                y_position -= 20
    else:
        p.setFont("Helvetica", 12)
        p.drawString(30, height - 100, "No products found with stock less than 10")
    p.showPage()
    p.save()

    return response

def generate_pdf1(request):
    low_stock_products = product.objects.filter(stock__lt=F('low_stock_threshold'))

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="low_stock_products.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 16)
    p.drawString(150, height - 40, "Products Below Low Stock Threshold")

    p.setFont("Helvetica-Bold", 12)
    p.drawString(30, height - 80, "Product Name")
    p.drawString(250, height - 80, "Category")
    p.drawString(400, height - 80, "Price")
    p.drawString(500, height - 80, "Stock Count")

    y_position = height - 100
    p.setFont("Helvetica", 10)

    if low_stock_products.exists():
        for prod in low_stock_products:  
            y_position -= 20
            p.drawString(30, y_position, prod.product_name or "")
            p.drawString(250, y_position, prod.category or "")
            p.drawString(400, y_position, str(prod.price or ""))
            p.drawString(500, y_position, str(prod.stock or ""))

            if y_position < 50:
                p.showPage()
                p.setFont("Helvetica-Bold", 16)
                p.drawString(150, height - 40, "Products Below Low Stock Threshold")
                y_position = height - 80
                p.setFont("Helvetica-Bold", 12)
                p.drawString(30, y_position, "Product Name")
                p.drawString(250, y_position, "Category")
                p.drawString(400, y_position, "Price")
                p.drawString(500, y_position, "Stock Count")
                y_position -= 20
    else:
        p.setFont("Helvetica", 12)
        p.drawString(30, height - 100, "No products found below the low stock threshold.")

    p.showPage()
    p.save()

    return response

def expiring_products_pdf(request):
    today = datetime.now().date()
    threshold_date = today + timedelta(days=30)  
    expiring_products = product.objects.filter(expire_date__lte=threshold_date)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'inline; filename="expiring_products.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 16)
    p.drawString(200, height - 40, "Expiring Products Report")

    p.setFont("Helvetica-Bold", 12)
    p.drawString(30, height - 80, "Product Name")
    p.drawString(250, height - 80, "Category")
    p.drawString(400, height - 80, "Expire Date")
    p.drawString(500, height - 80, "Stock")

    y_position = height - 100
    p.setFont("Helvetica", 10)

    if expiring_products.exists():
        for prod in expiring_products:
            y_position -= 20
            p.drawString(30, y_position, prod.product_name or "")
            p.drawString(250, y_position, prod.category or "")
            p.drawString(400, y_position, prod.expire_date.strftime("%Y-%m-%d") if prod.expire_date else "N/A")
            p.drawString(500, y_position, str(prod.stock or ""))

            if y_position < 50:
                p.showPage()
                y_position = height - 80
                p.setFont("Helvetica-Bold", 12)
                p.drawString(30, y_position, "Product Name")
                p.drawString(250, y_position, "Category")
                p.drawString(400, y_position, "Expire Date")
                p.drawString(500, y_position, "Stock")
                y_position -= 20
    else:
        p.setFont("Helvetica", 12)
        p.drawString(30, y_position, "No products are expiring soon.")

    p.showPage()
    p.save()

    return response

def expiring_products_view(request):
    if not request.session.get('staff_email'):  
        return redirect('login') 

    today = datetime.now().date()
    threshold_date = today + timedelta(days=30) 

    expiring_products = product.objects.filter(expire_date__lte=threshold_date)

    context = {
        'expiring_products': expiring_products,
        'today': today,
        'threshold_date': threshold_date,
    }
    return render(request, 'expiring_products.html', context)

def alerts_view(request):
    if not request.session.get('staff_email'):  
        return redirect('login') 

    today = datetime.now().date()
    expiring_threshold_date = today + timedelta(days=30)  

    low_stock_products = product.objects.filter(stock__lte=F('low_stock_threshold'))

    expiring_products = product.objects.filter(expire_date__lte=expiring_threshold_date).exclude(expire_date__isnull=True)

    alerts = []

    if low_stock_products.exists():
        alerts.append({
            'type': 'warning',
            'message': f'{low_stock_products.count()} products are low on stock.',
            'icon': 'ti ti-alert-circle'
        })

    if expiring_products.exists():
        alerts.append({
            'type': 'danger',
            'message': f'{expiring_products.count()} products are expiring soon.',
            'icon': 'ti ti-calendar-minus'
        })

    low_stock_paginator = Paginator(low_stock_products, 20)
    expiring_paginator = Paginator(expiring_products, 20)

    low_stock_page_number = request.GET.get('low_stock_page')
    expiring_page_number = request.GET.get('expiring_page')

    low_stock_page_obj = low_stock_paginator.get_page(low_stock_page_number)
    expiring_page_obj = expiring_paginator.get_page(expiring_page_number)

    context = {
        'alerts': alerts,
        'low_stock_products': low_stock_page_obj,
        'expiring_products': expiring_page_obj,
        'today': today,
        'expiring_threshold_date': expiring_threshold_date,
    }

    return render(request, 'alerts.html', context)


def admin_alert(request):
    if not request.session.get('is_admin_logged_in'):
        return redirect('admin_log')

    today = datetime.now().date()
    expiring_threshold_date = today + timedelta(days=30)  

    low_stock_products = product.objects.filter(stock__lte=F('low_stock_threshold'))

    expiring_products = product.objects.filter(expire_date__lte=expiring_threshold_date)

    context = {
        'low_stock_products': low_stock_products,
        'expiring_products': expiring_products,
        'today': today,
        'expiring_threshold_date': expiring_threshold_date,
    }
    return render(request, 'admin_alert.html', context)

def man_alert(request):
    if 'manager_email' not in request.session:
        return redirect('manager_login')

    today = datetime.now().date()
    expiring_threshold_date = today + timedelta(days=30)
    low_stock_products = product.objects.filter(stock__lte=F('low_stock_threshold'))
    expiring_products = product.objects.filter(expire_date__lte=expiring_threshold_date)
    context = {
        'low_stock_products': low_stock_products,
        'expiring_products': expiring_products,
        'today': today,
        'expiring_threshold_date': expiring_threshold_date,
    }

    return render(request, 'man_alert.html', context)

def man_expireview(request):
    if 'manager_email' not in request.session:
        return redirect('manager_login') 

    today = datetime.now().date()
    threshold_date = today + timedelta(days=30)

    expiring_products = product.objects.filter(expire_date__lte=threshold_date)

    context = {
        'expiring_products': expiring_products,
        'today': today,
        'threshold_date': threshold_date,
    }

    return render(request, 'man_expireview.html', context)


# Update Quantity View
def update_quantity(request, cart_detail_id):
    if not request.session.get('staff_email'):
        return redirect('login')

    cart_item = get_object_or_404(Cart, id=cart_detail_id)
    product = cart_item.product  # Get the related product

    if request.method == 'POST':
        new_quantity = request.POST.get('quantity')

        if new_quantity and new_quantity.isdigit() and int(new_quantity) > 0:
            new_quantity = int(new_quantity)

            # Check if there's enough stock to update the cart
            if new_quantity > product.stock:
                messages.error(request, 'Cannot update quantity. Not enough stock available.')
            else:
                # Calculate the difference between the old and new quantity
                quantity_diff = new_quantity - cart_item.quantity

                # Update the cart quantity
                cart_item.quantity = new_quantity
                cart_item.save()

                # Update product stock based on the quantity difference
                product.stock -= quantity_diff
                product.save()

                messages.success(request, 'Quantity updated successfully.')
        else:
            messages.error(request, 'Invalid quantity entered. Please enter a positive integer.')

    return redirect('cart_for_user', id=cart_item.user.id)


# Remove Product View
def remove_from_cart(request, cart_detail_id):
    if not request.session.get('staff_email'):
        return redirect('login')

    cart_item = get_object_or_404(Cart, id=cart_detail_id)
    product = cart_item.product  # Get the related product

    # Store the quantity to be added back to the stock
    quantity_to_add_back = cart_item.quantity

    # Remove the cart item
    cart_item.delete()

    # Add the quantity back to the product stock
    product.stock += quantity_to_add_back
    if product.stock < 0:
        product.stock = 0  # Prevent stock from going negative
    product.save()

    messages.success(request, 'Product removed from the cart and stock updated.')

    return redirect('cart_for_user', id=cart_item.user.id)

# Main Cart List View (for both general and specific user views)
def cart_list(request, id=None):
    if not request.session.get('staff_email'):
        return redirect('login')

    today = timezone.now().date()  # Get today's date
    selected_date = request.GET.get('date', today)  # Default to today if no date is selected
    search_query = request.GET.get('search_query', '').strip()  # Get search query from the form

    # If there's a customer ID, show their cart details
    if id:
        user = get_object_or_404(customer, id=id)
        cart_items = Cart.objects.filter(user=user, created_at__date=selected_date)
        cart_details = []
        for item in cart_items:
            product_obj = item.product
            total_price = product_obj.price * item.quantity
            cart_details.append({
                'product': product_obj,
                'quantity': item.quantity,
                'total_price': total_price,
                'date': item.date,
                'id': item.id  # Ensure we include the cart item ID
            })

        return render(request, 'cart_list.html', {
            'cart_details': cart_details,
            'user': user,
            'selected_date': selected_date,
            'today': today,
        })

    else:
        # Filter customers who have made purchases on the selected date
        cart_items_on_date = Cart.objects.filter(created_at__date=selected_date)
        users = customer.objects.filter(cart__in=cart_items_on_date).distinct()

        # If there's a search query, filter customers by name or phone
        if search_query:
            users = users.filter(
                Q(cust_name__icontains=search_query) | Q(phone__icontains=search_query)
            )

        return render(request, 'cart_list.html', {
            'users': users,
            'selected_date': selected_date,
            'today': today,
        })

from xhtml2pdf import pisa
from django.template.loader import render_to_string
import pytz

def generate_bill(request, user_id):
    user = get_object_or_404(customer, id=user_id)

    selected_date = request.GET.get('date', timezone.now().date())  
    cart_items = Cart.objects.filter(user=user, created_at__date=selected_date)

    if not cart_items:
        return HttpResponse("No cart items found for the selected date.", status=404)

    for item in cart_items:
        item.total_price = item.product.price * item.quantity

    grand_total = sum(item.total_price for item in cart_items)

    india_timezone = pytz.timezone('Asia/Kolkata')
    current_time_ist = timezone.now().astimezone(india_timezone)  

    current_time = current_time_ist.strftime('%I:%M:%S %p')  
    html_content = render_to_string('bill_template.html', {
        'user': user,
        'cart_items': cart_items,
        'grand_total': grand_total,
        'selected_date': selected_date,
        'current_time': current_time, 
    })

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="bill_{user.cust_name}_{selected_date}.pdf"'

    pisa_status = pisa.CreatePDF(html_content, dest=response)

    if pisa_status.err:
        return HttpResponse('Error generating PDF', status=500)

    return response

def expiring(request, product_id):
    if 'staff_email' not in request.session:
        return redirect('login')

    product_instance = get_object_or_404(product, id=product_id)
    
    current_date = timezone.now().date()

    threshold_date = current_date + timedelta(days=30)  

    if product_instance.expire_date <= threshold_date:
        managers = register_manager.objects.all()
        email_recipients = [manager.email for manager in managers if manager.email]

        subject = f"Expiring Product Alert: {product_instance.product_name}"
        message = f"Reminder: The product '{product_instance.product_name}' will expire on {product_instance.expire_date}. Please take necessary actions."
        from_email = settings.EMAIL_HOST_USER  

        send_mail(subject, message, from_email, email_recipients)

        messages.success(request, 'Expiry email sent successfully!')
    
    return redirect('expiring_products')

def customer_list(request):
    search_query = request.GET.get('search', '')
    
    # Filter customers by name or phone number if search_query is provided
    if search_query:
        customers = customer.objects.filter(cust_name__icontains=search_query) | customer.objects.filter(phone__icontains=search_query)
    else:
        customers = customer.objects.all()

    return render(request, 'customer_list.html', {'customers': customers, 'search_query': search_query})

def delete_customer(request, id):
    customer = models.customer.objects.get(id=id)
    customer.delete()
    return redirect('customer_list')