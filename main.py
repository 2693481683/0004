import sys
from datetime import datetime, timedelta
from flask import Flask
from database import create_app
from models import db, User, Venue, EquipmentCategory, Equipment, Reservation, OverduePenalty, DamageCompensation
from services.user_service import UserService
from services.equipment_service import EquipmentService
from services.purchase_service import PurchaseService
from services.borrow_service import BorrowService
from services.repair_service import RepairService, ScrapService
from services.inventory_service import InventoryService
from services.maintenance_service import MaintenanceService
from services.reminder_service import ReminderService
from services.reservation_service import ReservationService
from services.penalty_service import PenaltyService
from services.traceability_service import TraceabilityService
from services.inventory_alert_service import InventoryAlertService
from services.report_service import ReportService, EXCEL_AVAILABLE
from services.venue_service import VenueService

current_user = None
app = None

def clear_screen():
    import os
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(title):
    print("\n" + "="*60)
    print(f"{' ' * ((60 - len(title)) // 2)}{title}")
    print("="*60 + "\n")

def print_menu(options):
    for i, option in enumerate(options, 1):
        print(f"{i}. {option}")
    print("0. 返回上一级\n")

def get_user_choice(max_choice):
    while True:
        try:
            choice = int(input("请输入选项编号: "))
            if 0 <= choice <= max_choice:
                return choice
            else:
                print(f"请输入 0 到 {max_choice} 之间的数字")
        except ValueError:
            print("请输入有效的数字")

def login():
    global current_user
    print_header("用户登录")
    
    username = input("用户名: ")
    password = input("密码: ")
    
    user, message = UserService.authenticate(username, password)
    if user:
        current_user = user
        print(f"\n登录成功！欢迎, {user.name} ({get_role_name(user.role)})")
        return True
    else:
        print(f"\n登录失败: {message}")
        return False

def get_role_name(role):
    role_names = {
        'super_admin': '超级管理员',
        'venue_admin': '场馆管理员',
        'teacher': '体育教师',
        'student': '学生用户',
        'repair_staff': '维修人员',
        'admin': '系统管理员',
        'manager': '场馆管理员'
    }
    return role_names.get(role, role)

def init_demo_data():
    print("\n正在初始化演示数据...")
    
    super_admin = User(
        username='super_admin',
        password='pbkdf2:sha256:260000$Ih6JqQyJ$b7f5a9d4e3c2b1a0',
        name='超级管理员',
        role='super_admin',
        email='super_admin@gym.com',
        is_active=True
    )
    db.session.add(super_admin)
    
    venue_admin = User(
        username='venue_admin',
        password='pbkdf2:sha256:260000$Ih6JqQyJ$b7f5a9d4e3c2b1a0',
        name='张馆长',
        role='venue_admin',
        email='venue_admin@gym.com',
        is_active=True
    )
    db.session.add(venue_admin)
    
    teacher = User(
        username='teacher',
        password='pbkdf2:sha256:260000$Ih6JqQyJ$b7f5a9d4e3c2b1a0',
        name='李老师',
        role='teacher',
        email='teacher@gym.com',
        teacher_id='T2024001',
        department='体育教研室',
        is_active=True
    )
    db.session.add(teacher)
    
    student = User(
        username='student',
        password='pbkdf2:sha256:260000$Ih6JqQyJ$b7f5a9d4e3c2b1a0',
        name='王同学',
        role='student',
        email='student@gym.com',
        student_id='S2024001',
        department='计算机学院',
        is_active=True
    )
    db.session.add(student)
    
    repair_staff = User(
        username='repair_staff',
        password='pbkdf2:sha256:260000$Ih6JqQyJ$b7f5a9d4e3c2b1a0',
        name='赵维修',
        role='repair_staff',
        email='repair_staff@gym.com',
        is_active=True
    )
    db.session.add(repair_staff)
    db.session.commit()
    
    venue = Venue(
        name='主体育馆',
        location='学校东区',
        manager_id=venue_admin.id,
        annual_budget=100000.0,
        used_budget=0.0,
        capacity=200,
        open_time_start='08:00',
        open_time_end='22:00',
        open_days='1,2,3,4,5,6,7',
        is_active=True
    )
    db.session.add(venue)
    
    venue2 = Venue(
        name='羽毛球馆',
        location='学校西区',
        manager_id=venue_admin.id,
        annual_budget=50000.0,
        used_budget=0.0,
        capacity=50,
        open_time_start='09:00',
        open_time_end='21:00',
        open_days='1,2,3,4,5,6,7',
        is_active=True
    )
    db.session.add(venue2)
    
    venue3 = Venue(
        name='田径场',
        location='学校南区',
        manager_id=venue_admin.id,
        annual_budget=30000.0,
        used_budget=0.0,
        capacity=500,
        open_time_start='06:00',
        open_time_end='22:00',
        open_days='1,2,3,4,5,6,7',
        is_active=True
    )
    db.session.add(venue3)
    db.session.commit()
    
    cat1 = EquipmentCategory(
        name='篮球',
        main_category='球类',
        durability_type='consumable',
        description='篮球器材',
        inspection_cycle_days=30,
        lifespan_months=24,
        max_borrow_days=7,
        deposit_required=50.0,
        is_consumable=True,
        inventory_warning_threshold=5
    )
    db.session.add(cat1)
    
    cat2 = EquipmentCategory(
        name='跑步机',
        main_category='健身器材',
        durability_type='valuable',
        description='专业健身跑步机',
        inspection_cycle_days=15,
        lifespan_months=60,
        max_borrow_days=1,
        deposit_required=500.0,
        is_consumable=False,
        inventory_warning_threshold=1
    )
    db.session.add(cat2)
    
    cat3 = EquipmentCategory(
        name='羽毛球',
        main_category='护具耗材',
        durability_type='consumable',
        description='羽毛球耗材',
        inspection_cycle_days=7,
        lifespan_months=6,
        max_borrow_days=3,
        deposit_required=0.0,
        is_consumable=True,
        inventory_warning_threshold=20
    )
    db.session.add(cat3)
    
    cat4 = EquipmentCategory(
        name='跨栏架',
        main_category='田径器材',
        durability_type='durable',
        description='田径跨栏架',
        inspection_cycle_days=60,
        lifespan_months=48,
        max_borrow_days=14,
        deposit_required=100.0,
        is_consumable=False,
        inventory_warning_threshold=2
    )
    db.session.add(cat4)
    
    cat5 = EquipmentCategory(
        name='篮球架',
        main_category='场馆固定设备',
        durability_type='durable',
        description='固定式篮球架',
        inspection_cycle_days=90,
        lifespan_months=120,
        max_borrow_days=0,
        deposit_required=0.0,
        is_consumable=False,
        inventory_warning_threshold=1
    )
    db.session.add(cat5)
    db.session.commit()
    
    for i in range(5):
        eq = Equipment(
            name=f'篮球 #{i+1}',
            category_id=cat1.id,
            serial_number=f'BK{datetime.now().strftime("%Y%m%d")}{i+1:03d}',
            model='标准7号球',
            purchase_date=datetime.now(),
            purchase_price=150.0,
            current_value=150.0,
            status='available',
            venue_id=venue.id,
            location_detail='器材室A区',
            stock_quantity=10,
            min_stock_quantity=5,
            use_count=0,
            maintenance_count=0
        )
        eq.generate_qrcode()
        eq.generate_barcode()
        db.session.add(eq)
    
    for i in range(2):
        eq = Equipment(
            name=f'跑步机 #{i+1}',
            category_id=cat2.id,
            serial_number=f'TM{datetime.now().strftime("%Y%m%d")}{i+1:03d}',
            model='商用智能跑步机',
            purchase_date=datetime.now(),
            purchase_price=15000.0,
            current_value=12000.0,
            status='idle',
            venue_id=venue.id,
            location_detail='健身房A区',
            stock_quantity=1,
            min_stock_quantity=1,
            use_count=15,
            maintenance_count=2
        )
        eq.generate_qrcode()
        eq.generate_barcode()
        db.session.add(eq)
    
    eq = Equipment(
        name='羽毛球（1筒12个）',
        category_id=cat3.id,
        serial_number=f'BD{datetime.now().strftime("%Y%m%d")}001',
        model='比赛级用球',
        purchase_date=datetime.now(),
        purchase_price=80.0,
        current_value=80.0,
        status='available',
        venue_id=venue2.id,
        location_detail='耗材柜',
        stock_quantity=15,
        min_stock_quantity=20,
        use_count=50,
        maintenance_count=0
    )
    eq.generate_qrcode()
    eq.generate_barcode()
    db.session.add(eq)
    
    for i in range(4):
        eq = Equipment(
            name=f'跨栏架 #{i+1}',
            category_id=cat4.id,
            serial_number=f'HU{datetime.now().strftime("%Y%m%d")}{i+1:03d}',
            model='标准训练跨栏架',
            purchase_date=datetime.now(),
            purchase_price=500.0,
            current_value=450.0,
            status='available',
            venue_id=venue3.id,
            location_detail='器材存放区',
            stock_quantity=1,
            min_stock_quantity=2,
            use_count=25,
            maintenance_count=1
        )
        eq.generate_qrcode()
        eq.generate_barcode()
        db.session.add(eq)
    
    for i in range(2):
        eq = Equipment(
            name=f'篮球架 #{i+1}',
            category_id=cat5.id,
            serial_number=f'HO{datetime.now().strftime("%Y%m%d")}{i+1:03d}',
            model='移动式篮球架',
            purchase_date=datetime.now(),
            purchase_price=8000.0,
            current_value=6500.0,
            status='idle',
            venue_id=venue.id,
            location_detail='主场地',
            stock_quantity=1,
            min_stock_quantity=1,
            use_count=100,
            maintenance_count=5
        )
        eq.generate_qrcode()
        eq.generate_barcode()
        db.session.add(eq)
    
    db.session.commit()
    
    print("演示数据初始化完成！")
    print("\n默认登录账号:")
    print("  超级管理员: super_admin / admin123")
    print("  场馆管理员: venue_admin / admin123")
    print("  体育教师: teacher / admin123")
    print("  学生用户: student / admin123")
    print("  维修人员: repair_staff / admin123")

def user_management_menu():
    while True:
        clear_screen()
        print_header("用户管理")
        
        if current_user.role != 'admin':
            print("权限不足，只有系统管理员可以访问此菜单")
            input("\n按回车返回...")
            return
        
        options = [
            "查看所有用户",
            "创建新用户",
            "修改用户信息",
            "禁用用户"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_all_users()
        elif choice == 2:
            create_new_user()
        elif choice == 3:
            update_user_info()
        elif choice == 4:
            disable_user()

def view_all_users():
    print_header("用户列表")
    users = UserService.get_all_users()
    
    if not users:
        print("暂无用户")
    else:
        print(f"{'ID':<6}{'用户名':<12}{'姓名':<10}{'角色':<12}{'状态':<8}")
        print("-"*60)
        for user in users:
            status = "正常" if user.is_active else "禁用"
            print(f"{user.id:<6}{user.username:<12}{user.name:<10}{get_role_name(user.role):<12}{status:<8}")
    
    input("\n按回车继续...")

def create_new_user():
    print_header("创建新用户")
    
    username = input("用户名: ")
    password = input("密码: ")
    name = input("姓名: ")
    
    print("\n角色选项:")
    print("1. 系统管理员 (admin)")
    print("2. 场馆管理员 (manager)")
    print("3. 教师 (teacher)")
    print("4. 学生 (student)")
    
    role_choice = get_user_choice(4)
    roles = ['admin', 'manager', 'teacher', 'student']
    role = roles[role_choice - 1] if role_choice > 0 else 'student'
    
    email = input("邮箱 (可选): ")
    phone = input("电话 (可选): ")
    
    user, message = UserService.create_user(
        username=username,
        password=password,
        name=name,
        role=role,
        email=email if email else None,
        phone=phone if phone else None
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def update_user_info():
    print_header("修改用户信息")
    user_id = int(input("请输入用户ID: "))
    
    user = UserService.get_user_by_id(user_id)
    if not user:
        print("用户不存在")
        input("\n按回车继续...")
        return
    
    print(f"\n当前信息:")
    print(f"用户名: {user.username}")
    print(f"姓名: {user.name}")
    print(f"角色: {get_role_name(user.role)}")
    print(f"邮箱: {user.email or '未设置'}")
    print(f"电话: {user.phone or '未设置'}")
    
    print("\n输入新信息 (直接回车保留原有值):")
    new_name = input(f"姓名 ({user.name}): ") or user.name
    new_email = input(f"邮箱 ({user.email or '未设置'}): ")
    new_phone = input(f"电话 ({user.phone or '未设置'}): ")
    new_password = input("新密码 (不修改则留空): ")
    
    updates = {'name': new_name}
    if new_email:
        updates['email'] = new_email
    if new_phone:
        updates['phone'] = new_phone
    if new_password:
        updates['password'] = new_password
    
    user, message = UserService.update_user(user_id, **updates)
    print(f"\n{message}")
    input("\n按回车继续...")

def disable_user():
    print_header("禁用用户")
    user_id = int(input("请输入用户ID: "))
    
    if user_id == current_user.id:
        print("不能禁用当前登录用户")
        input("\n按回车继续...")
        return
    
    success, message = UserService.delete_user(user_id)
    print(f"\n{message}")
    input("\n按回车继续...")

def equipment_management_menu():
    while True:
        clear_screen()
        print_header("器材管理")
        
        options = [
            "查看所有器材",
            "添加新器材",
            "器材类别管理",
            "分配器材到场馆",
            "搜索器材",
            "查看待巡检器材"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_all_equipment()
        elif choice == 2:
            add_new_equipment()
        elif choice == 3:
            category_management()
        elif choice == 4:
            assign_equipment_to_venue()
        elif choice == 5:
            search_equipment()
        elif choice == 6:
            view_due_inspection()

def view_all_equipment():
    print_header("器材列表")
    
    status_map = {
        'available': '可用',
        'in_use': '使用中',
        'under_repair': '维修中',
        'scrapped': '已报废',
        'lost': '丢失'
    }
    
    equipment_list = EquipmentService.get_all_equipment()
    
    if not equipment_list:
        print("暂无器材")
    else:
        print(f"{'ID':<6}{'名称':<20}{'类别':<12}{'状态':<10}{'场馆':<12}")
        print("-"*70)
        for eq in equipment_list:
            venue_name = eq.venue.name if eq.venue else '未分配'
            print(f"{eq.id:<6}{eq.name:<20}{eq.category.name if eq.category else '未知':<12}"
                  f"{status_map.get(eq.status, eq.status):<10}{venue_name:<12}")
    
    input("\n按回车继续...")

def add_new_equipment():
    print_header("添加新器材")
    
    categories = EquipmentService.get_all_categories()
    if not categories:
        print("请先创建器材类别")
        input("\n按回车继续...")
        return
    
    print("\n可用类别:")
    for cat in categories:
        print(f"{cat.id}. {cat.name}")
    
    category_id = int(input("请选择类别ID: "))
    
    name = input("器材名称: ")
    serial_number = input("序列号 (自动生成则留空): ")
    model = input("型号: ")
    specifications = input("规格参数: ")
    purchase_price = float(input("采购价格: "))
    
    venues = Venue.query.all()
    if venues:
        print("\n可用场馆:")
        for v in venues:
            print(f"{v.id}. {v.name}")
        venue_id = input("场馆ID (不分配则留空): ")
        venue_id = int(venue_id) if venue_id else None
        
        location_detail = input("存放位置 (可选): ")
    else:
        venue_id = None
        location_detail = None
    
    equipment, message = EquipmentService.create_equipment(
        name=name,
        category_id=category_id,
        serial_number=serial_number if serial_number else None,
        model=model if model else None,
        specifications=specifications if specifications else None,
        purchase_price=purchase_price,
        venue_id=venue_id,
        location_detail=location_detail if location_detail else None
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def category_management():
    while True:
        clear_screen()
        print_header("器材类别管理")
        
        options = [
            "查看所有类别",
            "添加新类别",
            "修改类别信息"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_all_categories()
        elif choice == 2:
            add_new_category()
        elif choice == 3:
            update_category()

def view_all_categories():
    print_header("器材类别列表")
    categories = EquipmentService.get_all_categories()
    
    if not categories:
        print("暂无类别")
    else:
        print(f"{'ID':<6}{'名称':<20}{'巡检周期(天)':<15}{'使用寿命(月)':<15}")
        print("-"*60)
        for cat in categories:
            print(f"{cat.id:<6}{cat.name:<20}{cat.inspection_cycle_days:<15}{cat.lifespan_months:<15}")
    
    input("\n按回车继续...")

def add_new_category():
    print_header("添加新类别")
    
    name = input("类别名称: ")
    description = input("描述: ")
    inspection_cycle_days = int(input("巡检周期(天) [默认30]: ") or 30)
    lifespan_months = int(input("使用寿命(月) [默认36]: ") or 36)
    
    category, message = EquipmentService.create_category(
        name=name,
        description=description if description else None,
        inspection_cycle_days=inspection_cycle_days,
        lifespan_months=lifespan_months
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def update_category():
    print_header("修改类别信息")
    
    categories = EquipmentService.get_all_categories()
    if not categories:
        print("暂无类别")
        input("\n按回车继续...")
        return
    
    for cat in categories:
        print(f"{cat.id}. {cat.name}")
    
    category_id = int(input("请选择类别ID: "))
    category = EquipmentService.get_category_by_id(category_id)
    
    if not category:
        print("类别不存在")
        input("\n按回车继续...")
        return
    
    print(f"\n当前信息:")
    print(f"名称: {category.name}")
    print(f"巡检周期: {category.inspection_cycle_days} 天")
    print(f"使用寿命: {category.lifespan_months} 月")
    
    print("\n输入新信息 (直接回车保留原有值):")
    new_name = input(f"名称 ({category.name}): ") or category.name
    new_cycle = input(f"巡检周期 ({category.inspection_cycle_days}): ")
    new_lifespan = input(f"使用寿命 ({category.lifespan_months}): ")
    
    updates = {'name': new_name}
    if new_cycle:
        updates['inspection_cycle_days'] = int(new_cycle)
    if new_lifespan:
        updates['lifespan_months'] = int(new_lifespan)
    
    category, message = EquipmentService.update_category(category_id, **updates)
    print(f"\n{message}")
    input("\n按回车继续...")

def assign_equipment_to_venue():
    print_header("分配器材到场馆")
    
    equipment_id = int(input("请输入器材ID: "))
    equipment = EquipmentService.get_equipment_by_id(equipment_id)
    
    if not equipment:
        print("器材不存在")
        input("\n按回车继续...")
        return
    
    venues = Venue.query.all()
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print("\n可用场馆:")
    for v in venues:
        print(f"{v.id}. {v.name}")
    
    venue_id = int(input("请选择场馆ID: "))
    location_detail = input("存放位置 (可选): ")
    
    equipment, message = EquipmentService.assign_to_venue(
        equipment_id, venue_id, location_detail if location_detail else None
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def search_equipment():
    print_header("搜索器材")
    keyword = input("请输入搜索关键词: ")
    
    results = EquipmentService.search_equipment(keyword)
    
    if not results:
        print("未找到匹配的器材")
    else:
        print(f"\n找到 {len(results)} 条结果:")
        print(f"{'ID':<6}{'名称':<20}{'型号':<15}{'状态':<10}")
        print("-"*55)
        for eq in results:
            print(f"{eq.id:<6}{eq.name:<20}{eq.model or 'N/A':<15}{eq.status:<10}")
    
    input("\n按回车继续...")

def view_due_inspection():
    print_header("待巡检器材列表")
    
    equipment_list = EquipmentService.get_equipment_due_for_inspection()
    
    if not equipment_list:
        print("暂无待巡检器材")
    else:
        print(f"{'ID':<6}{'名称':<20}{'下次巡检日期':<15}{'场馆':<12}")
        print("-"*60)
        for eq in equipment_list:
            next_date = eq.next_inspection_date.strftime('%Y-%m-%d') if eq.next_inspection_date else '未设置'
            venue_name = eq.venue.name if eq.venue else '未分配'
            print(f"{eq.id:<6}{eq.name:<20}{next_date:<15}{venue_name:<12}")
    
    input("\n按回车继续...")

def purchase_management_menu():
    while True:
        clear_screen()
        print_header("采购管理")
        
        options = [
            "创建采购申请",
            "查看我的采购申请",
            "待我审批的申请",
            "所有采购申请"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            create_purchase_request()
        elif choice == 2:
            view_my_purchases()
        elif choice == 3:
            view_pending_approvals()
        elif choice == 4:
            view_all_purchases()

def create_purchase_request():
    print_header("创建采购申请")
    
    venues = Venue.query.all()
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print("\n可用场馆:")
    for v in venues:
        print(f"{v.id}. {v.name} (预算: {v.annual_budget:.2f} 元, 已用: {v.used_budget:.2f} 元)")
    
    venue_id = int(input("请选择场馆ID: "))
    venue = Venue.query.get(venue_id)
    
    if not venue:
        print("场馆不存在")
        input("\n按回车继续...")
        return
    
    categories = EquipmentService.get_all_categories()
    if categories:
        print("\n可用类别:")
        for cat in categories:
            print(f"{cat.id}. {cat.name}")
        category_id = input("类别ID (可选): ")
        category_id = int(category_id) if category_id else None
    else:
        category_id = None
    
    equipment_name = input("器材名称: ")
    specifications = input("规格参数: ")
    quantity = int(input("数量: "))
    estimated_price = float(input("预估单价: "))
    purpose = input("采购用途: ")
    
    total_amount = quantity * estimated_price
    remaining = venue.annual_budget - venue.used_budget
    
    print(f"\n预估总金额: {total_amount:.2f} 元")
    print(f"场馆剩余预算: {remaining:.2f} 元")
    
    if total_amount > remaining:
        print("\n⚠️  警告: 预算不足，将触发多层级审批流程！")
    elif total_amount > remaining * 0.8:
        print("\n⚠️  警告: 预算使用率将超过80%，请注意控制！")
    
    confirm = input("\n确认提交采购申请? (y/n): ")
    if confirm.lower() != 'y':
        print("已取消")
        input("\n按回车继续...")
        return
    
    request, message = PurchaseService.create_purchase_request(
        requester_id=current_user.id,
        venue_id=venue_id,
        equipment_name=equipment_name,
        category_id=category_id,
        specifications=specifications if specifications else None,
        quantity=quantity,
        estimated_price=estimated_price,
        purpose=purpose if purpose else None
    )
    
    print(f"\n{message}")
    if request:
        print(f"申请编号: {request.request_number}")
        print(f"当前审批状态: {request.status}")
        if request.budget_warning:
            print("⚠️  已触发预算预警，将进行多层级审批")
    
    input("\n按回车继续...")

def view_my_purchases():
    print_header("我的采购申请")
    
    status_map = {
        'pending': '待审批',
        'under_review': '审批中',
        'approved': '已批准',
        'rejected': '已拒绝',
        'cancelled': '已取消'
    }
    
    requests = PurchaseService.get_all_purchase_requests(requester_id=current_user.id)
    
    if not requests:
        print("暂无采购申请")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'金额':<12}{'状态':<10}")
        print("-"*60)
        for req in requests:
            print(f"{req.request_number:<15}{req.equipment_name:<20}"
                  f"{req.total_amount:<12.2f}{status_map.get(req.status, req.status):<10}")
    
    input("\n按回车继续...")

def view_pending_approvals():
    print_header("待我审批的申请")
    
    if current_user.role not in ['manager', 'admin']:
        print("您没有审批权限")
        input("\n按回车继续...")
        return
    
    status_map = {
        'pending': '待审批',
        'under_review': '审批中'
    }
    
    requests = PurchaseService.get_pending_approvals(current_user.id, current_user.role)
    
    if not requests:
        print("暂无待审批申请")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'金额':<12}{'当前审批级':<12}")
        print("-"*65)
        for req in requests:
            print(f"{req.request_number:<15}{req.equipment_name:<20}"
                  f"{req.total_amount:<12.2f}第{req.current_approval_level}级")
        
        print("\n要审批某个申请，请输入申请编号对应的序号，或输入0返回")
        req_idx = int(input("请选择: ")) - 1
        
        if 0 <= req_idx < len(requests):
            process_approval(requests[req_idx])
    
    input("\n按回车继续...")

def process_approval(request):
    print(f"\n申请详情:")
    print(f"申请编号: {request.request_number}")
    print(f"器材名称: {request.equipment_name}")
    print(f"规格参数: {request.specifications or 'N/A'}")
    print(f"数量: {request.quantity}")
    print(f"预估单价: {request.estimated_price:.2f} 元")
    print(f"总金额: {request.total_amount:.2f} 元")
    print(f"采购用途: {request.purpose or 'N/A'}")
    print(f"预算预警: {'是' if request.budget_warning else '否'}")
    print(f"当前审批级: 第{request.current_approval_level}级")
    
    print("\n审批操作:")
    print("1. 批准")
    print("2. 拒绝")
    print("3. 退回")
    
    action_choice = int(input("请选择操作: "))
    actions = ['approved', 'rejected', 'returned']
    
    if 1 <= action_choice <= 3:
        action = actions[action_choice - 1]
        comments = input("审批意见 (可选): ")
        
        result, message = PurchaseService.process_approval(
            request.id,
            current_user.id,
            request.current_approval_level,
            action,
            comments if comments else None
        )
        
        print(f"\n{message}")
    else:
        print("已取消审批")

def view_all_purchases():
    print_header("所有采购申请")
    
    status_map = {
        'pending': '待审批',
        'under_review': '审批中',
        'approved': '已批准',
        'rejected': '已拒绝',
        'cancelled': '已取消'
    }
    
    requests = PurchaseService.get_all_purchase_requests()
    
    if not requests:
        print("暂无采购申请")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'金额':<12}{'状态':<10}{'申请人':<10}")
        print("-"*75)
        for req in requests:
            applicant_name = req.requester.name if req.requester else '未知'
            print(f"{req.request_number:<15}{req.equipment_name:<20}"
                  f"{req.total_amount:<12.2f}{status_map.get(req.status, req.status):<10}"
                  f"{applicant_name:<10}")
    
    input("\n按回车继续...")

def borrow_management_menu():
    while True:
        clear_screen()
        print_header("借用调拨管理")
        
        options = [
            "申请借用器材",
            "查看我的借用记录",
            "处理借用申请",
            "归还器材",
            "调拨器材",
            "查看逾期记录"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            apply_borrow()
        elif choice == 2:
            view_my_borrows()
        elif choice == 3:
            process_borrow_requests()
        elif choice == 4:
            return_equipment()
        elif choice == 5:
            transfer_equipment()
        elif choice == 6:
            view_overdue_records()

def apply_borrow():
    print_header("申请借用器材")
    
    available_equipment = EquipmentService.get_all_equipment(status='available')
    
    if not available_equipment:
        print("暂无可借用器材")
        input("\n按回车继续...")
        return
    
    print("\n可用器材:")
    print(f"{'ID':<6}{'名称':<20}{'型号':<15}{'场馆':<12}")
    print("-"*60)
    for eq in available_equipment:
        venue_name = eq.venue.name if eq.venue else '未分配'
        print(f"{eq.id:<6}{eq.name:<20}{eq.model or 'N/A':<15}{venue_name:<12}")
    
    equipment_id = int(input("\n请输入器材ID: "))
    equipment = EquipmentService.get_equipment_by_id(equipment_id)
    
    if not equipment or equipment.status != 'available':
        print("器材不存在或不可用")
        input("\n按回车继续...")
        return
    
    expected_days = int(input("借用天数 (默认7天): ") or 7)
    purpose = input("借用用途: ")
    
    record, message = BorrowService.create_borrow_request(
        borrower_id=current_user.id,
        equipment_id=equipment_id,
        venue_id=equipment.venue_id,
        expected_return_days=expected_days,
        purpose=purpose if purpose else None
    )
    
    print(f"\n{message}")
    if record:
        print(f"借用申请编号: {record.borrow_number}")
        print(f"预计归还日期: {record.expected_return_date.strftime('%Y-%m-%d')}")
    
    input("\n按回车继续...")

def view_my_borrows():
    print_header("我的借用记录")
    
    status_map = {
        'pending': '待审批',
        'approved': '已批准',
        'borrowed': '已借出',
        'returned': '已归还',
        'overdue': '已逾期',
        'lost': '已丢失'
    }
    
    records = BorrowService.get_user_borrow_history(current_user.id)
    
    if not records:
        print("暂无借用记录")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'状态':<10}{'借出日期':<15}{'预计归还':<15}")
        print("-"*80)
        for record in records:
            borrow_date = record.borrow_date.strftime('%Y-%m-%d') if record.borrow_date else 'N/A'
            expected_return = record.expected_return_date.strftime('%Y-%m-%d') if record.expected_return_date else 'N/A'
            print(f"{record.borrow_number:<15}{record.equipment.name if record.equipment else '未知':<20}"
                  f"{status_map.get(record.status, record.status):<10}{borrow_date:<15}{expected_return:<15}")
    
    input("\n按回车继续...")

def process_borrow_requests():
    print_header("处理借用申请")
    
    if current_user.role not in ['admin', 'manager']:
        print("您没有审批权限")
        input("\n按回车继续...")
        return
    
    pending_records = BorrowService.get_all_borrow_records(status='pending')
    
    if not pending_records:
        print("暂无待审批的借用申请")
        input("\n按回车继续...")
        return
    
    print(f"{'编号':<15}{'器材名称':<20}{'借用人':<10}{'预计归还':<15}")
    print("-"*65)
    for idx, record in enumerate(pending_records, 1):
        expected_return = record.expected_return_date.strftime('%Y-%m-%d') if record.expected_return_date else 'N/A'
        print(f"{idx}. {record.borrow_number:<12}{record.equipment.name if record.equipment else '未知':<20}"
              f"{record.borrower.name if record.borrower else '未知':<10}{expected_return:<15}")
    
    choice = int(input("\n请选择要处理的申请 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(pending_records):
        record = pending_records[choice - 1]
        print(f"\n申请详情:")
        print(f"借用人: {record.borrower.name if record.borrower else '未知'}")
        print(f"器材: {record.equipment.name if record.equipment else '未知'}")
        print(f"用途: {record.purpose or 'N/A'}")
        
        print("\n1. 批准")
        print("2. 拒绝")
        action = int(input("请选择操作: "))
        
        if action == 1:
            result, message = BorrowService.approve_borrow(record.id, current_user.id)
            print(f"\n{message}")
        elif action == 2:
            print("已拒绝申请")
    
    input("\n按回车继续...")

def return_equipment():
    print_header("归还器材")
    
    borrowed_records = BorrowService.get_all_borrow_records(
        borrower_id=current_user.id
    )
    borrowed_records = [r for r in borrowed_records if r.status in ['borrowed', 'overdue']]
    
    if not borrowed_records:
        print("您没有待归还的器材")
        input("\n按回车继续...")
        return
    
    print("\n您借出的器材:")
    for idx, record in enumerate(borrowed_records, 1):
        status = '已逾期' if record.status == 'overdue' else '正常'
        print(f"{idx}. {record.equipment.name if record.equipment else '未知'} "
              f"(借用日期: {record.borrow_date.strftime('%Y-%m-%d')}, 状态: {status})")
    
    choice = int(input("\n请选择要归还的器材 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(borrowed_records):
        record = borrowed_records[choice - 1]
        remarks = input("归还备注 (可选): ")
        
        result, message = BorrowService.return_equipment(
            record.id, remarks if remarks else None
        )
        print(f"\n{message}")
    
    input("\n按回车继续...")

def transfer_equipment():
    print_header("调拨器材")
    
    if current_user.role not in ['admin', 'manager']:
        print("您没有调拨权限")
        input("\n按回车继续...")
        return
    
    equipment_id = int(input("请输入器材ID: "))
    equipment = EquipmentService.get_equipment_by_id(equipment_id)
    
    if not equipment:
        print("器材不存在")
        input("\n按回车继续...")
        return
    
    if equipment.status != 'available':
        print(f"器材当前状态为: {equipment.status}，无法调拨")
        input("\n按回车继续...")
        return
    
    venues = Venue.query.all()
    if len(venues) < 2:
        print("场馆数量不足，无法进行调拨")
        input("\n按回车继续...")
        return
    
    print(f"\n当前场馆: {equipment.venue.name if equipment.venue else '未分配'}")
    print("\n可调拨到的场馆:")
    for v in venues:
        if v.id != equipment.venue_id:
            print(f"{v.id}. {v.name}")
    
    to_venue_id = int(input("请输入目标场馆ID: "))
    
    if not equipment.venue_id:
        print("器材未分配场馆，无法调拨")
        input("\n按回车继续...")
        return
    
    reason = input("调拨原因: ")
    
    result, message = BorrowService.transfer_equipment(
        equipment_id, equipment.venue_id, to_venue_id,
        current_user.id, reason if reason else None
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def view_overdue_records():
    print_header("逾期借用记录")
    
    overdue_records = BorrowService.check_overdue_records()
    
    if not overdue_records:
        print("暂无逾期记录")
    else:
        print(f"{'借用人':<10}{'器材名称':<20}{'应归还日期':<15}{'逾期天数':<10}")
        print("-"*60)
        for record in overdue_records:
            overdue_days = (datetime.now() - record.expected_return_date).days
            expected_return = record.expected_return_date.strftime('%Y-%m-%d')
            print(f"{record.borrower.name if record.borrower else '未知':<10}"
                  f"{record.equipment.name if record.equipment else '未知':<20}"
                  f"{expected_return:<15}{overdue_days:<10}")
    
    input("\n按回车继续...")

def repair_management_menu():
    while True:
        clear_screen()
        print_header("报修报废管理")
        
        options = [
            "申请报修",
            "处理报修",
            "查看维修记录",
            "申请报废",
            "处理报废申请",
            "查看报废记录"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            apply_repair()
        elif choice == 2:
            process_repair()
        elif choice == 3:
            view_repair_records()
        elif choice == 4:
            apply_scrap()
        elif choice == 5:
            process_scrap()
        elif choice == 6:
            view_scrap_records()

def apply_repair():
    print_header("申请报修")
    
    equipment_id = int(input("请输入器材ID: "))
    equipment = EquipmentService.get_equipment_by_id(equipment_id)
    
    if not equipment:
        print("器材不存在")
        input("\n按回车继续...")
        return
    
    if equipment.status == 'scrapped':
        print("器材已报废")
        input("\n按回车继续...")
        return
    
    if equipment.status == 'under_repair':
        print("器材已在维修中")
        input("\n按回车继续...")
        return
    
    print(f"\n器材信息:")
    print(f"名称: {equipment.name}")
    print(f"型号: {equipment.model or 'N/A'}")
    print(f"当前状态: {equipment.status}")
    
    damage_description = input("损坏描述: ")
    
    result, message = RepairService.create_repair_request(
        equipment_id, current_user.id, damage_description
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def process_repair():
    print_header("处理报修")
    
    if current_user.role not in ['admin', 'manager']:
        print("您没有处理权限")
        input("\n按回车继续...")
        return
    
    pending_repairs = RepairService.get_all_repair_records(status='pending')
    
    if not pending_repairs:
        print("暂无待处理的报修")
        input("\n按回车继续...")
        return
    
    print("\n待处理报修:")
    for idx, record in enumerate(pending_repairs, 1):
        print(f"{idx}. {record.equipment.name if record.equipment else '未知'} "
              f"- {record.damage_description[:30]}...")
    
    choice = int(input("\n请选择要处理的报修 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(pending_repairs):
        record = pending_repairs[choice - 1]
        
        print(f"\n报修详情:")
        print(f"器材: {record.equipment.name if record.equipment else '未知'}")
        print(f"报修人: {record.reporter.name if record.reporter else '未知'}")
        print(f"损坏描述: {record.damage_description}")
        
        print("\n1. 开始维修")
        print("2. 直接报废")
        action = int(input("请选择操作: "))
        
        if action == 1:
            repair_desc = input("维修描述: ")
            repair_by = input("维修人员: ")
            
            result, message = RepairService.start_repair(
                record.id, repair_desc if repair_desc else None, 
                repair_by if repair_by else None
            )
            print(f"\n{message}")
            
            cost = float(input("维修费用: "))
            result, message = RepairService.complete_repair(
                record.id, cost
            )
            print(f"\n{message}")
        
        elif action == 2:
            reason = input("报废原因: ")
            result, message = RepairService.scrap_from_repair(
                record.id, reason if reason else None
            )
            print(f"\n{message}")
    
    input("\n按回车继续...")

def view_repair_records():
    print_header("维修记录")
    
    status_map = {
        'pending': '待处理',
        'under_repair': '维修中',
        'repaired': '已修复',
        'scrapped': '已报废'
    }
    
    records = RepairService.get_all_repair_records()
    
    if not records:
        print("暂无维修记录")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'状态':<10}{'报修日期':<15}")
        print("-"*65)
        for record in records:
            report_date = record.report_date.strftime('%Y-%m-%d')
            print(f"{record.repair_number:<15}"
                  f"{record.equipment.name if record.equipment else '未知':<20}"
                  f"{status_map.get(record.status, record.status):<10}"
                  f"{report_date:<15}")
    
    input("\n按回车继续...")

def apply_scrap():
    print_header("申请报废")
    
    equipment_id = int(input("请输入器材ID: "))
    equipment = EquipmentService.get_equipment_by_id(equipment_id)
    
    if not equipment:
        print("器材不存在")
        input("\n按回车继续...")
        return
    
    if equipment.status == 'scrapped':
        print("器材已报废")
        input("\n按回车继续...")
        return
    
    print(f"\n器材信息:")
    print(f"名称: {equipment.name}")
    print(f"型号: {equipment.model or 'N/A'}")
    print(f"采购价格: {equipment.purchase_price:.2f} 元")
    print(f"当前价值: {equipment.current_value:.2f} 元")
    print(f"采购日期: {equipment.purchase_date.strftime('%Y-%m-%d') if equipment.purchase_date else 'N/A'}")
    
    reason = input("报废原因: ")
    scrap_value = float(input("残值估价: "))
    
    result, message = ScrapService.create_scrap_request(
        equipment_id, current_user.id, reason, scrap_value
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def process_scrap():
    print_header("处理报废申请")
    
    if current_user.role not in ['admin', 'manager']:
        print("您没有审批权限")
        input("\n按回车继续...")
        return
    
    pending_scraps = ScrapService.get_all_scrapped_records(status='pending')
    
    if not pending_scraps:
        print("暂无待审批的报废申请")
        input("\n按回车继续...")
        return
    
    print("\n待审批报废申请:")
    for idx, record in enumerate(pending_scraps, 1):
        print(f"{idx}. {record.equipment.name if record.equipment else '未知'} "
              f"- 残值: {record.scrap_value:.2f} 元")
    
    choice = int(input("\n请选择要处理的申请 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(pending_scraps):
        record = pending_scraps[choice - 1]
        
        print(f"\n申请详情:")
        print(f"器材: {record.equipment.name if record.equipment else '未知'}")
        print(f"申请人: {record.applicant.name if record.applicant else '未知'}")
        print(f"报废原因: {record.reason}")
        print(f"残值估价: {record.scrap_value:.2f} 元")
        
        print("\n1. 批准")
        print("2. 拒绝")
        action = int(input("请选择操作: "))
        
        if action == 1:
            result, message = ScrapService.approve_scrap(record.id, current_user.id)
            print(f"\n{message}")
        elif action == 2:
            reason = input("拒绝原因: ")
            result, message = ScrapService.reject_scrap(
                record.id, current_user.id, reason if reason else None
            )
            print(f"\n{message}")
    
    input("\n按回车继续...")

def view_scrap_records():
    print_header("报废记录")
    
    status_map = {
        'pending': '待审批',
        'approved': '已批准',
        'rejected': '已拒绝'
    }
    
    records = ScrapService.get_all_scrapped_records()
    
    if not records:
        print("暂无报废记录")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'状态':<10}{'残值':<12}")
        print("-"*60)
        for record in records:
            print(f"{record.scrapped_number:<15}"
                  f"{record.equipment.name if record.equipment else '未知':<20}"
                  f"{status_map.get(record.status, record.status):<10}"
                  f"{record.scrap_value:<12.2f}")
    
    input("\n按回车继续...")

def inventory_management_menu():
    while True:
        clear_screen()
        print_header("盘点管理")
        
        options = [
            "创建盘点任务",
            "进行盘点",
            "完成盘点并生成报告",
            "查看历史盘点记录",
            "查看盘点差异报告"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            create_inventory_check()
        elif choice == 2:
            perform_inventory_check()
        elif choice == 3:
            complete_and_generate_report()
        elif choice == 4:
            view_inventory_history()
        elif choice == 5:
            view_difference_report()

def create_inventory_check():
    print_header("创建盘点任务")
    
    venues = Venue.query.all()
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print("\n可用场馆:")
    for v in venues:
        equipment_count = Equipment.query.filter_by(venue_id=v.id).filter(
            Equipment.status != 'scrapped'
        ).count()
        print(f"{v.id}. {v.name} (器材数量: {equipment_count})")
    
    venue_id = int(input("请选择场馆ID: "))
    
    result, message = InventoryService.create_inventory_check(
        venue_id, current_user.id
    )
    
    print(f"\n{message}")
    if result:
        print(f"盘点任务编号: {result.check_number}")
        print(f"待盘点器材数量: {result.total_equipment}")
    
    input("\n按回车继续...")

def perform_inventory_check():
    print_header("进行盘点")
    
    pending_checks = InventoryService.get_pending_checks(current_user.id)
    
    if not pending_checks:
        print("暂无待进行的盘点任务")
        input("\n按回车继续...")
        return
    
    print("\n进行中的盘点任务:")
    for idx, check in enumerate(pending_checks, 1):
        progress = f"{check.checked_count}/{check.total_equipment}"
        print(f"{idx}. {check.check_number} - {check.venue.name if check.venue else '未知'} "
              f"(进度: {progress})")
    
    choice = int(input("\n请选择盘点任务 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(pending_checks):
        check = pending_checks[choice - 1]
        
        pending_details = InventoryDetail.query.filter_by(
            check_id=check.id,
            is_matched=False
        ).all()
        
        if not pending_details:
            print("该盘点任务已完成所有器材盘点")
            input("\n按回车继续...")
            return
        
        print(f"\n盘点任务: {check.check_number}")
        print(f"场馆: {check.venue.name if check.venue else '未知'}")
        print(f"进度: {check.checked_count}/{check.total_equipment}")
        
        for detail in pending_details:
            equipment = detail.equipment
            print(f"\n{'='*40}")
            print(f"器材ID: {equipment.id}")
            print(f"器材名称: {equipment.name}")
            print(f"序列号: {equipment.serial_number or 'N/A'}")
            print(f"预期状态: {detail.expected_status}")
            print(f"预期位置: {detail.expected_location}")
            
            print("\n请输入实际情况:")
            print("状态选项: available=可用, in_use=使用中, under_repair=维修中, lost=丢失")
            actual_status = input(f"实际状态 ({detail.expected_status}): ") or detail.expected_status
            actual_location = input(f"实际位置 ({detail.expected_location}): ") or detail.expected_location
            
            if actual_status != detail.expected_status or actual_location != detail.expected_location:
                mismatch_reason = input("差异原因: ")
            else:
                mismatch_reason = None
            
            result, message = InventoryService.check_equipment(
                detail.id, actual_status, actual_location, mismatch_reason
            )
            print(f"{message}")
        
        print("\n所有器材盘点完成")
    
    input("\n按回车继续...")

def complete_and_generate_report():
    print_header("完成盘点并生成报告")
    
    pending_checks = InventoryService.get_pending_checks(current_user.id)
    
    if not pending_checks:
        print("暂无待完成的盘点任务")
        input("\n按回车继续...")
        return
    
    print("\n进行中的盘点任务:")
    for idx, check in enumerate(pending_checks, 1):
        progress = f"{check.checked_count}/{check.total_equipment}"
        print(f"{idx}. {check.check_number} - {check.venue.name if check.venue else '未知'} "
              f"(进度: {progress})")
    
    choice = int(input("\n请选择要完成的盘点任务 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(pending_checks):
        check = pending_checks[choice - 1]
        
        result, message = InventoryService.complete_inventory_check(check.id)
        print(f"\n{message}")
        
        if result:
            report, msg = InventoryService.generate_difference_report(check.id)
            if report:
                print(f"\n{'='*60}")
                print(f"盘点差异报告")
                print(f"{'='*60}")
                print(f"盘点编号: {report['check_number']}")
                print(f"场馆: {report['venue_name']}")
                print(f"盘点日期: {report['check_date'].strftime('%Y-%m-%d')}")
                print(f"盘点人: {report['checker_name']}")
                print(f"\n统计:")
                print(f"  总数: {report['summary']['total']}")
                print(f"  已盘点: {report['summary']['checked']}")
                print(f"  账实相符: {report['summary']['matched']}")
                print(f"  账实不符: {report['summary']['mismatched']}")
                
                if report['differences']:
                    print(f"\n差异明细:")
                    for diff in report['differences']:
                        print(f"\n器材: {diff['equipment_name']} (ID: {diff['equipment_id']})")
                        print(f"  预期状态: {diff['expected_status']} → 实际: {diff['actual_status']}")
                        print(f"  预期位置: {diff['expected_location']} → 实际: {diff['actual_location']}")
                        if diff['correction_suggestion']:
                            print(f"  整改建议: {diff['correction_suggestion']}")
    
    input("\n按回车继续...")

def view_inventory_history():
    print_header("历史盘点记录")
    
    records = InventoryService.get_all_inventory_checks()
    
    if not records:
        print("暂无盘点记录")
    else:
        status_map = {
            'in_progress': '进行中',
            'completed': '已完成',
            'pending_review': '待审核'
        }
        
        print(f"{'编号':<15}{'场馆':<15}{'状态':<10}{'总数':<8}{'相符':<8}{'不符':<8}")
        print("-"*70)
        for record in records:
            print(f"{record.check_number:<15}"
                  f"{record.venue.name if record.venue else '未知':<15}"
                  f"{status_map.get(record.status, record.status):<10}"
                  f"{record.total_equipment:<8}"
                  f"{record.matched_count:<8}"
                  f"{record.mismatch_count:<8}")
    
    input("\n按回车继续...")

def view_difference_report():
    print_header("查看盘点差异报告")
    
    check_number = input("请输入盘点任务编号: ")
    check = InventoryCheck.query.filter_by(check_number=check_number).first()
    
    if not check:
        print("盘点任务不存在")
        input("\n按回车继续...")
        return
    
    report, message = InventoryService.generate_difference_report(check.id)
    
    if report:
        print(f"\n{'='*60}")
        print(f"盘点差异报告")
        print(f"{'='*60}")
        print(f"盘点编号: {report['check_number']}")
        print(f"场馆: {report['venue_name']}")
        print(f"盘点日期: {report['check_date'].strftime('%Y-%m-%d')}")
        print(f"盘点人: {report['checker_name']}")
        print(f"\n统计:")
        print(f"  总数: {report['summary']['total']}")
        print(f"  已盘点: {report['summary']['checked']}")
        print(f"  账实相符: {report['summary']['matched']}")
        print(f"  账实不符: {report['summary']['mismatched']}")
        
        if report['differences']:
            print(f"\n差异明细:")
            for diff in report['differences']:
                print(f"\n器材: {diff['equipment_name']} (ID: {diff['equipment_id']})")
                print(f"  预期状态: {diff['expected_status']} → 实际: {diff['actual_status']}")
                print(f"  预期位置: {diff['expected_location']} → 实际: {diff['actual_location']}")
                if diff['correction_suggestion']:
                    print(f"  整改建议: {diff['correction_suggestion']}")
    else:
        print(message)
    
    input("\n按回车继续...")

def maintenance_management_menu():
    while True:
        clear_screen()
        print_header("巡检保养管理")
        
        options = [
            "创建维保计划",
            "查看维保计划",
            "创建维保任务",
            "执行维保任务",
            "查看维保记录",
            "生成维保报告"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            create_maintenance_plan()
        elif choice == 2:
            view_maintenance_plans()
        elif choice == 3:
            create_maintenance_task()
        elif choice == 4:
            perform_maintenance_task()
        elif choice == 5:
            view_maintenance_records()
        elif choice == 6:
            generate_maintenance_report()

def create_maintenance_plan():
    print_header("创建维保计划")
    
    categories = EquipmentService.get_all_categories()
    if not categories:
        print("暂无器材类别")
        input("\n按回车继续...")
        return
    
    print("\n可用类别:")
    for cat in categories:
        print(f"{cat.id}. {cat.name}")
    
    category_id = int(input("请选择类别ID: "))
    
    plan_name = input("计划名称: ")
    cycle_days = int(input("维保周期(天) [默认30]: ") or 30)
    description = input("计划描述: ")
    check_items = input("检查项目 (用逗号分隔): ")
    
    result, message = MaintenanceService.create_maintenance_plan(
        category_id, plan_name, cycle_days,
        description if description else None,
        check_items if check_items else None
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def view_maintenance_plans():
    print_header("维保计划列表")
    
    plans = MaintenanceService.get_all_maintenance_plans()
    
    if not plans:
        print("暂无维保计划")
    else:
        print(f"{'编号':<15}{'名称':<20}{'类别':<15}{'周期(天)':<10}{'状态':<8}")
        print("-"*70)
        for plan in plans:
            status = "启用" if plan.is_active else "禁用"
            print(f"{plan.plan_number:<15}"
                  f"{plan.plan_name:<20}"
                  f"{plan.category.name if plan.category else '未知':<15}"
                  f"{plan.cycle_days:<10}"
                  f"{status:<8}")
    
    input("\n按回车继续...")

def create_maintenance_task():
    print_header("创建维保任务")
    
    due_equipment = MaintenanceService.get_equipment_due_for_maintenance()
    
    if not due_equipment:
        print("暂无到期需要维保的器材")
        input("\n按回车继续...")
        return
    
    print("\n到期维保器材:")
    for idx, eq in enumerate(due_equipment, 1):
        next_date = eq.next_inspection_date.strftime('%Y-%m-%d') if eq.next_inspection_date else '未设置'
        print(f"{idx}. {eq.name} (ID: {eq.id}, 下次维保: {next_date})")
    
    choice = int(input("\n请选择器材 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(due_equipment):
        equipment = due_equipment[choice - 1]
        
        result, message = MaintenanceService.create_scheduled_maintenance(
            equipment.id, operator_id=current_user.id
        )
        
        print(f"\n{message}")
    
    input("\n按回车继续...")

def perform_maintenance_task():
    print_header("执行维保任务")
    
    scheduled_records = MaintenanceService.get_all_maintenance_records(status='scheduled')
    in_progress_records = MaintenanceService.get_all_maintenance_records(status='in_progress')
    all_records = scheduled_records + in_progress_records
    
    if not all_records:
        print("暂无待执行的维保任务")
        input("\n按回车继续...")
        return
    
    print("\n待执行维保任务:")
    for idx, record in enumerate(all_records, 1):
        status = "计划中" if record.status == 'scheduled' else "进行中"
        print(f"{idx}. {record.equipment.name if record.equipment else '未知'} "
              f"(状态: {status})")
    
    choice = int(input("\n请选择维保任务 (输入0返回): "))
    
    if choice == 0:
        return
    
    if 1 <= choice <= len(all_records):
        record = all_records[choice - 1]
        
        if record.status == 'scheduled':
            result, message = MaintenanceService.start_maintenance(
                record.id, current_user.id
            )
            print(f"\n{message}")
        
        print(f"\n请输入维保信息:")
        check_results = input("检查结果: ")
        issues_found = input("发现的问题 (无则留空): ")
        solutions = input("解决方案 (无则留空): ")
        
        result, message = MaintenanceService.complete_maintenance(
            record.id,
            check_results if check_results else None,
            issues_found if issues_found else None,
            solutions if solutions else None
        )
        
        print(f"\n{message}")
    
    input("\n按回车继续...")

def view_maintenance_records():
    print_header("维保记录")
    
    status_map = {
        'scheduled': '计划中',
        'in_progress': '进行中',
        'completed': '已完成',
        'cancelled': '已取消'
    }
    
    records = MaintenanceService.get_all_maintenance_records()
    
    if not records:
        print("暂无维保记录")
    else:
        print(f"{'编号':<15}{'器材名称':<20}{'状态':<10}{'维保日期':<15}")
        print("-"*65)
        for record in records:
            maint_date = record.maintenance_date.strftime('%Y-%m-%d') if record.maintenance_date else 'N/A'
            print(f"{record.record_number:<15}"
                  f"{record.equipment.name if record.equipment else '未知':<20}"
                  f"{status_map.get(record.status, record.status):<10}"
                  f"{maint_date:<15}")
    
    input("\n按回车继续...")

def generate_maintenance_report():
    print_header("生成维保报告")
    
    year = int(input("请输入年份: "))
    month = int(input("请输入月份: "))
    
    report, message = MaintenanceService.generate_monthly_maintenance_report(year, month)
    
    print(f"\n{'='*60}")
    print(f"{report['period']} 维保报告")
    print(f"{'='*60}")
    print(f"总维保次数: {report['total_maintenance']}")
    print(f"涉及器材数: {report['equipment_count']}")
    print(f"发现问题数: {report['issues_found']}")
    
    if report['by_category']:
        print(f"\n按类别统计:")
        for category, count in report['by_category'].items():
            print(f"  {category}: {count} 次")
    
    if report['details']:
        print(f"\n维保明细:")
        for detail in report['details']:
            print(f"\n器材: {detail['equipment_name']}")
            print(f"  维保日期: {detail['maintenance_date'].strftime('%Y-%m-%d') if detail['maintenance_date'] else 'N/A'}")
            print(f"  操作人: {detail['operator']}")
            if detail['issues_found']:
                print(f"  发现问题: {detail['issues_found']}")
            if detail['solutions']:
                print(f"  解决方案: {detail['solutions']}")
    
    input("\n按回车继续...")

def reminder_menu():
    while True:
        clear_screen()
        print_header("提醒中心")
        
        unread_count = len(ReminderService.get_unread_reminders(current_user.id))
        
        options = [
            f"查看未读提醒 ({unread_count}条)",
            "查看所有提醒",
            "标记所有为已读",
            "检查并生成新提醒"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_unread_reminders()
        elif choice == 2:
            view_all_reminders()
        elif choice == 3:
            mark_all_read()
        elif choice == 4:
            check_and_generate_reminders()

def view_unread_reminders():
    print_header("未读提醒")
    
    type_map = {
        'purchase_approval': '采购审批',
        'inventory_check': '盘点提醒',
        'maintenance_due': '维保提醒',
        'borrow_overdue': '逾期提醒',
        'budget_warning': '预算预警',
        'equipment_expiry': '器材到期',
        'repair_notification': '维修通知'
    }
    
    reminders = ReminderService.get_unread_reminders(current_user.id)
    
    if not reminders:
        print("暂无未读提醒")
    else:
        for idx, reminder in enumerate(reminders, 1):
            print(f"\n{'='*50}")
            print(f"{idx}. {reminder.title}")
            print(f"{'='*50}")
            print(f"类型: {type_map.get(reminder.reminder_type, reminder.reminder_type)}")
            print(f"内容: {reminder.content}")
            print(f"时间: {reminder.created_at.strftime('%Y-%m-%d %H:%M')}")
            
            mark_read = input("\n标记为已读? (y/n): ")
            if mark_read.lower() == 'y':
                ReminderService.mark_as_read(reminder.id)
    
    input("\n按回车继续...")

def view_all_reminders():
    print_header("所有提醒")
    
    type_map = {
        'purchase_approval': '采购审批',
        'inventory_check': '盘点提醒',
        'maintenance_due': '维保提醒',
        'borrow_overdue': '逾期提醒',
        'budget_warning': '预算预警',
        'equipment_expiry': '器材到期',
        'repair_notification': '维修通知'
    }
    
    reminders = ReminderService.get_reminders_by_user(current_user.id)
    
    if not reminders:
        print("暂无提醒")
    else:
        print(f"{'序号':<6}{'标题':<25}{'类型':<12}{'状态':<8}")
        print("-"*55)
        for idx, reminder in enumerate(reminders, 1):
            status = "已读" if reminder.is_read else "未读"
            print(f"{idx:<6}{reminder.title[:22]:<25}"
                  f"{type_map.get(reminder.reminder_type, reminder.reminder_type)[:10]:<12}"
                  f"{status:<8}")
        
        print("\n输入序号查看详情 (输入0返回): ")
        choice = int(input())
        
        if choice == 0:
            return
        
        if 1 <= choice <= len(reminders):
            reminder = reminders[choice - 1]
            print(f"\n{'='*50}")
            print(f"标题: {reminder.title}")
            print(f"{'='*50}")
            print(f"类型: {type_map.get(reminder.reminder_type, reminder.reminder_type)}")
            print(f"内容: {reminder.content}")
            print(f"创建时间: {reminder.created_at.strftime('%Y-%m-%d %H:%M')}")
    
    input("\n按回车继续...")

def mark_all_read():
    print_header("标记所有为已读")
    
    count, message = ReminderService.mark_all_as_read(current_user.id)
    print(f"\n{message} (共{count}条)")
    input("\n按回车继续...")

def check_and_generate_reminders():
    print_header("检查并生成新提醒")
    
    count, message = ReminderService.check_and_create_reminders()
    print(f"\n{message}")
    input("\n按回车继续...")

def main_menu():
    while True:
        clear_screen()
        print_header("体育馆器材设备管理系统")
        
        if current_user:
            print(f"当前用户: {current_user.name} ({get_role_name(current_user.role)})")
            unread_count = len(ReminderService.get_unread_reminders(current_user.id))
            if unread_count > 0:
                print(f"未读提醒: {unread_count} 条")
        print()
        
        options = []
        
        if current_user.role in ['student', 'teacher']:
            options = [
                "预约器材",
                "我的预约",
                "借用器材",
                "我的借用记录"
            ]
        elif current_user.role == 'venue_admin':
            options = [
                "器材管理",
                "采购管理",
                "借用审批与管理",
                "预约管理",
                "报修报废管理",
                "盘点管理",
                "巡检保养管理",
                "处罚赔偿管理",
                "库存预警管理",
                "统计报表",
                "场馆管理"
            ]
        elif current_user.role == 'super_admin':
            options = [
                "器材管理",
                "采购管理",
                "借用审批与管理",
                "预约管理",
                "报修报废管理",
                "盘点管理",
                "巡检保养管理",
                "处罚赔偿管理",
                "库存预警管理",
                "统计报表",
                "场馆管理",
                "用户管理",
                "系统管理"
            ]
        elif current_user.role == 'repair_staff':
            options = [
                "维修任务管理",
                "我的维修记录",
                "巡检保养执行"
            ]
        else:
            options = [
                "器材管理",
                "采购管理",
                "借用调拨管理",
                "报修报废管理",
                "盘点管理",
                "巡检保养管理",
                "提醒中心"
            ]
        
        options.append("提醒中心")
        
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            print("正在退出系统...")
            return
        
        option_idx = choice - 1
        
        if current_user.role in ['student', 'teacher']:
            if option_idx == 0:
                create_reservation_ui()
            elif option_idx == 1:
                view_my_reservations()
            elif option_idx == 2:
                apply_borrow()
            elif option_idx == 3:
                view_my_borrows()
            elif option_idx == 4:
                reminder_menu()
        
        elif current_user.role == 'venue_admin':
            if option_idx == 0:
                equipment_management_menu()
            elif option_idx == 1:
                purchase_management_menu()
            elif option_idx == 2:
                borrow_management_menu()
            elif option_idx == 3:
                reservation_management_menu()
            elif option_idx == 4:
                repair_management_menu()
            elif option_idx == 5:
                inventory_management_menu()
            elif option_idx == 6:
                maintenance_management_menu()
            elif option_idx == 7:
                penalty_management_menu()
            elif option_idx == 8:
                inventory_alert_menu()
            elif option_idx == 9:
                report_management_menu()
            elif option_idx == 10:
                venue_management_menu()
            elif option_idx == 11:
                reminder_menu()
        
        elif current_user.role == 'super_admin':
            if option_idx == 0:
                equipment_management_menu()
            elif option_idx == 1:
                purchase_management_menu()
            elif option_idx == 2:
                borrow_management_menu()
            elif option_idx == 3:
                reservation_management_menu()
            elif option_idx == 4:
                repair_management_menu()
            elif option_idx == 5:
                inventory_management_menu()
            elif option_idx == 6:
                maintenance_management_menu()
            elif option_idx == 7:
                penalty_management_menu()
            elif option_idx == 8:
                inventory_alert_menu()
            elif option_idx == 9:
                report_management_menu()
            elif option_idx == 10:
                venue_management_menu()
            elif option_idx == 11:
                user_management_menu()
            elif option_idx == 12:
                system_management_menu()
            elif option_idx == 13:
                reminder_menu()
        
        elif current_user.role == 'repair_staff':
            if option_idx == 0:
                repair_staff_menu()
            elif option_idx == 1:
                view_my_repairs()
            elif option_idx == 2:
                perform_maintenance_task()
            elif option_idx == 3:
                reminder_menu()
        
        else:
            if option_idx == 0:
                equipment_management_menu()
            elif option_idx == 1:
                purchase_management_menu()
            elif option_idx == 2:
                borrow_management_menu()
            elif option_idx == 3:
                repair_management_menu()
            elif option_idx == 4:
                inventory_management_menu()
            elif option_idx == 5:
                maintenance_management_menu()
            elif option_idx == 6:
                reminder_menu()

def create_reservation_ui():
    print_header("预约器材")
    
    venues = VenueService.get_all_venues(is_active=True)
    if not venues:
        print("暂无开放的场馆")
        input("\n按回车继续...")
        return
    
    print("\n可用场馆:")
    for idx, v in enumerate(venues, 1):
        print(f"{idx}. {v.name} ({v.open_time_start} - {v.open_time_end})")
    
    venue_choice = get_user_choice(len(venues))
    if venue_choice == 0:
        return
    
    venue = venues[venue_choice - 1]
    
    date_str = input("\n请输入预约日期 (YYYY-MM-DD) [今天]: ")
    if not date_str:
        reservation_date = datetime.now().date()
    else:
        try:
            reservation_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            print("日期格式错误，请使用 YYYY-MM-DD 格式")
            input("\n按回车继续...")
            return
    
    slots, message = VenueService.get_available_time_slots(venue.id, reservation_date)
    
    if not slots:
        print(f"该日期场馆不可用: {message}")
        input("\n按回车继续...")
        return
    
    print(f"\n{reservation_date} 可用时间段:")
    for idx, slot in enumerate(slots, 1):
        status = "✅ 可用" if slot['is_available'] else "❌ 已预约"
        print(f"{idx}. {slot['start_time']} - {slot['end_time']} {status}")
    
    slot_choice = int(input("\n请选择时间段 (输入0返回): "))
    if slot_choice == 0:
        return
    
    if 1 <= slot_choice <= len(slots):
        slot = slots[slot_choice - 1]
        if not slot['is_available']:
            print("该时间段已被预约")
            input("\n按回车继续...")
            return
        
        equipment_list = EquipmentService.get_all_equipment(
            venue_id=venue.id, status='available'
        )
        
        if not equipment_list:
            print("该场馆暂无可预约器材")
            input("\n按回车继续...")
            return
        
        print(f"\n{venue.name} 可用器材:")
        for idx, eq in enumerate(equipment_list, 1):
            category = eq.category.name if eq.category else '未知'
            print(f"{idx}. {eq.name} ({category})")
        
        eq_choice = int(input("\n请选择器材 (输入0返回): "))
        if eq_choice == 0:
            return
        
        if 1 <= eq_choice <= len(equipment_list):
            equipment = equipment_list[eq_choice - 1]
            
            purpose = input("预约用途: ")
            
            result, message = ReservationService.create_reservation(
                user_id=current_user.id,
                equipment_id=equipment.id,
                venue_id=venue.id,
                reservation_date=reservation_date,
                start_time=slot['start_time'],
                end_time=slot['end_time'],
                quantity=1,
                purpose=purpose if purpose else None
            )
            
            print(f"\n{message}")
            if result:
                print(f"预约编号: {result.reservation_number}")
                print(f"取货截止时间: {result.pickup_deadline.strftime('%Y-%m-%d %H:%M')}")
    
    input("\n按回车继续...")

def view_my_reservations():
    print_header("我的预约")
    
    reservations = ReservationService.get_reservations_by_user(current_user.id)
    
    if not reservations:
        print("暂无预约记录")
        input("\n按回车继续...")
        return
    
    status_names = {
        'pending': '待审批',
        'approved': '已批准',
        'confirmed': '已确认',
        'picked_up': '已取货',
        'completed': '已完成',
        'cancelled': '已取消',
        'timeout': '超时取消'
    }
    
    print(f"{'编号':<15}{'器材':<20}{'日期':<15}{'时间段':<15}{'状态':<10}")
    print("-"*80)
    for r in reservations:
        date_str = r.reservation_date.strftime('%Y-%m-%d') if r.reservation_date else 'N/A'
        time_str = f"{r.start_time} - {r.end_time}"
        print(f"{r.reservation_number:<15}"
              f"{r.equipment.name if r.equipment else '未知':<20}"
              f"{date_str:<15}"
              f"{time_str:<15}"
              f"{status_names.get(r.status, r.status):<10}")
    
    print("\n操作选项:")
    print("1. 取消预约")
    print("2. 查看详情")
    print("0. 返回")
    
    choice = get_user_choice(2)
    
    if choice == 1 or choice == 2:
        reservation_number = input("请输入预约编号: ")
        reservation = Reservation.query.filter_by(
            reservation_number=reservation_number,
            user_id=current_user.id
        ).first()
        
        if not reservation:
            print("预约不存在")
        elif choice == 1:
            if reservation.status in ['pending', 'approved', 'confirmed']:
                reason = input("取消原因: ")
                result, message = ReservationService.cancel_reservation(
                    reservation.id, current_user.id, reason if reason else None
                )
                print(f"\n{message}")
            else:
                print("该预约无法取消")
        elif choice == 2:
            print(f"\n{'='*50}")
            print(f"预约详情")
            print(f"{'='*50}")
            print(f"预约编号: {reservation.reservation_number}")
            print(f"器材: {reservation.equipment.name if reservation.equipment else '未知'}")
            print(f"场馆: {reservation.venue.name if reservation.venue else '未知'}")
            print(f"日期: {reservation.reservation_date.strftime('%Y-%m-%d') if reservation.reservation_date else 'N/A'}")
            print(f"时间: {reservation.start_time} - {reservation.end_time}")
            print(f"状态: {status_names.get(reservation.status, reservation.status)}")
            print(f"用途: {reservation.purpose or '未填写'}")
    
    input("\n按回车继续...")

def reservation_management_menu():
    while True:
        clear_screen()
        print_header("预约管理")
        
        options = [
            "查看待审批预约",
            "查看所有预约",
            "查看超时取消记录",
            "检查超时预约"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_pending_reservations()
        elif choice == 2:
            view_all_reservations()
        elif choice == 3:
            view_timeout_reservations()
        elif choice == 4:
            check_timeout_reservations_ui()

def view_pending_reservations():
    print_header("待审批预约")
    
    pending_reservations = Reservation.query.filter_by(status='pending').all()
    
    if not pending_reservations:
        print("暂无待审批预约")
        input("\n按回车继续...")
        return
    
    print(f"{'编号':<15}{'申请人':<10}{'器材':<20}{'日期':<15}{'状态':<10}")
    print("-"*75)
    for idx, r in enumerate(pending_reservations, 1):
        date_str = r.reservation_date.strftime('%Y-%m-%d') if r.reservation_date else 'N/A'
        print(f"{r.reservation_number:<15}"
              f"{r.user.name if r.user else '未知':<10}"
              f"{r.equipment.name if r.equipment else '未知':<20}"
              f"{date_str:<15}"
              f"待审批")
        
        print(f"\n操作选项 (预约 #{idx}):")
        print("1. 批准")
        print("2. 拒绝")
        print("3. 跳过")
        print("0. 退出")
        
        action = get_user_choice(3)
        
        if action == 1:
            result, message = ReservationService.approve_reservation(r.id, current_user.id)
            print(f"\n{message}")
        elif action == 2:
            reason = input("拒绝原因: ")
            result, message = ReservationService.reject_reservation(r.id, reason if reason else None)
            print(f"\n{message}")
        elif action == 0:
            break
    
    input("\n按回车继续...")

def view_all_reservations():
    print_header("所有预约")
    
    reservations = Reservation.query.order_by(Reservation.created_at.desc()).limit(50).all()
    
    if not reservations:
        print("暂无预约记录")
        input("\n按回车继续...")
        return
    
    status_names = {
        'pending': '待审批',
        'approved': '已批准',
        'confirmed': '已确认',
        'picked_up': '已取货',
        'completed': '已完成',
        'cancelled': '已取消',
        'timeout': '超时取消'
    }
    
    print(f"{'编号':<15}{'申请人':<10}{'器材':<20}{'日期':<15}{'状态':<10}")
    print("-"*75)
    for r in reservations:
        date_str = r.reservation_date.strftime('%Y-%m-%d') if r.reservation_date else 'N/A'
        print(f"{r.reservation_number:<15}"
              f"{r.user.name if r.user else '未知':<10}"
              f"{r.equipment.name if r.equipment else '未知':<20}"
              f"{date_str:<15}"
              f"{status_names.get(r.status, r.status):<10}")
    
    input("\n按回车继续...")

def view_timeout_reservations():
    print_header("超时取消记录")
    
    timeout_reservations = Reservation.query.filter_by(status='timeout').order_by(
        Reservation.pickup_deadline.desc()
    ).limit(50).all()
    
    if not timeout_reservations:
        print("暂无超时取消记录")
        input("\n按回车继续...")
        return
    
    print(f"{'编号':<15}{'申请人':<10}{'器材':<20}{'取货截止':<20}")
    print("-"*70)
    for r in timeout_reservations:
        deadline = r.pickup_deadline.strftime('%Y-%m-%d %H:%M') if r.pickup_deadline else 'N/A'
        print(f"{r.reservation_number:<15}"
              f"{r.user.name if r.user else '未知':<10}"
              f"{r.equipment.name if r.equipment else '未知':<20}"
              f"{deadline:<20}")
    
    input("\n按回车继续...")

def check_timeout_reservations_ui():
    print_header("检查超时预约")
    
    timeout_reservations = ReservationService.check_timeout_reservations()
    
    if not timeout_reservations:
        print("检查完成，无新的超时预约")
    else:
        print(f"发现 {len(timeout_reservations)} 条超时预约，已自动取消")
        for r in timeout_reservations:
            print(f"  - {r.reservation_number}: {r.equipment.name if r.equipment else '未知'}")
    
    input("\n按回车继续...")

def penalty_management_menu():
    while True:
        clear_screen()
        print_header("处罚赔偿管理")
        
        options = [
            "查看待处理逾期处罚",
            "查看所有逾期处罚",
            "查看损坏赔偿记录",
            "登记损坏赔偿",
            "查看用户处罚汇总"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_pending_penalties()
        elif choice == 2:
            view_all_penalties()
        elif choice == 3:
            view_compensations()
        elif choice == 4:
            register_compensation_ui()
        elif choice == 5:
            view_user_penalty_summary()

def view_pending_penalties():
    print_header("待处理逾期处罚")
    
    penalties = PenaltyService.get_all_penalties(status='pending')
    
    if not penalties:
        print("暂无待处理逾期处罚")
        input("\n按回车继续...")
        return
    
    print(f"{'编号':<15}{'用户':<10}{'逾期天数':<10}{'罚款金额':<12}{'状态':<10}")
    print("-"*65)
    for p in penalties:
        print(f"{p.penalty_number:<15}"
              f"{p.user.name if p.user else '未知':<10}"
              f"{p.overdue_days:<10}"
              f"{p.penalty_amount:<12.2f}"
              f"待处理")
        
        print(f"\n操作选项:")
        print("1. 标记已缴纳")
        print("2. 豁免罚款")
        print("3. 跳过")
        print("0. 退出")
        
        action = get_user_choice(3)
        
        if action == 1:
            method = input("支付方式 (现金/转账): ") or '现金'
            result, message = PenaltyService.pay_penalty(p.id, method)
            print(f"\n{message}")
        elif action == 2:
            reason = input("豁免原因: ")
            result, message = PenaltyService.waive_penalty(p.id, reason if reason else None)
            print(f"\n{message}")
        elif action == 0:
            break
    
    input("\n按回车继续...")

def view_all_penalties():
    print_header("所有逾期处罚")
    
    penalties = PenaltyService.get_all_penalties()
    
    if not penalties:
        print("暂无逾期处罚记录")
        input("\n按回车继续...")
        return
    
    status_names = {
        'pending': '待处理',
        'paid': '已缴纳',
        'waived': '已豁免',
        'cancelled': '已取消'
    }
    
    print(f"{'编号':<15}{'用户':<10}{'逾期天数':<10}{'罚款金额':<12}{'状态':<10}")
    print("-"*65)
    for p in penalties:
        print(f"{p.penalty_number:<15}"
              f"{p.user.name if p.user else '未知':<10}"
              f"{p.overdue_days:<10}"
              f"{p.penalty_amount:<12.2f}"
              f"{status_names.get(p.status, p.status):<10}")
    
    input("\n按回车继续...")

def view_compensations():
    print_header("损坏赔偿记录")
    
    compensations = PenaltyService.get_all_compensations()
    
    if not compensations:
        print("暂无损坏赔偿记录")
        input("\n按回车继续...")
        return
    
    damage_levels = {
        'minor': '轻微',
        'moderate': '中度',
        'severe': '严重',
        'total_loss': '全损'
    }
    
    status_names = {
        'pending': '待评估',
        'assessed': '已评估',
        'paid': '已支付',
        'waived': '已豁免',
        'cancelled': '已取消'
    }
    
    print(f"{'编号':<15}{'用户':<10}{'损坏程度':<10}{'赔偿金额':<12}{'状态':<10}")
    print("-"*65)
    for c in compensations:
        print(f"{c.compensation_number:<15}"
              f"{c.user.name if c.user else '未知':<10}"
              f"{damage_levels.get(c.damage_level, c.damage_level):<10}"
              f"{c.compensation_amount:<12.2f}"
              f"{status_names.get(c.status, c.status):<10}")
    
    input("\n按回车继续...")

def register_compensation_ui():
    print_header("登记损坏赔偿")
    
    borrow_number = input("请输入借用记录编号 (可选): ")
    
    if borrow_number:
        borrow_record = BorrowRecord.query.filter_by(borrow_number=borrow_number).first()
        if not borrow_record:
            print("借用记录不存在")
            input("\n按回车继续...")
            return
        
        user_id = borrow_record.borrower_id
        equipment_id = borrow_record.equipment_id
    else:
        username = input("用户名称/ID: ")
        equipment_name = input("器材名称/ID: ")
        
        user = User.query.filter(User.name.like(f'%{username}%')).first()
        equipment = Equipment.query.filter(Equipment.name.like(f'%{equipment_name}%')).first()
        
        if not user or not equipment:
            print("用户或器材不存在")
            input("\n按回车继续...")
            return
        
        user_id = user.id
        equipment_id = equipment.id
        borrow_record = None
    
    print("\n损坏程度选项:")
    print("1. 轻微损坏")
    print("2. 中度损坏")
    print("3. 严重损坏")
    print("4. 全损")
    
    level_choice = get_user_choice(4)
    levels = ['minor', 'moderate', 'severe', 'total_loss']
    damage_level = levels[level_choice - 1]
    
    damage_description = input("损坏描述: ")
    repair_cost = float(input("维修成本 (元): "))
    
    result, message = PenaltyService.create_damage_compensation(
        user_id=user_id,
        borrow_record_id=borrow_record.id if borrow_record else None,
        equipment_id=equipment_id,
        damage_level=damage_level,
        damage_description=damage_description,
        repair_cost=repair_cost,
        assessor_id=current_user.id
    )
    
    print(f"\n{message}")
    if result:
        print(f"赔偿编号: {result.compensation_number}")
        print(f"赔偿金额: {result.compensation_amount:.2f} 元")
    
    input("\n按回车继续...")

def view_user_penalty_summary():
    print_header("用户处罚汇总")
    
    username = input("请输入用户名称/ID (回车查看所有): ")
    
    if username:
        user = User.query.filter(
            db.or_(User.name.like(f'%{username}%'), User.username.like(f'%{username}%'))
        ).first()
        
        if not user:
            print("用户不存在")
            input("\n按回车继续...")
            return
        
        summary = PenaltyService.get_user_penalty_summary(user.id)
        
        print(f"\n{'='*50}")
        print(f"用户: {user.name} ({get_role_name(user.role)})")
        print(f"{'='*50}")
        print(f"逾期次数: {summary['overdue_count']}")
        print(f"逾期罚款总额: {summary['total_penalty_amount']:.2f} 元")
        print(f"  - 已缴纳: {summary['paid_penalty']:.2f} 元")
        print(f"  - 待缴纳: {summary['pending_penalty']:.2f} 元")
        print(f"损坏赔偿次数: {summary['damage_count']}")
        print(f"损坏赔偿总额: {summary['total_compensation_amount']:.2f} 元")
        print(f"  - 已支付: {summary['paid_compensation']:.2f} 元")
        print(f"  - 待支付: {summary['pending_compensation']:.2f} 元")
    else:
        users = User.query.filter(User.overdue_count > 0).all()
        
        if not users:
            print("暂无有处罚记录的用户")
        else:
            print(f"{'用户':<15}{'逾期次数':<10}{'逾期罚款':<12}")
            print("-"*40)
            for u in users:
                summary = PenaltyService.get_user_penalty_summary(u.id)
                print(f"{u.name:<15}"
                      f"{summary['overdue_count']:<10}"
                      f"{summary['total_penalty_amount']:<12.2f}")
    
    input("\n按回车继续...")

def inventory_alert_menu():
    while True:
        clear_screen()
        print_header("库存预警管理")
        
        active_alerts = InventoryAlertService.get_active_alerts()
        
        options = [
            f"查看活跃预警 ({len(active_alerts)}条)",
            "检查库存预警",
            "检查器材到期预警",
            "查看所有预警记录",
            "生成采购建议"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_active_alerts()
        elif choice == 2:
            check_low_stock_alerts_ui()
        elif choice == 3:
            check_expiring_alerts_ui()
        elif choice == 4:
            view_all_alerts()
        elif choice == 5:
            generate_purchase_suggestion_ui()

def view_active_alerts():
    print_header("活跃预警")
    
    alerts = InventoryAlertService.get_active_alerts()
    
    if not alerts:
        print("暂无活跃预警")
        input("\n按回车继续...")
        return
    
    alert_types = {
        'low_stock': '库存不足',
        'expiring': '即将到期',
        'overdue_maintenance': '维保逾期'
    }
    
    print(f"{'编号':<15}{'类型':<12}{'器材':<20}{'当前库存':<10}{'最低库存':<10}")
    print("-"*80)
    for a in alerts:
        print(f"{a.alert_number:<15}"
              f"{alert_types.get(a.alert_type, a.alert_type):<12}"
              f"{a.equipment.name if a.equipment else '未知':<20}"
              f"{a.current_quantity:<10}"
              f"{a.min_quantity:<10}")
        
        print(f"\n操作选项:")
        print("1. 标记已解决")
        print("2. 忽略预警")
        print("3. 跳过")
        print("0. 退出")
        
        action = get_user_choice(3)
        
        if action == 1:
            notes = input("解决说明: ")
            result, message = InventoryAlertService.resolve_alert(
                a.id, current_user.id, notes if notes else None
            )
            print(f"\n{message}")
        elif action == 2:
            result, message = InventoryAlertService.dismiss_alert(a.id, current_user.id)
            print(f"\n{message}")
        elif action == 0:
            break
    
    input("\n按回车继续...")

def check_low_stock_alerts_ui():
    print_header("检查库存预警")
    
    alerts = InventoryAlertService.check_low_stock_alerts()
    
    if not alerts:
        print("检查完成，无新增库存预警")
    else:
        print(f"发现 {len(alerts)} 条库存不足预警")
        for a in alerts:
            print(f"  - {a.equipment.name if a.equipment else '未知'}: "
                  f"当前库存 {a.current_quantity}, 最低库存 {a.min_quantity}")
    
    input("\n按回车继续...")

def check_expiring_alerts_ui():
    print_header("检查器材到期预警")
    
    alerts = InventoryAlertService.check_expiring_alerts()
    
    if not alerts:
        print("检查完成，无新增器材到期预警")
    else:
        print(f"发现 {len(alerts)} 条器材即将到期预警")
        for a in alerts:
            print(f"  - {a.equipment.name if a.equipment else '未知'}")
    
    input("\n按回车继续...")

def view_all_alerts():
    print_header("所有预警记录")
    
    all_alerts = []
    for alert_type in ['low_stock', 'expiring', 'overdue_maintenance']:
        alerts = InventoryAlert.query.filter_by(alert_type=alert_type).order_by(
            InventoryAlert.created_at.desc()
        ).limit(20).all()
        all_alerts.extend(alerts)
    
    if not all_alerts:
        print("暂无预警记录")
        input("\n按回车继续...")
        return
    
    alert_types = {
        'low_stock': '库存不足',
        'expiring': '即将到期',
        'overdue_maintenance': '维保逾期'
    }
    
    status_names = {
        'active': '活跃',
        'resolved': '已解决',
        'dismissed': '已忽略'
    }
    
    print(f"{'编号':<15}{'类型':<12}{'器材':<20}{'状态':<10}")
    print("-"*60)
    for a in all_alerts:
        print(f"{a.alert_number:<15}"
              f"{alert_types.get(a.alert_type, a.alert_type):<12}"
              f"{a.equipment.name if a.equipment else '未知':<20}"
              f"{status_names.get(a.status, a.status):<10}")
    
    input("\n按回车继续...")

def generate_purchase_suggestion_ui():
    print_header("生成采购建议")
    
    active_alerts = InventoryAlertService.get_active_alerts(alert_type='low_stock')
    
    if not active_alerts:
        print("暂无库存不足预警，无需采购")
        input("\n按回车继续...")
        return
    
    print(f"发现 {len(active_alerts)} 条库存不足预警")
    print(f"\n采购建议:")
    print(f"{'器材':<20}{'当前库存':<10}{'建议采购':<10}")
    print("-"*45)
    
    for alert in active_alerts:
        suggestion, message = InventoryAlertService.create_purchase_suggestion(alert.id)
        if suggestion:
            print(f"{suggestion['equipment_name']:<20}"
                  f"{suggestion['current_quantity']:<10}"
                  f"{suggestion['suggested_quantity']:<10}")
    
    print("\n是否自动生成采购申请?")
    print("1. 是")
    print("2. 否")
    
    choice = get_user_choice(2)
    
    if choice == 1:
        for alert in active_alerts:
            result, message = InventoryAlertService.auto_generate_purchase_request(
                alert.id, current_user.id
            )
            if result:
                print(f"已生成采购申请: {result.request_number}")
    
    input("\n按回车继续...")

def report_management_menu():
    while True:
        clear_screen()
        print_header("统计报表")
        
        options = [
            "器材借用统计",
            "维修频次统计",
            "耗材消耗统计",
            "场馆使用排行",
            "器材调配建议",
            "导出报表到Excel"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_borrow_statistics()
        elif choice == 2:
            view_repair_statistics()
        elif choice == 3:
            view_consumable_statistics()
        elif choice == 4:
            view_venue_ranking()
        elif choice == 5:
            view_allocation_suggestions()
        elif choice == 6:
            export_report_ui()

def view_borrow_statistics():
    print_header("器材借用统计")
    
    start_date_str = input("开始日期 (YYYY-MM-DD) [本月初]: ")
    end_date_str = input("结束日期 (YYYY-MM-DD) [今天]: ")
    
    start_date = None
    end_date = None
    
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误")
    
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误")
    
    statistics = ReportService.get_borrow_statistics(start_date, end_date)
    
    if not statistics:
        print("暂无统计数据")
        input("\n按回车继续...")
        return
    
    print(f"\n借用统计排行 (前20名):")
    print(f"{'排名':<6}{'器材':<20}{'类别':<15}{'借用次数':<10}{'借用人次':<10}")
    print("-"*65)
    for idx, item in enumerate(statistics[:20], 1):
        print(f"{idx:<6}"
              f"{item['equipment_name']:<20}"
              f"{item['category']:<15}"
              f"{item['borrow_count']:<10}"
              f"{item['borrower_count']:<10}")
    
    input("\n按回车继续...")

def view_repair_statistics():
    print_header("维修频次统计")
    
    start_date_str = input("开始日期 (YYYY-MM-DD) [本月初]: ")
    end_date_str = input("结束日期 (YYYY-MM-DD) [今天]: ")
    
    start_date = None
    end_date = None
    
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误")
    
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误")
    
    statistics = ReportService.get_repair_statistics(start_date, end_date)
    
    if not statistics:
        print("暂无统计数据")
        input("\n按回车继续...")
        return
    
    total_cost = sum(item['total_cost'] for item in statistics)
    
    print(f"\n维修统计 (总费用: {total_cost:.2f} 元):")
    print(f"{'器材':<20}{'类别':<15}{'维修次数':<10}{'维修费用':<12}")
    print("-"*60)
    for item in statistics[:20]:
        print(f"{item['equipment_name']:<20}"
              f"{item['category']:<15}"
              f"{item['repair_count']:<10}"
              f"{item['total_cost']:<12.2f}")
    
    input("\n按回车继续...")

def view_consumable_statistics():
    print_header("耗材消耗统计")
    
    statistics = ReportService.get_consumable_statistics()
    
    if not statistics:
        print("暂无耗材数据")
        input("\n按回车继续...")
        return
    
    print(f"\n耗材库存状态:")
    print(f"{'器材':<20}{'类别':<15}{'当前库存':<10}{'最低库存':<10}{'状态':<10}")
    print("-"*70)
    for item in statistics:
        status = "⚠️ 不足" if item['is_low_stock'] else "正常"
        print(f"{item['equipment_name']:<20}"
              f"{item['category']:<15}"
              f"{item['stock_quantity']:<10}"
              f"{item['min_stock_quantity']:<10}"
              f"{status:<10}")
    
    input("\n按回车继续...")

def view_venue_ranking():
    print_header("场馆使用排行")
    
    start_date_str = input("开始日期 (YYYY-MM-DD) [本月初]: ")
    end_date_str = input("结束日期 (YYYY-MM-DD) [今天]: ")
    
    start_date = None
    end_date = None
    
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误")
    
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        except ValueError:
            print("日期格式错误")
    
    ranking = ReportService.get_venue_usage_ranking(start_date, end_date)
    
    if not ranking:
        print("暂无统计数据")
        input("\n按回车继续...")
        return
    
    print(f"\n场馆使用排行:")
    print(f"{'排名':<6}{'场馆':<20}{'借用次数':<10}{'器材数量':<10}{'使用率':<10}")
    print("-"*60)
    for idx, item in enumerate(ranking, 1):
        print(f"{idx:<6}"
              f"{item['venue_name']:<20}"
              f"{item['borrow_count']:<10}"
              f"{item['equipment_count']:<10}"
              f"{item['usage_rate']:.2%}")
    
    input("\n按回车继续...")

def view_allocation_suggestions():
    print_header("器材调配建议")
    
    suggestions = ReportService.get_equipment_allocation_suggestions()
    
    if not suggestions:
        print("暂无需调配的器材")
        input("\n按回车继续...")
        return
    
    print(f"\n器材调配建议:")
    print(f"{'器材':<20}{'源场馆':<15}{'目标场馆':<15}{'原因':<30}")
    print("-"*85)
    for item in suggestions[:10]:
        print(f"{item['equipment_name']:<20}"
              f"{item['from_venue_name']:<15}"
              f"{item['to_venue_name']:<15}"
              f"{item['reason'][:28]:<30}")
    
    input("\n按回车继续...")

def export_report_ui():
    print_header("导出报表到Excel")
    
    if not EXCEL_AVAILABLE:
        print("未安装 openpyxl，请先运行: pip install openpyxl")
        input("\n按回车继续...")
        return
    
    options = [
        "器材借用统计报表",
        "维修频次统计报表",
        "耗材消耗统计报表",
        "场馆使用排行报表"
    ]
    print_menu(options)
    choice = get_user_choice(len(options))
    
    if choice == 0:
        return
    
    report_types = ['borrow', 'repair', 'consumable', 'venue_ranking']
    report_type = report_types[choice - 1]
    
    data = None
    
    if report_type == 'borrow':
        data = ReportService.get_borrow_statistics()
    elif report_type == 'repair':
        data = ReportService.get_repair_statistics()
    elif report_type == 'consumable':
        data = ReportService.get_consumable_statistics()
    elif report_type == 'venue_ranking':
        data = ReportService.get_venue_usage_ranking()
    
    if not data:
        print("暂无数据可导出")
        input("\n按回车继续...")
        return
    
    filename, message = ReportService.export_to_excel(report_type, data)
    
    print(f"\n{message}")
    input("\n按回车继续...")

def venue_management_menu():
    while True:
        clear_screen()
        print_header("场馆管理")
        
        options = [
            "查看所有场馆",
            "添加新场馆",
            "修改场馆信息",
            "修改开放时间",
            "查看场馆统计"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_all_venues_ui()
        elif choice == 2:
            add_new_venue_ui()
        elif choice == 3:
            update_venue_ui()
        elif choice == 4:
            update_venue_hours_ui()
        elif choice == 5:
            view_venue_statistics_ui()

def view_all_venues_ui():
    print_header("所有场馆")
    
    venues = VenueService.get_all_venues()
    
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print(f"{'ID':<6}{'名称':<20}{'位置':<20}{'开放时间':<20}{'状态':<8}")
    print("-"*75)
    for v in venues:
        status = "开放" if v.is_active else "关闭"
        time_str = f"{v.open_time_start}-{v.open_time_end}"
        print(f"{v.id:<6}"
              f"{v.name:<20}"
              f"{v.location or '未设置':<20}"
              f"{time_str:<20}"
              f"{status:<8}")
    
    input("\n按回车继续...")

def add_new_venue_ui():
    print_header("添加新场馆")
    
    name = input("场馆名称: ")
    location = input("位置: ")
    annual_budget = float(input("年度预算 (元): ") or 0)
    capacity = int(input("容纳人数: ") or 0)
    open_time_start = input("开放开始时间 (HH:MM) [08:00]: ") or '08:00'
    open_time_end = input("开放结束时间 (HH:MM) [22:00]: ") or '22:00'
    
    print("\n开放日期 (1-7 代表周一到周日，用逗号分隔):")
    print("例如: 1,2,3,4,5 表示周一到周五开放")
    open_days = input("开放日期 [1,2,3,4,5,6,7]: ") or '1,2,3,4,5,6,7'
    
    result, message = VenueService.create_venue(
        name=name,
        location=location if location else None,
        annual_budget=annual_budget,
        capacity=capacity,
        open_time_start=open_time_start,
        open_time_end=open_time_end,
        open_days=open_days
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def update_venue_ui():
    print_header("修改场馆信息")
    
    venues = VenueService.get_all_venues()
    
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print("\n选择场馆:")
    for idx, v in enumerate(venues, 1):
        print(f"{idx}. {v.name}")
    
    choice = get_user_choice(len(venues))
    
    if choice == 0:
        return
    
    venue = venues[choice - 1]
    
    print(f"\n当前信息:")
    print(f"名称: {venue.name}")
    print(f"位置: {venue.location or '未设置'}")
    print(f"年度预算: {venue.annual_budget:.2f} 元")
    print(f"容纳人数: {venue.capacity}")
    print(f"状态: {'开放' if venue.is_active else '关闭'}")
    
    print("\n输入新信息 (直接回车保留原有值):")
    new_name = input(f"名称 ({venue.name}): ") or venue.name
    new_location = input(f"位置 ({venue.location or '未设置'}): ")
    new_budget = input(f"年度预算 ({venue.annual_budget}): ")
    new_capacity = input(f"容纳人数 ({venue.capacity}): ")
    
    updates = {'name': new_name}
    if new_location:
        updates['location'] = new_location
    if new_budget:
        updates['annual_budget'] = float(new_budget)
    if new_capacity:
        updates['capacity'] = int(new_capacity)
    
    result, message = VenueService.update_venue(venue.id, **updates)
    print(f"\n{message}")
    input("\n按回车继续...")

def update_venue_hours_ui():
    print_header("修改开放时间")
    
    venues = VenueService.get_all_venues()
    
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print("\n选择场馆:")
    for idx, v in enumerate(venues, 1):
        time_str = f"{v.open_time_start}-{v.open_time_end}"
        print(f"{idx}. {v.name} ({time_str})")
    
    choice = get_user_choice(len(venues))
    
    if choice == 0:
        return
    
    venue = venues[choice - 1]
    
    print(f"\n当前开放时间: {venue.open_time_start} - {venue.open_time_end}")
    print(f"当前开放日期: {venue.open_days}")
    
    new_start = input("新的开放开始时间 (HH:MM): ")
    new_end = input("新的开放结束时间 (HH:MM): ")
    new_days = input("新的开放日期 (1-7,用逗号分隔): ")
    
    if new_start or new_end or new_days:
        start = new_start if new_start else venue.open_time_start
        end = new_end if new_end else venue.open_time_end
        days = new_days if new_days else venue.open_days
        
        result, message = VenueService.update_open_hours(venue.id, start, end, days)
        print(f"\n{message}")
    
    input("\n按回车继续...")

def view_venue_statistics_ui():
    print_header("场馆统计")
    
    venues = VenueService.get_all_venues()
    
    if not venues:
        print("暂无场馆")
        input("\n按回车继续...")
        return
    
    print("\n选择场馆:")
    for idx, v in enumerate(venues, 1):
        print(f"{idx}. {v.name}")
    
    choice = get_user_choice(len(venues))
    
    if choice == 0:
        return
    
    venue = venues[choice - 1]
    
    stats, message = VenueService.get_venue_statistics(venue.id)
    
    if stats:
        print(f"\n{'='*50}")
        print(f"场馆: {stats['venue_name']}")
        print(f"{'='*50}")
        print(f"器材总数: {stats['equipment_count']}")
        print(f"可用器材: {stats['available_equipment']}")
        print(f"借用次数: {stats['borrow_count']}")
        print(f"预约次数: {stats['reservation_count']}")
        print(f"年度预算: {stats['annual_budget']:.2f} 元")
        print(f"已使用: {stats['used_budget']:.2f} 元")
        print(f"剩余预算: {stats['remaining_budget']:.2f} 元")
    
    input("\n按回车继续...")

def repair_staff_menu():
    while True:
        clear_screen()
        print_header("维修任务管理")
        
        pending_repairs = RepairService.get_all_repair_records(status='pending')
        
        options = [
            f"待处理报修 ({len(pending_repairs)}条)",
            "维修中任务",
            "我的维修记录",
            "执行维修任务"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            view_pending_repairs_staff()
        elif choice == 2:
            view_in_progress_repairs()
        elif choice == 3:
            view_my_repairs()
        elif choice == 4:
            perform_repair_task()

def view_pending_repairs_staff():
    print_header("待处理报修")
    
    pending_repairs = RepairService.get_all_repair_records(status='pending')
    
    if not pending_repairs:
        print("暂无待处理报修")
        input("\n按回车继续...")
        return
    
    print(f"{'编号':<15}{'器材':<20}{'报修人':<10}{'损坏描述':<30}")
    print("-"*80)
    for idx, record in enumerate(pending_repairs, 1):
        desc = (record.damage_description[:28] + '...') if len(record.damage_description) > 28 else record.damage_description
        print(f"{record.repair_number:<15}"
              f"{record.equipment.name if record.equipment else '未知':<20}"
              f"{record.reporter.name if record.reporter else '未知':<10}"
              f"{desc:<30}")
        
        print(f"\n是否接单维修 #{idx}?")
        print("1. 接单开始维修")
        print("2. 跳过")
        print("0. 退出")
        
        action = get_user_choice(2)
        
        if action == 1:
            repair_desc = input("维修描述 (可选): ")
            result, message = RepairService.start_repair(
                record.id, repair_desc if repair_desc else None, current_user.name
            )
            print(f"\n{message}")
        elif action == 0:
            break
    
    input("\n按回车继续...")

def view_in_progress_repairs():
    print_header("维修中任务")
    
    in_progress = RepairService.get_all_repair_records(status='under_repair')
    
    if not in_progress:
        print("暂无维修中任务")
        input("\n按回车继续...")
        return
    
    print(f"{'编号':<15}{'器材':<20}{'报修人':<10}{'维修人员':<15}")
    print("-"*65)
    for record in in_progress:
        print(f"{record.repair_number:<15}"
              f"{record.equipment.name if record.equipment else '未知':<20}"
              f"{record.reporter.name if record.reporter else '未知':<10}"
              f"{record.repaired_by or '未知':<15}")
    
    input("\n按回车继续...")

def view_my_repairs():
    print_header("我的维修记录")
    
    all_repairs = RepairService.get_all_repair_records()
    my_repairs = [r for r in all_repairs if r.repaired_by == current_user.name]
    
    if not my_repairs:
        print("暂无维修记录")
        input("\n按回车继续...")
        return
    
    status_names = {
        'pending': '待处理',
        'under_repair': '维修中',
        'repaired': '已修复',
        'scrapped': '已报废'
    }
    
    print(f"{'编号':<15}{'器材':<20}{'状态':<10}{'维修费用':<12}")
    print("-"*60)
    for record in my_repairs:
        print(f"{record.repair_number:<15}"
              f"{record.equipment.name if record.equipment else '未知':<20}"
              f"{status_names.get(record.status, record.status):<10}"
              f"{record.repair_cost:<12.2f}")
    
    input("\n按回车继续...")

def perform_repair_task():
    print_header("执行维修任务")
    
    in_progress = RepairService.get_all_repair_records(status='under_repair')
    
    if not in_progress:
        print("暂无维修中任务")
        input("\n按回车继续...")
        return
    
    print("\n选择维修任务:")
    for idx, record in enumerate(in_progress, 1):
        print(f"{idx}. {record.equipment.name if record.equipment else '未知'} - {record.repair_number}")
    
    choice = get_user_choice(len(in_progress))
    
    if choice == 0:
        return
    
    record = in_progress[choice - 1]
    
    print(f"\n维修详情:")
    print(f"器材: {record.equipment.name if record.equipment else '未知'}")
    print(f"损坏描述: {record.damage_description}")
    
    repair_cost = float(input("维修费用 (元): "))
    repair_desc = input("维修结果描述: ")
    
    result, message = RepairService.complete_repair(
        record.id, repair_cost, repair_desc if repair_desc else None
    )
    
    print(f"\n{message}")
    input("\n按回车继续...")

def system_management_menu():
    while True:
        clear_screen()
        print_header("系统管理")
        
        options = [
            "系统状态检查",
            "数据统计概览",
            "检查所有预警",
            "更新使用统计"
        ]
        print_menu(options)
        choice = get_user_choice(len(options))
        
        if choice == 0:
            return
        elif choice == 1:
            system_status_check()
        elif choice == 2:
            data_overview()
        elif choice == 3:
            check_all_alerts_ui()
        elif choice == 4:
            update_usage_statistics_ui()

def system_status_check():
    print_header("系统状态检查")
    
    user_count = User.query.count()
    venue_count = Venue.query.count()
    equipment_count = Equipment.query.count()
    borrow_count = BorrowRecord.query.count()
    
    print(f"\n系统状态:")
    print(f"{'='*50}")
    print(f"用户总数: {user_count}")
    print(f"场馆总数: {venue_count}")
    print(f"器材总数: {equipment_count}")
    print(f"借用记录总数: {borrow_count}")
    
    active_users = User.query.filter_by(is_active=True).count()
    print(f"\n活跃用户: {active_users}")
    
    available_equipment = Equipment.query.filter_by(status='available').count()
    print(f"可用器材: {available_equipment}")
    
    pending_penalties = OverduePenalty.query.filter_by(status='pending').count()
    print(f"待处理处罚: {pending_penalties}")
    
    input("\n按回车继续...")

def data_overview():
    print_header("数据统计概览")
    
    user_count = User.query.count()
    equipment_count = Equipment.query.count()
    borrow_count = BorrowRecord.query.count()
    repair_count = RepairRecord.query.count()
    
    print(f"\n{'='*60}")
    print(f"{'数据统计概览':^60}")
    print(f"{'='*60}")
    print(f"\n用户管理:")
    print(f"  - 总用户数: {user_count}")
    
    roles = ['super_admin', 'venue_admin', 'teacher', 'student', 'repair_staff']
    for role in roles:
        count = User.query.filter_by(role=role).count()
        print(f"  - {get_role_name(role)}: {count}")
    
    print(f"\n器材管理:")
    print(f"  - 总器材数: {equipment_count}")
    
    categories = EquipmentCategory.query.all()
    for cat in categories[:5]:
        count = Equipment.query.filter_by(category_id=cat.id).count()
        print(f"  - {cat.name}: {count}")
    
    print(f"\n业务统计:")
    print(f"  - 借用记录: {borrow_count}")
    print(f"  - 维修记录: {repair_count}")
    
    input("\n按回车继续...")

def check_all_alerts_ui():
    print_header("检查所有预警")
    
    alerts = InventoryAlertService.check_all_alerts()
    
    print(f"\n检查结果:")
    print(f"  - 库存预警: {len(alerts['low_stock'])} 条")
    print(f"  - 到期预警: {len(alerts['expiring'])} 条")
    
    penalties = PenaltyService.check_overdue_records()
    print(f"  - 新逾期处罚: {len(penalties)} 条")
    
    timeout = ReservationService.check_timeout_reservations()
    print(f"  - 超时预约取消: {len(timeout)} 条")
    
    input("\n按回车继续...")

def update_usage_statistics_ui():
    print_header("更新使用统计")
    
    print("\n统计周期选项:")
    print("1. 日统计")
    print("2. 周统计")
    print("3. 月统计")
    print("4. 年统计")
    
    choice = get_user_choice(4)
    
    if choice == 0:
        return
    
    periods = ['daily', 'weekly', 'monthly', 'yearly']
    period = periods[choice - 1]
    
    result = ReportService.update_usage_statistics(period)
    
    if result:
        print(f"\n{period} 统计更新成功")
    else:
        print(f"\n{period} 统计已存在或无需更新")
    
    input("\n按回车继续...")

def main():
    global app, current_user
    
    app = create_app()
    
    with app.app_context():
        users = User.query.all()
        if not users:
            print("\n首次运行，正在初始化数据库和演示数据...")
            init_demo_data()
        else:
            print("\n数据库已存在，跳过初始化。")
            print("\n默认登录账号:")
            print("  超级管理员: super_admin / admin123")
            print("  场馆管理员: venue_admin / admin123")
            print("  体育教师: teacher / admin123")
            print("  学生用户: student / admin123")
            print("  维修人员: repair_staff / admin123")
        
        while True:
            clear_screen()
            print_header("体育馆器材设备管理系统")
            print("1. 用户登录")
            print("2. 退出系统")
            
            choice = get_user_choice(2)
            
            if choice == 0 or choice == 2:
                print("感谢使用，再见！")
                sys.exit(0)
            elif choice == 1:
                if login():
                    input("\n按回车进入主菜单...")
                    main_menu()

if __name__ == '__main__':
    main()