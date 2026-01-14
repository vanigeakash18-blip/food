from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import FoodItem, Cart, CartItem

def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')

        # Validation
        if not username or not email or not password or not password_confirm:
            messages.error(request, 'All fields are required!')
            return render(request, 'food/register.html')

        if password != password_confirm:
            messages.error(request, 'Passwords do not match!')
            return render(request, 'food/register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return render(request, 'food/register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered!')
            return render(request, 'food/register.html')

        if len(password) < 6:
            messages.error(request, 'Password must be at least 6 characters long!')
            return render(request, 'food/register.html')

        # Create user
        try:
            user = User.objects.create_user(username=username, email=email, password=password)
            user.save()
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
        except Exception as e:
            messages.error(request, f'Error during registration: {str(e)}')
            return render(request, 'food/register.html')

    return render(request, 'food/register.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        if not username or not password:
            messages.error(request, 'Username and password are required!')
            return render(request, 'food/login.html')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome, {username}!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password!')
            return render(request, 'food/login.html')

    return render(request, 'food/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully!')
    return redirect('login')

@login_required(login_url='login')
def home(request):
    foods = FoodItem.objects.all()
    try:
        cart = Cart.objects.get(user=request.user)
        cart_count = cart.items.count()
    except Cart.DoesNotExist:
        cart_count = 0
    
    context = {
        'foods': foods,
        'cart_count': cart_count
    }
    return render(request, 'food/home.html', context)

@login_required(login_url='login')
def add_food(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        price = request.POST.get('price')

        # Validation
        if not name or not description or not price:
            messages.error(request, 'All fields are required!')
            return render(request, 'food/add_food.html')

        try:
            price = float(price)
            if price <= 0:
                messages.error(request, 'Price must be greater than 0!')
                return render(request, 'food/add_food.html')
        except ValueError:
            messages.error(request, 'Price must be a valid number!')
            return render(request, 'food/add_food.html')

        if len(name) < 3:
            messages.error(request, 'Food name must be at least 3 characters long!')
            return render(request, 'food/add_food.html')

        if len(description) < 10:
            messages.error(request, 'Description must be at least 10 characters long!')
            return render(request, 'food/add_food.html')

        try:
            food = FoodItem.objects.create(
                name=name,
                description=description,
                price=price
            )
            messages.success(request, f'Food "{name}" added successfully!')
            return redirect('home')
        except Exception as e:
            messages.error(request, f'Error adding food: {str(e)}')
            return render(request, 'food/add_food.html')

    return render(request, 'food/add_food.html')

@login_required(login_url='login')
def add_to_cart(request, food_id):
    food = get_object_or_404(FoodItem, id=food_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    
    cart_item, item_created = CartItem.objects.get_or_create(cart=cart, food=food)
    if not item_created:
        cart_item.quantity += 1
        cart_item.save()
    
    messages.success(request, f'{food.name} added to cart!')
    return redirect('home')

@login_required(login_url='login')
def view_cart(request):
    try:
        cart = Cart.objects.get(user=request.user)
        items = cart.items.all()
    except Cart.DoesNotExist:
        items = []
    
    total = sum(item.food.price * item.quantity for item in items)
    context = {'items': items, 'total': total}
    return render(request, 'food/cart.html', context)

@login_required(login_url='login')
def remove_from_cart(request, cart_item_id):
    cart_item = get_object_or_404(CartItem, id=cart_item_id)
    if cart_item.cart.user == request.user:
        food_name = cart_item.food.name
        cart_item.delete()
        messages.success(request, f'{food_name} removed from cart!')
    return redirect('view_cart')

@login_required(login_url='login')
def payment(request):
    try:
        cart = Cart.objects.get(user=request.user)
        items = cart.items.all()
    except Cart.DoesNotExist:
        items = []
    
    if not items:
        messages.warning(request, 'Your cart is empty! Add items first.')
        return redirect('home')
    
    total = sum(item.food.price * item.quantity for item in items)
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        
        if not payment_method:
            messages.error(request, 'Please select a payment method!')
            return render(request, 'food/payment.html', {'items': items, 'total': total})
        
        # Process payment
        messages.success(request, f'Payment of ₹{total|floatformat:0} completed successfully via {payment_method}!')
        
        # Clear cart after successful payment
        cart.delete()
        
        return redirect('order_success')
    
    context = {'items': items, 'total': total}
    return render(request, 'food/payment.html', context)

@login_required(login_url='login')
def order_success(request):
    return render(request, 'food/order_success.html')