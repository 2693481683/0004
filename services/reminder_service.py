from datetime import datetime, timedelta
from models import db, Reminder, User, BorrowRecord, Equipment, PurchaseRequest, MaintenancePlan
from services.borrow_service import BorrowService

class ReminderService:
    @staticmethod
    def create_reminder(user_id, reminder_type, title, content, 
                        related_id=None, related_type=None, reminder_date=None):
        if reminder_type not in Reminder.REMINDER_TYPES:
            return None, '无效的提醒类型'
        
        if reminder_date is None:
            reminder_date = datetime.now()
        
        reminder = Reminder(
            user_id=user_id,
            reminder_type=reminder_type,
            title=title,
            content=content,
            related_id=related_id,
            related_type=related_type,
            reminder_date=reminder_date
        )
        db.session.add(reminder)
        db.session.commit()
        
        return reminder, '提醒创建成功'
    
    @staticmethod
    def get_reminders_by_user(user_id, is_read=None):
        query = Reminder.query.filter_by(user_id=user_id)
        if is_read is not None:
            query = query.filter_by(is_read=is_read)
        return query.order_by(Reminder.created_at.desc()).all()
    
    @staticmethod
    def get_unread_reminders(user_id):
        return Reminder.query.filter_by(
            user_id=user_id,
            is_read=False
        ).order_by(Reminder.created_at.desc()).all()
    
    @staticmethod
    def mark_as_read(reminder_id):
        reminder = Reminder.query.get(reminder_id)
        if not reminder:
            return None, '提醒不存在'
        
        reminder.is_read = True
        db.session.commit()
        return reminder, '提醒已标记为已读'
    
    @staticmethod
    def mark_all_as_read(user_id):
        reminders = Reminder.query.filter_by(user_id=user_id, is_read=False).all()
        for reminder in reminders:
            reminder.is_read = True
        db.session.commit()
        return len(reminders), '所有提醒已标记为已读'
    
    @staticmethod
    def check_and_create_reminders():
        created_count = 0
        
        created_count += ReminderService._check_overdue_borrows()
        created_count += ReminderService._check_maintenance_due()
        created_count += ReminderService._check_purchase_approvals()
        created_count += ReminderService._check_equipment_expiry()
        
        return created_count, f'已创建 {created_count} 条提醒'
    
    @staticmethod
    def _check_overdue_borrows():
        count = 0
        overdue_records = BorrowService.check_overdue_records()
        
        for record in overdue_records:
            existing = Reminder.query.filter_by(
                user_id=record.borrower_id,
                related_id=record.id,
                related_type='borrow_overdue'
            ).first()
            
            if not existing:
                ReminderService.create_reminder(
                    user_id=record.borrower_id,
                    reminder_type='borrow_overdue',
                    title='器材借用逾期提醒',
                    content=f'您借用的器材【{record.equipment.name}】已逾期，请尽快归还。'
                            f'应归还日期：{record.expected_return_date.strftime("%Y-%m-%d")}',
                    related_id=record.id,
                    related_type='borrow_overdue'
                )
                
                if record.equipment and record.equipment.venue:
                    venue_manager = record.equipment.venue.manager
                    if venue_manager:
                        ReminderService.create_reminder(
                            user_id=venue_manager.id,
                            reminder_type='borrow_overdue',
                            title='器材借用逾期通知',
                            content=f'器材【{record.equipment.name}】已被逾期借用，'
                                    f'借用人：{record.borrower.name}，'
                                    f'应归还日期：{record.expected_return_date.strftime("%Y-%m-%d")}',
                            related_id=record.id,
                            related_type='borrow_overdue'
                        )
                
                count += 1
        
        return count
    
    @staticmethod
    def _check_maintenance_due():
        count = 0
        today = datetime.now()
        warning_date = today + timedelta(days=7)
        
        equipment_list = Equipment.query.filter(
            Equipment.next_inspection_date <= warning_date,
            Equipment.next_inspection_date >= today,
            Equipment.status != 'scrapped'
        ).all()
        
        for equipment in equipment_list:
            existing = Reminder.query.filter_by(
                related_id=equipment.id,
                related_type='maintenance_due',
                is_read=False
            ).first()
            
            if not existing:
                if equipment.venue and equipment.venue.manager:
                    ReminderService.create_reminder(
                        user_id=equipment.venue.manager.id,
                        reminder_type='maintenance_due',
                        title='器材维保提醒',
                        content=f'器材【{equipment.name}】（序列号：{equipment.serial_number}）'
                                f'将于 {equipment.next_inspection_date.strftime("%Y-%m-%d")} 到期维保，'
                                f'请及时安排维保工作。',
                        related_id=equipment.id,
                        related_type='maintenance_due',
                        reminder_date=equipment.next_inspection_date
                    )
                    count += 1
        
        return count
    
    @staticmethod
    def _check_purchase_approvals():
        count = 0
        
        pending_requests = PurchaseRequest.query.filter(
            PurchaseRequest.status.in_(['pending', 'under_review'])
        ).all()
        
        for request in pending_requests:
            existing = Reminder.query.filter_by(
                related_id=request.id,
                related_type='purchase_approval',
                is_read=False
            ).first()
            
            if not existing:
                from services.purchase_service import PurchaseService
                from services.user_service import UserService
                
                approvers = UserService.get_approvers_for_level(request.current_approval_level)
                
                for approver in approvers:
                    ReminderService.create_reminder(
                        user_id=approver.id,
                        reminder_type='purchase_approval',
                        title='采购申请待审批',
                        content=f'采购申请【{request.request_number}】待您审批，'
                                f'申请器材：{request.equipment_name}，'
                                f'申请金额：{request.total_amount}元。',
                        related_id=request.id,
                        related_type='purchase_approval'
                    )
                    count += 1
        
        return count
    
    @staticmethod
    def _check_equipment_expiry():
        count = 0
        today = datetime.now()
        
        equipment_list = Equipment.query.filter(
            Equipment.status != 'scrapped'
        ).all()
        
        for equipment in equipment_list:
            if not equipment.purchase_date or not equipment.category:
                continue
            
            lifespan_months = equipment.category.lifespan_months
            if lifespan_months <= 0:
                continue
            
            expiry_date = equipment.purchase_date + timedelta(days=lifespan_months * 30)
            warning_date = expiry_date - timedelta(days=90)
            
            if today >= warning_date and today < expiry_date:
                existing = Reminder.query.filter_by(
                    related_id=equipment.id,
                    related_type='equipment_expiry',
                    is_read=False
                ).first()
                
                if not existing and equipment.venue and equipment.venue.manager:
                    ReminderService.create_reminder(
                        user_id=equipment.venue.manager.id,
                        reminder_type='equipment_expiry',
                        title='器材使用寿命到期提醒',
                        content=f'器材【{equipment.name}】（序列号：{equipment.serial_number}）'
                                f'预计将于 {expiry_date.strftime("%Y-%m-%d")} 达到使用寿命，'
                                f'请提前安排更换或报废处理。',
                        related_id=equipment.id,
                        related_type='equipment_expiry',
                        reminder_date=warning_date
                    )
                    count += 1
        
        return count
    
    @staticmethod
    def send_budget_warning(venue_id, current_usage, budget_limit):
        venue = db.session.query(db.Model.metadata.tables['venues']).filter_by(id=venue_id).first()
        if venue and venue.manager_id:
            ReminderService.create_reminder(
                user_id=venue.manager_id,
                reminder_type='budget_warning',
                title='场馆预算预警',
                content=f'场馆【{venue.name}】当前预算使用已达 {current_usage:.2f} 元，'
                        f'年度预算为 {budget_limit:.2f} 元，使用率已超过80%。'
                        f'请合理控制后续采购申请。',
                related_id=venue_id,
                related_type='venue_budget'
            )
        return True
