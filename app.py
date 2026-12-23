import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, current_user, logout_user
from models import db, User, Customer, Order # Note: ProductPrice is no longer needed
from datetime import date
from flask_bcrypt import Bcrypt

app = Flask(__name__)
bcrypt = Bcrypt(app)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'k3y_bak3ry_injera_2026_safe'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'bakery.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- HELPER FUNCTIONS ---
def calculate_order_money(orders):
    """
    Calculates total money based on the specific prices 
    assigned to the Customer who placed the order.
    """
    for o in orders:
        cust = o.customer
        unit_price = 0.0
        
        # Logic to pick the right price from the customer's profile
        if o.grade == 'Grade 1':
            unit_price = cust.price_g1_packed if o.packaging == 'Packed' else cust.price_g1_unpacked
        elif o.grade == 'Grade 2':
            unit_price = cust.price_g2_packed if o.packaging == 'Packed' else cust.price_g2_unpacked
        elif o.grade == 'Darkosh':
            unit_price = cust.price_darkosh
            
        o.total_money = (o.delivered_qty or 0) * unit_price
    db.session.commit()

# --- LOGIN/LOGOUT ---
@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            role = user.role.strip().lower()
            if role == 'admin': return redirect(url_for('admin_dashboard'))
            if role == 'supervisor': return redirect(url_for('supervisor_dashboard'))
            if role == 'driver': return redirect(url_for('driver_dashboard'))
            if role == 'finance': return redirect(url_for('finance_dashboard'))
        else:
            flash("Invalid username or password", "danger")
                
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- SUPERVISOR ---
@app.route('/supervisor')
@login_required
def supervisor_dashboard():
    search_name = request.args.get('search_name', '')
    search_date = request.args.get('search_date', '')
    
    query = Order.query.join(Customer)
    if search_name:
        query = query.filter(Customer.name.contains(search_name))
    if search_date:
        query = query.filter(db.func.date(Order.date) == search_date)

    all_orders = query.all()
    summary = {}
    totals = {
        'g1_p_w': 0, 'g1_p_d': 0, 'g1_b_w': 0, 'g1_b_d': 0,
        'g2_p_w': 0, 'g2_p_d': 0, 'g2_b_w': 0, 'g2_b_d': 0,
        'dk_w': 0.0, 'dk_d': 0.0
    }

    for o in all_orders:
        c_name = o.customer.name
        if c_name not in summary:
            summary[c_name] = {
                'g1_p_w': 0, 'g1_p_d': 0, 'g1_b_w': 0, 'g1_b_d': 0,
                'g2_p_w': 0, 'g2_p_d': 0, 'g2_b_w': 0, 'g2_b_d': 0,
                'dk_w': 0.0, 'dk_d': 0.0, 'status': o.status
            }
        
        if o.grade == 'Darkosh':
            key = 'dk' + ('_w' if o.color == 'White' else '_d')
        else:
            g_prefix = 'g1' if o.grade == 'Grade 1' else 'g2'
            p_prefix = 'p' if o.packaging == 'Packed' else 'b'
            key = f"{g_prefix}_{p_prefix}_{'w' if o.color == 'White' else 'd'}"
        
        if key in summary[c_name]:
            summary[c_name][key] += o.quantity_ordered
            totals[key] += o.quantity_ordered
            
        if o.status == 'Pending':
            summary[c_name]['status'] = 'Pending'

    return render_template('supervisor.html', summary=summary, totals=totals, 
                           customers=Customer.query.all(), 
                           drivers=User.query.filter_by(role='Driver').all(),
                           search_name=search_name, search_date=search_date)

@app.route('/create_order', methods=['POST'])
@login_required
def create_order():
    o = Order()
    o.customer_id = request.form.get('customer_id')
    o.driver_id = request.form.get('driver_id')
    o.grade = request.form.get('grade')
    o.color = request.form.get('color')
    o.packaging = 'N/A' if o.grade == 'Darkosh' else request.form.get('packaging')
    o.quantity_ordered = float(request.form.get('quantity', 0))
    db.session.add(o)
    db.session.commit()
    return redirect(url_for('supervisor_dashboard'))

# --- DRIVER ---
@app.route('/driver')
@login_required
def driver_dashboard():
    raw_orders = Order.query.filter_by(driver_id=current_user.id, status='Pending').all()
    stops = {}
    for o in raw_orders:
        if o.customer_id not in stops:
            stops[o.customer_id] = {'info': o.customer, 'orders_list': []}
        stops[o.customer_id]['orders_list'].append(o)
    return render_template('driver.html', stops=stops)

@app.route('/complete_delivery/<int:customer_id>', methods=['POST'])
@login_required
def complete_delivery(customer_id):
    orders = Order.query.filter_by(customer_id=customer_id, driver_id=current_user.id, status='Pending').all()
    v_no = request.form.get('voucher_no')
    
    for o in orders:
        ret_qty = float(request.form.get(f'return_qty_{o.id}', 0))
        o.voucher_no = v_no
        o.return_qty = ret_qty
        o.delivered_qty = max(0, o.quantity_ordered - ret_qty)
        o.status = 'Delivered'
    
    db.session.commit()
    calculate_order_money(orders)
    return redirect(url_for('driver_dashboard'))

# --- FINANCE ---
@app.route('/finance')
@login_required
def finance_dashboard():
    search_voucher = request.args.get('search_voucher', '')
    search_date = request.args.get('search_date', '')
    
    query = Order.query.filter_by(status='Delivered')
    if search_voucher:
        query = query.filter(Order.voucher_no.contains(search_voucher))
    if search_date:
        query = query.filter(db.func.date(Order.date) == search_date)

    all_delivered = query.order_by(Order.date.desc()).all()
    total_net_sold = sum(o.delivered_qty for o in all_delivered if o.delivered_qty)

    return render_template('finance.html', delivered_orders=all_delivered, 
                           total_net_sold=total_net_sold,
                           search_voucher=search_voucher, search_date=search_date)

# --- ADMIN ---
@app.route('/admin_dashboard')
@login_required
def admin_dashboard():
    if current_user.role.strip().lower() != 'admin': return "Access Denied", 403

    search_date = request.args.get('search_date', '')
    search_voucher = request.args.get('search_voucher', '')
    
    query = Order.query.join(Customer)
    if search_date:
        query = query.filter(db.func.date(Order.date) == search_date)
    if search_voucher:
        query = query.filter(Order.voucher_no.contains(search_voucher))
    
    all_orders = query.order_by(Order.date.desc()).all()
    total_revenue = sum(o.total_money for o in all_orders if o.total_money)
    
    unpaid_total = db.session.query(db.func.sum(Order.total_money)).filter(Order.payment_status == 'Unpaid').scalar() or 0
    total_out_today = db.session.query(db.func.sum(Order.quantity_ordered)).filter(
        db.func.date(Order.date) == date.today()
    ).scalar() or 0

    raw_summary = db.session.query(
        Order.grade, Order.color, Order.packaging, 
        db.func.sum(Order.quantity_ordered).label('total')
    ).filter(Order.status == 'Pending').group_by(Order.grade, Order.color, Order.packaging).all()
    
    return render_template('admin.html', 
                           orders=all_orders,
                           total_revenue=total_revenue, 
                           unpaid_total=unpaid_total, 
                           summary_data=raw_summary, 
                           supervisors=User.query.filter_by(role='Supervisor').all(), 
                           customers=Customer.query.all(),
                           search_date=search_date,
                           search_voucher=search_voucher,
                           total_out_today=total_out_today)

@app.route('/admin/add_customer', methods=['POST'])
@login_required
def admin_add_customer():
    if current_user.role.strip().lower() == 'admin':
        # Admin now sets individual prices during customer creation
        name = request.form.get('name').strip()
        
        # --- DUPLICATE CHECK ---
        existing_customer = Customer.query.filter_by(name=name).first()
        if existing_customer:
            flash(f'Error: A customer named "{name}" already exists!', 'danger')
            return redirect(url_for('admin_dashboard'))
        # -----------------------
        new_cust = Customer(
            name=request.form.get('name'),
            location=request.form.get('location'),
            phone=request.form.get('phone'),
            map_link=request.form.get('map_link'),
            price_g1_packed=float(request.form.get('price_g1_p', 0)),
            price_g1_unpacked=float(request.form.get('price_g1_u', 0)),
            price_g2_packed=float(request.form.get('price_g2_p', 0)),
            price_g2_unpacked=float(request.form.get('price_g2_u', 0)),
            price_darkosh=float(request.form.get('price_dk', 0))
        )
        db.session.add(new_cust)
        db.session.commit()
        flash(f'Customer "{new_cust.name}" registered with custom pricing!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/finance/mark_paid/<int:order_id>', methods=['POST'])
@login_required
def mark_paid(order_id):
    if current_user.role.strip().lower() in ['finance', 'admin']:
        order = Order.query.get_or_404(order_id)
        order.payment_status = 'Paid'
        db.session.commit()
    return redirect(request.referrer)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=False)