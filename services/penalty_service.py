from datetime import datetime, timedelta
from models import db, OverduePenalty, DamageCompensation, BorrowRecord, Equipment, User

class PenaltyService:
    OVERDUE_FINE_RATE = 10.0
    OVERDUE_WARNING_DAYS = 3
    
    @staticmethod
    def generate_penalty_number():
        today = datetime.now()
        prefix = f'OP{today.year}{today.month:02d}{today.day:02d}'
        count = OverduePenalty.query.filter(
            OverduePenalty.penalty_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def generate_compensation_number():
        today = datetime.now()
        prefix = f'DC{today.year}{today.month:02d}{today.day:02d}'
        count = DamageCompensation.query.filter(
            DamageCompensation.compensation_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def check_overdue_records():
        today = datetime.now()
        overdue_records = BorrowRecord.query.filter(
            BorrowRecord.status == 'borrowed',
            BorrowRecord.expected_return_date < today
        ).all()
        
        penalties_created = []
        
        for record in overdue_records:
            overdue_days = (today - record.expected_return_date).days
            
            existing_penalty = OverduePenalty.query.filter_by(
                borrow_record_id=record.id,
                status='pending'
            ).first()
            
            if not existing_penalty and overdue_days > PenaltyService.OVERDUE_WARNING_DAYS:
                penalty_amount = overdue_days * PenaltyService.OVERDUE_FINE_RATE
                
                if record.equipment and record.equipment.category:
                    if record.equipment.category.durability_type == 'valuable':
                        penalty_amount *= 2
                
                penalty = OverduePenalty(
                    penalty_number=PenaltyService.generate_penalty_number(),
                    user_id=record.borrower_id,
                    borrow_record_id=record.id,
                    equipment_id=record.equipment_id,
                    overdue_days=overdue_days,
                    penalty_amount=penalty_amount,
                    penalty_type='fine',
                    status='pending'
                )
                db.session.add(penalty)
                
                user = User.query.get(record.borrower_id)
                if user:
                    user.overdue_count += 1
                
                penalties_created.append(penalty)
        
        if penalties_created:
            db.session.commit()
        
        return penalties_created
    
    @staticmethod
    def get_overdue_penalty_by_id(penalty_id):
        return OverduePenalty.query.get(penalty_id)
    
    @staticmethod
    def get_penalties_by_user(user_id, status=None):
        query = OverduePenalty.query.filter_by(user_id=user_id)
        if status:
            query = query.filter_by(status=status)
        return query.order_by(OverduePenalty.created_at.desc()).all()
    
    @staticmethod
    def get_all_penalties(status=None):
        query = OverduePenalty.query
        if status:
            query = query.filter_by(status=status)
        return query.order_by(OverduePenalty.created_at.desc()).all()
    
    @staticmethod
    def pay_penalty(penalty_id, payment_method='cash'):
        penalty = OverduePenalty.query.get(penalty_id)
        if not penalty:
            return None, '处罚记录不存在'
        
        if penalty.status != 'pending':
            return None, '该处罚已处理'
        
        penalty.status = 'paid'
        penalty.paid_at = datetime.now()
        penalty.paid_amount = penalty.penalty_amount
        penalty.payment_method = payment_method
        
        db.session.commit()
        return penalty, '罚款已缴纳'
    
    @staticmethod
    def waive_penalty(penalty_id, reason=None):
        penalty = OverduePenalty.query.get(penalty_id)
        if not penalty:
            return None, '处罚记录不存在'
        
        if penalty.status != 'pending':
            return None, '该处罚已处理'
        
        penalty.status = 'waived'
        if reason:
            penalty.remarks = reason
        
        db.session.commit()
        return penalty, '罚款已豁免'
    
    @staticmethod
    def create_damage_compensation(user_id, borrow_record_id, equipment_id,
                                   damage_level, damage_description,
                                   repair_cost=0, assessor_id=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        compensation_amount = repair_cost
        
        if damage_level == 'moderate':
            compensation_amount = repair_cost * 1.2
        elif damage_level == 'severe':
            compensation_amount = repair_cost * 1.5
        elif damage_level == 'total_loss':
            compensation_amount = equipment.current_value
        
        compensation = DamageCompensation(
            compensation_number=PenaltyService.generate_compensation_number(),
            user_id=user_id,
            borrow_record_id=borrow_record_id,
            equipment_id=equipment_id,
            damage_level=damage_level,
            damage_description=damage_description,
            repair_cost=repair_cost,
            compensation_amount=compensation_amount,
            status='pending',
            assessor_id=assessor_id,
            assessed_at=datetime.now() if assessor_id else None
        )
        db.session.add(compensation)
        db.session.commit()
        
        return compensation, '损坏赔偿登记成功'
    
    @staticmethod
    def get_compensation_by_id(compensation_id):
        return DamageCompensation.query.get(compensation_id)
    
    @staticmethod
    def get_compensations_by_user(user_id, status=None):
        query = DamageCompensation.query.filter_by(user_id=user_id)
        if status:
            query = query.filter_by(status=status)
        return query.order_by(DamageCompensation.created_at.desc()).all()
    
    @staticmethod
    def get_all_compensations(status=None):
        query = DamageCompensation.query
        if status:
            query = query.filter_by(status=status)
        return query.order_by(DamageCompensation.created_at.desc()).all()
    
    @staticmethod
    def assess_compensation(compensation_id, assessor_id, damage_level,
                           repair_cost, compensation_amount=None):
        compensation = DamageCompensation.query.get(compensation_id)
        if not compensation:
            return None, '赔偿记录不存在'
        
        if compensation.status != 'pending':
            return None, '该赔偿已处理'
        
        compensation.damage_level = damage_level
        compensation.repair_cost = repair_cost
        if compensation_amount:
            compensation.compensation_amount = compensation_amount
        compensation.assessor_id = assessor_id
        compensation.assessed_at = datetime.now()
        compensation.status = 'assessed'
        
        db.session.commit()
        return compensation, '赔偿评估完成'
    
    @staticmethod
    def pay_compensation(compensation_id, payment_method='cash'):
        compensation = DamageCompensation.query.get(compensation_id)
        if not compensation:
            return None, '赔偿记录不存在'
        
        if compensation.status not in ['assessed', 'pending']:
            return None, '该赔偿已处理'
        
        compensation.status = 'paid'
        compensation.paid_at = datetime.now()
        compensation.paid_amount = compensation.compensation_amount
        compensation.payment_method = payment_method
        
        db.session.commit()
        return compensation, '赔偿已支付'
    
    @staticmethod
    def waive_compensation(compensation_id, reason=None):
        compensation = DamageCompensation.query.get(compensation_id)
        if not compensation:
            return None, '赔偿记录不存在'
        
        if compensation.status not in ['assessed', 'pending']:
            return None, '该赔偿已处理'
        
        compensation.status = 'waived'
        if reason:
            compensation.remarks = reason
        
        db.session.commit()
        return compensation, '赔偿已豁免'
    
    @staticmethod
    def get_user_penalty_summary(user_id):
        penalties = OverduePenalty.query.filter_by(user_id=user_id).all()
        compensations = DamageCompensation.query.filter_by(user_id=user_id).all()
        
        total_penalty_amount = sum(p.penalty_amount for p in penalties if p.status in ['pending', 'paid'])
        paid_penalty = sum(p.paid_amount for p in penalties if p.status == 'paid')
        pending_penalty = sum(p.penalty_amount for p in penalties if p.status == 'pending')
        
        total_compensation_amount = sum(c.compensation_amount for c in compensations if c.status in ['assessed', 'paid', 'pending'])
        paid_compensation = sum(c.paid_amount for c in compensations if c.status == 'paid')
        pending_compensation = sum(c.compensation_amount for c in compensations if c.status in ['pending', 'assessed'])
        
        return {
            'overdue_count': len([p for p in penalties if p.status in ['pending', 'paid']]),
            'total_penalty_amount': total_penalty_amount,
            'paid_penalty': paid_penalty,
            'pending_penalty': pending_penalty,
            'damage_count': len([c for c in compensations if c.status in ['pending', 'assessed', 'paid']]),
            'total_compensation_amount': total_compensation_amount,
            'paid_compensation': paid_compensation,
            'pending_compensation': pending_compensation
        }
