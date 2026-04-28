from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    student_id = db.Column(db.String(30))
    teacher_id = db.Column(db.String(30))
    department = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_active = db.Column(db.Boolean, default=True)
    borrow_count = db.Column(db.Integer, default=0)
    overdue_count = db.Column(db.Integer, default=0)
    deposit_amount = db.Column(db.Float, default=0)
    
    ROLES = [
        'super_admin',
        'venue_admin',
        'teacher',
        'student',
        'repair_staff'
    ]
    
    ROLE_PERMISSIONS = {
        'super_admin': ['all'],
        'venue_admin': [
            'equipment_manage', 'borrow_approve', 'inventory_manage',
            'purchase_approve', 'user_view', 'report_view'
        ],
        'teacher': [
            'borrow_create', 'borrow_batch', 'reservation_create',
            'borrow_view_own'
        ],
        'student': [
            'borrow_create', 'reservation_create', 'borrow_view_own'
        ],
        'repair_staff': [
            'repair_manage', 'maintenance_manage', 'repair_view'
        ]
    }
    
    def has_permission(self, permission):
        if self.role == 'super_admin':
            return True
        permissions = self.ROLE_PERMISSIONS.get(self.role, [])
        return permission in permissions or 'all' in permissions
    
    def __repr__(self):
        return f'<User {self.username}>'

class Venue(db.Model):
    __tablename__ = 'venues'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200))
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    annual_budget = db.Column(db.Float, default=0)
    used_budget = db.Column(db.Float, default=0)
    capacity = db.Column(db.Integer, default=0)
    open_time_start = db.Column(db.String(10), default='08:00')
    open_time_end = db.Column(db.String(10), default='22:00')
    open_days = db.Column(db.String(50), default='1,2,3,4,5,6,7')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    manager = db.relationship('User', backref='managed_venues')
    
    @property
    def remaining_budget(self):
        return self.annual_budget - self.used_budget
    
    def is_open_now(self):
        from datetime import datetime as dt
        now = dt.now()
        current_day = str(now.isoweekday())
        if current_day not in self.open_days.split(','):
            return False
        
        current_time = now.strftime('%H:%M')
        return self.open_time_start <= current_time <= self.open_time_end
    
    def __repr__(self):
        return f'<Venue {self.name}>'

class EquipmentCategory(db.Model):
    __tablename__ = 'equipment_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    main_category = db.Column(db.String(50), default='球类')
    durability_type = db.Column(db.String(20), default='durable')
    inspection_cycle_days = db.Column(db.Integer, default=30)
    lifespan_months = db.Column(db.Integer, default=36)
    max_borrow_days = db.Column(db.Integer, default=7)
    deposit_required = db.Column(db.Float, default=0)
    is_consumable = db.Column(db.Boolean, default=False)
    inventory_warning_threshold = db.Column(db.Integer, default=10)
    repair_standard = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    MAIN_CATEGORIES = [
        '球类', '健身器材', '田径器材', '护具耗材', '场馆固定设备'
    ]
    
    DURABILITY_TYPES = {
        'consumable': '易耗器材',
        'durable': '耐用器材',
        'valuable': '贵重器材'
    }
    
    def __repr__(self):
        return f'<EquipmentCategory {self.name}>'

class Equipment(db.Model):
    __tablename__ = 'equipment'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('equipment_categories.id'))
    serial_number = db.Column(db.String(50), unique=True)
    qrcode = db.Column(db.String(200), unique=True)
    barcode = db.Column(db.String(100), unique=True)
    model = db.Column(db.String(100))
    specifications = db.Column(db.Text)
    purchase_date = db.Column(db.DateTime)
    purchase_price = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='available')
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    location_detail = db.Column(db.String(100))
    stock_quantity = db.Column(db.Integer, default=1)
    min_stock_quantity = db.Column(db.Integer, default=5)
    use_count = db.Column(db.Integer, default=0)
    last_inspection_date = db.Column(db.DateTime)
    next_inspection_date = db.Column(db.DateTime)
    maintenance_count = db.Column(db.Integer, default=0)
    last_borrow_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    category = db.relationship('EquipmentCategory', backref='equipments')
    venue = db.relationship('Venue', backref='equipments')
    
    STATUS_OPTIONS = [
        'available', 'in_use', 'idle', 'under_repair',
        'scrapped', 'lost', 'reserved'
    ]
    
    STATUS_NAMES = {
        'available': '可用',
        'in_use': '在用',
        'idle': '闲置',
        'under_repair': '维修中',
        'scrapped': '已报废',
        'lost': '遗失',
        'reserved': '已预约'
    }
    
    @property
    def is_low_stock(self):
        if self.category and self.category.is_consumable:
            return self.stock_quantity <= self.min_stock_quantity
        return False
    
    def generate_qrcode(self):
        import hashlib
        unique_str = f"{self.id}-{self.serial_number}-{datetime.now().timestamp()}"
        self.qrcode = hashlib.md5(unique_str.encode()).hexdigest()
        return self.qrcode
    
    def generate_barcode(self):
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        self.barcode = f"EQ{self.id:06d}{timestamp}"
        return self.barcode
    
    def __repr__(self):
        return f'<Equipment {self.name}>'

class PurchaseRequest(db.Model):
    __tablename__ = 'purchase_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    request_number = db.Column(db.String(50), unique=True, nullable=False)
    requester_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    category_id = db.Column(db.Integer, db.ForeignKey('equipment_categories.id'))
    equipment_name = db.Column(db.String(100), nullable=False)
    specifications = db.Column(db.Text)
    quantity = db.Column(db.Integer, default=1)
    estimated_price = db.Column(db.Float, default=0)
    total_amount = db.Column(db.Float, default=0)
    purpose = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    current_approval_level = db.Column(db.Integer, default=1)
    budget_warning = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    approved_at = db.Column(db.DateTime)
    remarks = db.Column(db.Text)
    
    requester = db.relationship('User', backref='purchase_requests')
    venue = db.relationship('Venue', backref='purchase_requests')
    category = db.relationship('EquipmentCategory', backref='purchase_requests')
    
    STATUS_OPTIONS = ['pending', 'under_review', 'approved', 'rejected', 'cancelled']
    
    def __repr__(self):
        return f'<PurchaseRequest {self.request_number}>'

class ApprovalRecord(db.Model):
    __tablename__ = 'approval_records'
    
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('purchase_requests.id'))
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approval_level = db.Column(db.Integer, nullable=False)
    action = db.Column(db.String(20), nullable=False)
    comments = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    request = db.relationship('PurchaseRequest', backref='approval_records')
    approver = db.relationship('User', backref='approval_records')
    
    ACTION_OPTIONS = ['approved', 'rejected', 'returned']
    
    def __repr__(self):
        return f'<ApprovalRecord {self.id}>'

class BorrowRecord(db.Model):
    __tablename__ = 'borrow_records'
    
    id = db.Column(db.Integer, primary_key=True)
    borrow_number = db.Column(db.String(50), unique=True, nullable=False)
    borrower_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    borrow_date = db.Column(db.DateTime, default=datetime.now)
    expected_return_date = db.Column(db.DateTime)
    actual_return_date = db.Column(db.DateTime)
    quantity = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default='pending')
    purpose = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    borrower = db.relationship('User', backref='borrow_records')
    equipment = db.relationship('Equipment', backref='borrow_records')
    venue = db.relationship('Venue', backref='borrow_records')
    
    STATUS_OPTIONS = ['pending', 'approved', 'borrowed', 'returned', 'overdue', 'lost']
    
    def __repr__(self):
        return f'<BorrowRecord {self.borrow_number}>'

class RepairRecord(db.Model):
    __tablename__ = 'repair_records'
    
    id = db.Column(db.Integer, primary_key=True)
    repair_number = db.Column(db.String(50), unique=True, nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    report_date = db.Column(db.DateTime, default=datetime.now)
    damage_description = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    repair_start_date = db.Column(db.DateTime)
    repair_end_date = db.Column(db.DateTime)
    repair_cost = db.Column(db.Float, default=0)
    repair_description = db.Column(db.Text)
    repaired_by = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    equipment = db.relationship('Equipment', backref='repair_records')
    reporter = db.relationship('User', backref='reported_repairs')
    
    STATUS_OPTIONS = ['pending', 'under_repair', 'repaired', 'scrapped']
    
    def __repr__(self):
        return f'<RepairRecord {self.repair_number}>'

class ScrappedRecord(db.Model):
    __tablename__ = 'scrapped_records'
    
    id = db.Column(db.Integer, primary_key=True)
    scrapped_number = db.Column(db.String(50), unique=True, nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    applicant_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    scrapped_date = db.Column(db.DateTime)
    reason = db.Column(db.Text)
    scrap_value = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='pending')
    approved_at = db.Column(db.DateTime)
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    equipment = db.relationship('Equipment', backref='scrapped_records')
    applicant = db.relationship('User', foreign_keys=[applicant_id], backref='scrapped_applications')
    approver = db.relationship('User', foreign_keys=[approver_id], backref='scrapped_approvals')
    venue = db.relationship('Venue', backref='scrapped_records')
    
    STATUS_OPTIONS = ['pending', 'approved', 'rejected']
    
    def __repr__(self):
        return f'<ScrappedRecord {self.scrapped_number}>'

class InventoryCheck(db.Model):
    __tablename__ = 'inventory_checks'
    
    id = db.Column(db.Integer, primary_key=True)
    check_number = db.Column(db.String(50), unique=True, nullable=False)
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    checker_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    check_date = db.Column(db.DateTime, default=datetime.now)
    status = db.Column(db.String(20), default='in_progress')
    total_equipment = db.Column(db.Integer, default=0)
    checked_count = db.Column(db.Integer, default=0)
    matched_count = db.Column(db.Integer, default=0)
    mismatch_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    venue = db.relationship('Venue', backref='inventory_checks')
    checker = db.relationship('User', backref='inventory_checks')
    
    STATUS_OPTIONS = ['in_progress', 'completed', 'pending_review']
    
    def __repr__(self):
        return f'<InventoryCheck {self.check_number}>'

class InventoryDetail(db.Model):
    __tablename__ = 'inventory_details'
    
    id = db.Column(db.Integer, primary_key=True)
    check_id = db.Column(db.Integer, db.ForeignKey('inventory_checks.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    expected_status = db.Column(db.String(20))
    actual_status = db.Column(db.String(20))
    expected_location = db.Column(db.String(100))
    actual_location = db.Column(db.String(100))
    is_matched = db.Column(db.Boolean, default=False)
    mismatch_reason = db.Column(db.String(200))
    correction_suggestion = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    check = db.relationship('InventoryCheck', backref='details')
    equipment = db.relationship('Equipment', backref='inventory_details')
    
    def __repr__(self):
        return f'<InventoryDetail {self.id}>'

class MaintenancePlan(db.Model):
    __tablename__ = 'maintenance_plans'
    
    id = db.Column(db.Integer, primary_key=True)
    plan_number = db.Column(db.String(50), unique=True, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('equipment_categories.id'))
    plan_name = db.Column(db.String(100), nullable=False)
    cycle_days = db.Column(db.Integer, default=30)
    description = db.Column(db.Text)
    check_items = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    category = db.relationship('EquipmentCategory', backref='maintenance_plans')
    
    def __repr__(self):
        return f'<MaintenancePlan {self.plan_name}>'

class MaintenanceRecord(db.Model):
    __tablename__ = 'maintenance_records'
    
    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(50), unique=True, nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    plan_id = db.Column(db.Integer, db.ForeignKey('maintenance_plans.id'))
    operator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    maintenance_date = db.Column(db.DateTime, default=datetime.now)
    check_results = db.Column(db.Text)
    issues_found = db.Column(db.Text)
    solutions = db.Column(db.Text)
    status = db.Column(db.String(20), default='completed')
    next_maintenance_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    equipment = db.relationship('Equipment', backref='maintenance_records')
    plan = db.relationship('MaintenancePlan', backref='maintenance_records')
    operator = db.relationship('User', backref='maintenance_records')
    
    STATUS_OPTIONS = ['scheduled', 'in_progress', 'completed', 'cancelled']
    
    def __repr__(self):
        return f'<MaintenanceRecord {self.record_number}>'

class Reminder(db.Model):
    __tablename__ = 'reminders'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    reminder_type = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    related_id = db.Column(db.Integer)
    related_type = db.Column(db.String(50))
    reminder_date = db.Column(db.DateTime)
    is_read = db.Column(db.Boolean, default=False)
    is_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    user = db.relationship('User', backref='reminders')
    
    REMINDER_TYPES = [
        'purchase_approval',
        'inventory_check',
        'maintenance_due',
        'borrow_overdue',
        'budget_warning',
        'equipment_expiry',
        'repair_notification',
        'reservation_reminder',
        'overdue_penalty',
        'inventory_low',
        'reservation_timeout'
    ]
    
    def __repr__(self):
        return f'<Reminder {self.title}>'

class Reservation(db.Model):
    __tablename__ = 'reservations'
    
    id = db.Column(db.Integer, primary_key=True)
    reservation_number = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    reservation_date = db.Column(db.DateTime, nullable=False)
    start_time = db.Column(db.String(10), nullable=False)
    end_time = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(20), default='pending')
    quantity = db.Column(db.Integer, default=1)
    purpose = db.Column(db.Text)
    is_batch = db.Column(db.Boolean, default=False)
    pickup_deadline = db.Column(db.DateTime)
    picked_up_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)
    cancel_reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    user = db.relationship('User', backref='reservations')
    equipment = db.relationship('Equipment', backref='reservations')
    venue = db.relationship('Venue', backref='reservations')
    
    STATUS_OPTIONS = [
        'pending', 'approved', 'confirmed', 'picked_up',
        'completed', 'cancelled', 'timeout'
    ]
    
    STATUS_NAMES = {
        'pending': '待审批',
        'approved': '已批准',
        'confirmed': '已确认',
        'picked_up': '已取货',
        'completed': '已完成',
        'cancelled': '已取消',
        'timeout': '超时取消'
    }
    
    def __repr__(self):
        return f'<Reservation {self.reservation_number}>'

class ReservationItem(db.Model):
    __tablename__ = 'reservation_items'
    
    id = db.Column(db.Integer, primary_key=True)
    reservation_id = db.Column(db.Integer, db.ForeignKey('reservations.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    quantity = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    reservation = db.relationship('Reservation', backref='items')
    equipment = db.relationship('Equipment', backref='reservation_items')
    
    def __repr__(self):
        return f'<ReservationItem {self.id}>'

class OverduePenalty(db.Model):
    __tablename__ = 'overdue_penalties'
    
    id = db.Column(db.Integer, primary_key=True)
    penalty_number = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    borrow_record_id = db.Column(db.Integer, db.ForeignKey('borrow_records.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    overdue_days = db.Column(db.Integer, default=0)
    penalty_amount = db.Column(db.Float, default=0)
    penalty_type = db.Column(db.String(20), default='fine')
    status = db.Column(db.String(20), default='pending')
    paid_at = db.Column(db.DateTime)
    paid_amount = db.Column(db.Float, default=0)
    payment_method = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    user = db.relationship('User', backref='overdue_penalties')
    borrow_record = db.relationship('BorrowRecord', backref='penalties')
    equipment = db.relationship('Equipment', backref='overdue_penalties')
    
    PENALTY_TYPES = ['fine', 'warning', 'suspension']
    STATUS_OPTIONS = ['pending', 'paid', 'waived', 'cancelled']
    
    def __repr__(self):
        return f'<OverduePenalty {self.penalty_number}>'

class DamageCompensation(db.Model):
    __tablename__ = 'damage_compensations'
    
    id = db.Column(db.Integer, primary_key=True)
    compensation_number = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    borrow_record_id = db.Column(db.Integer, db.ForeignKey('borrow_records.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    damage_level = db.Column(db.String(20), default='minor')
    damage_description = db.Column(db.Text)
    repair_cost = db.Column(db.Float, default=0)
    compensation_amount = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='pending')
    paid_at = db.Column(db.DateTime)
    paid_amount = db.Column(db.Float, default=0)
    payment_method = db.Column(db.String(20))
    assessor_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    assessed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    user = db.relationship('User', foreign_keys=[user_id], backref='damage_compensations')
    assessor = db.relationship('User', foreign_keys=[assessor_id], backref='assessed_compensations')
    borrow_record = db.relationship('BorrowRecord', backref='compensations')
    equipment = db.relationship('Equipment', backref='damage_compensations')
    
    DAMAGE_LEVELS = ['minor', 'moderate', 'severe', 'total_loss']
    STATUS_OPTIONS = ['pending', 'assessed', 'paid', 'waived', 'cancelled']
    
    def __repr__(self):
        return f'<DamageCompensation {self.compensation_number}>'

class ScanHistory(db.Model):
    __tablename__ = 'scan_history'
    
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    scan_type = db.Column(db.String(20), nullable=False)
    scan_result = db.Column(db.String(200))
    scan_time = db.Column(db.DateTime, default=datetime.now)
    location = db.Column(db.String(100))
    remarks = db.Column(db.Text)
    
    equipment = db.relationship('Equipment', backref='scan_history')
    user = db.relationship('User', backref='scan_history')
    
    SCAN_TYPES = [
        'check_in', 'check_out', 'inventory', 'maintenance',
        'repair', 'scrap', 'transfer', 'verify'
    ]
    
    def __repr__(self):
        return f'<ScanHistory {self.id}>'

class InventoryAlert(db.Model):
    __tablename__ = 'inventory_alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    alert_number = db.Column(db.String(50), unique=True, nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    alert_type = db.Column(db.String(20), nullable=False)
    current_quantity = db.Column(db.Integer, default=0)
    min_quantity = db.Column(db.Integer, default=0)
    threshold = db.Column(db.Integer, default=10)
    status = db.Column(db.String(20), default='active')
    resolved_at = db.Column(db.DateTime)
    resolved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    resolution_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    equipment = db.relationship('Equipment', backref='inventory_alerts')
    venue = db.relationship('Venue', backref='inventory_alerts')
    resolver = db.relationship('User', backref='resolved_alerts')
    
    ALERT_TYPES = ['low_stock', 'expiring', 'overdue_maintenance']
    STATUS_OPTIONS = ['active', 'resolved', 'dismissed']
    
    def __repr__(self):
        return f'<InventoryAlert {self.alert_number}>'

class AllocationSuggestion(db.Model):
    __tablename__ = 'allocation_suggestions'
    
    id = db.Column(db.Integer, primary_key=True)
    suggestion_number = db.Column(db.String(50), unique=True, nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    from_venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    to_venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    reason = db.Column(db.Text)
    suggested_quantity = db.Column(db.Integer, default=1)
    from_venue_usage_rate = db.Column(db.Float, default=0)
    to_venue_usage_rate = db.Column(db.Float, default=0)
    from_venue_stock = db.Column(db.Integer, default=0)
    to_venue_stock = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='pending')
    processed_at = db.Column(db.DateTime)
    processed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    equipment = db.relationship('Equipment', backref='allocation_suggestions')
    from_venue = db.relationship('Venue', foreign_keys=[from_venue_id], backref='outgoing_suggestions')
    to_venue = db.relationship('Venue', foreign_keys=[to_venue_id], backref='incoming_suggestions')
    processor = db.relationship('User', backref='processed_suggestions')
    
    STATUS_OPTIONS = ['pending', 'approved', 'rejected', 'executed']
    
    def __repr__(self):
        return f'<AllocationSuggestion {self.suggestion_number}>'

class UsageStatistics(db.Model):
    __tablename__ = 'usage_statistics'
    
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'))
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    period_type = db.Column(db.String(10), nullable=False)
    period_start = db.Column(db.DateTime, nullable=False)
    period_end = db.Column(db.DateTime, nullable=False)
    borrow_count = db.Column(db.Integer, default=0)
    use_duration_hours = db.Column(db.Float, default=0)
    maintenance_count = db.Column(db.Integer, default=0)
    repair_count = db.Column(db.Integer, default=0)
    usage_rate = db.Column(db.Float, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    equipment = db.relationship('Equipment', backref='usage_statistics')
    venue = db.relationship('Venue', backref='usage_statistics')
    
    PERIOD_TYPES = ['daily', 'weekly', 'monthly', 'yearly']
    
    def __repr__(self):
        return f'<UsageStatistics {self.id}>'
