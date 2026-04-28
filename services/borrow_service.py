from datetime import datetime, timedelta
from models import db, BorrowRecord, Equipment, User, Venue

class BorrowService:
    @staticmethod
    def generate_borrow_number():
        today = datetime.now()
        prefix = f'BR{today.year}{today.month:02d}{today.day:02d}'
        count = BorrowRecord.query.filter(
            BorrowRecord.borrow_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def create_borrow_request(borrower_id, equipment_id, venue_id, 
                               expected_return_days=7, quantity=1, purpose=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if equipment.status != 'available':
            return None, f'器材当前状态为: {equipment.status}，无法借用'
        
        expected_return_date = datetime.now() + timedelta(days=expected_return_days)
        
        borrow_record = BorrowRecord(
            borrow_number=BorrowService.generate_borrow_number(),
            borrower_id=borrower_id,
            equipment_id=equipment_id,
            venue_id=venue_id,
            expected_return_date=expected_return_date,
            quantity=quantity,
            status='pending',
            purpose=purpose
        )
        db.session.add(borrow_record)
        db.session.commit()
        
        return borrow_record, '借用申请创建成功'
    
    @staticmethod
    def get_borrow_record_by_id(record_id):
        return BorrowRecord.query.get(record_id)
    
    @staticmethod
    def get_all_borrow_records(status=None, borrower_id=None, equipment_id=None):
        query = BorrowRecord.query
        
        if status:
            query = query.filter_by(status=status)
        if borrower_id:
            query = query.filter_by(borrower_id=borrower_id)
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        
        return query.order_by(BorrowRecord.created_at.desc()).all()
    
    @staticmethod
    def approve_borrow(record_id, approver_id):
        record = BorrowRecord.query.get(record_id)
        if not record:
            return None, '借用记录不存在'
        
        if record.status != 'pending':
            return None, '该借用申请已处理'
        
        equipment = Equipment.query.get(record.equipment_id)
        if equipment.status != 'available':
            return None, '器材已不可用'
        
        record.status = 'approved'
        equipment.status = 'in_use'
        
        db.session.commit()
        return record, '借用申请已批准'
    
    @staticmethod
    def borrow_equipment(record_id):
        record = BorrowRecord.query.get(record_id)
        if not record:
            return None, '借用记录不存在'
        
        if record.status != 'approved':
            return None, '借用申请尚未批准'
        
        record.status = 'borrowed'
        record.borrow_date = datetime.now()
        
        db.session.commit()
        return record, '器材已借出'
    
    @staticmethod
    def return_equipment(record_id, remarks=None):
        record = BorrowRecord.query.get(record_id)
        if not record:
            return None, '借用记录不存在'
        
        if record.status not in ['borrowed', 'overdue']:
            return None, '该器材未处于借出状态'
        
        record.status = 'returned'
        record.actual_return_date = datetime.now()
        if remarks:
            record.remarks = remarks
        
        equipment = Equipment.query.get(record.equipment_id)
        if equipment:
            equipment.status = 'available'
        
        db.session.commit()
        return record, '器材已归还'
    
    @staticmethod
    def check_overdue_records():
        today = datetime.now()
        overdue_records = BorrowRecord.query.filter(
            BorrowRecord.status == 'borrowed',
            BorrowRecord.expected_return_date < today
        ).all()
        
        for record in overdue_records:
            record.status = 'overdue'
        
        if overdue_records:
            db.session.commit()
        
        return overdue_records
    
    @staticmethod
    def transfer_equipment(equipment_id, from_venue_id, to_venue_id, operator_id, reason=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if equipment.venue_id != from_venue_id:
            return None, '器材不在源场馆'
        
        if equipment.status != 'available':
            return None, f'器材当前状态为: {equipment.status}，无法调拨'
        
        from_venue = Venue.query.get(from_venue_id)
        to_venue = Venue.query.get(to_venue_id)
        
        if not from_venue or not to_venue:
            return None, '场馆不存在'
        
        equipment.venue_id = to_venue_id
        
        transfer_record = {
            'equipment_id': equipment_id,
            'from_venue': from_venue.name,
            'to_venue': to_venue.name,
            'operator_id': operator_id,
            'transfer_date': datetime.now(),
            'reason': reason
        }
        
        db.session.commit()
        return transfer_record, '器材调拨成功'
    
    @staticmethod
    def get_user_borrow_history(user_id):
        return BorrowRecord.query.filter_by(borrower_id=user_id).order_by(
            BorrowRecord.created_at.desc()
        ).all()
