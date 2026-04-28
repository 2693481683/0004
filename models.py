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
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_active = db.Column(db.Boolean, default=True)
    
    ROLES = ['admin', 'manager', 'teacher', 'student']
    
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
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    manager = db.relationship('User', backref='managed_venues')
    
    @property
    def remaining_budget(self):
        return self.annual_budget - self.used_budget
    
    def __repr__(self):
        return f'<Venue {self.name}>'

class EquipmentCategory(db.Model):
    __tablename__ = 'equipment_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    inspection_cycle_days = db.Column(db.Integer, default=30)
    lifespan_months = db.Column(db.Integer, default=36)
    
    def __repr__(self):
        return f'<EquipmentCategory {self.name}>'

class Equipment(db.Model):
    __tablename__ = 'equipment'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('equipment_categories.id'))
    serial_number = db.Column(db.String(50), unique=True)
    model = db.Column(db.String(100))
    specifications = db.Column(db.Text)
    purchase_date = db.Column(db.DateTime)
    purchase_price = db.Column(db.Float, default=0)
    current_value = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='available')
    venue_id = db.Column(db.Integer, db.ForeignKey('venues.id'))
    location_detail = db.Column(db.String(100))
    last_inspection_date = db.Column(db.DateTime)
    next_inspection_date = db.Column(db.DateTime)
    maintenance_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    remarks = db.Column(db.Text)
    
    category = db.relationship('EquipmentCategory', backref='equipments')
    venue = db.relationship('Venue', backref='equipments')
    
    STATUS_OPTIONS = ['available', 'in_use', 'under_repair', 'scrapped', 'lost']
    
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
        'repair_notification'
    ]
    
    def __repr__(self):
        return f'<Reminder {self.title}>'
