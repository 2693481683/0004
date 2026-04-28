from datetime import datetime, timedelta
from models import db, Reservation, ReservationItem, Equipment, Venue, User, BorrowRecord

class ReservationService:
    @staticmethod
    def generate_reservation_number():
        today = datetime.now()
        prefix = f'RS{today.year}{today.month:02d}{today.day:02d}'
        count = Reservation.query.filter(
            Reservation.reservation_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def check_venue_availability(venue_id, reservation_date, start_time, end_time):
        venue = Venue.query.get(venue_id)
        if not venue:
            return False, '场馆不存在'
        
        if not venue.is_active:
            return False, '场馆已关闭'
        
        reservation_date_str = reservation_date.strftime('%Y-%m-%d')
        start_dt = datetime.strptime(f'{reservation_date_str} {start_time}', '%Y-%m-%d %H:%M')
        end_dt = datetime.strptime(f'{reservation_date_str} {end_time}', '%Y-%m-%d %H:%M')
        
        if start_time < venue.open_time_start or end_time > venue.open_time_end:
            return False, f'预约时间超出场馆开放时间 ({venue.open_time_start} - {venue.open_time_end})'
        
        existing_reservations = Reservation.query.filter(
            Reservation.venue_id == venue_id,
            Reservation.reservation_date == reservation_date,
            Reservation.status.in_(['pending', 'approved', 'confirmed', 'picked_up']),
            db.or_(
                db.and_(Reservation.start_time <= start_time, Reservation.end_time > start_time),
                db.and_(Reservation.start_time < end_time, Reservation.end_time >= end_time),
                db.and_(Reservation.start_time >= start_time, Reservation.end_time <= end_time)
            )
        ).all()
        
        if existing_reservations:
            return False, '该时间段已有其他预约'
        
        return True, '时间段可用'
    
    @staticmethod
    def check_equipment_availability(equipment_id, reservation_date, start_time, end_time, quantity=1):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return False, '器材不存在'
        
        if equipment.status not in ['available', 'idle']:
            return False, f'器材当前状态为: {equipment.status}，无法预约'
        
        if equipment.category and equipment.category.is_consumable:
            if equipment.stock_quantity < quantity:
                return False, f'库存不足，当前库存: {equipment.stock_quantity}'
        
        reservation_date_str = reservation_date.strftime('%Y-%m-%d')
        start_dt = datetime.strptime(f'{reservation_date_str} {start_time}', '%Y-%m-%d %H:%M')
        end_dt = datetime.strptime(f'{reservation_date_str} {end_time}', '%Y-%m-%d %H:%M')
        
        existing_reservations = Reservation.query.filter(
            Reservation.equipment_id == equipment_id,
            Reservation.reservation_date == reservation_date,
            Reservation.status.in_(['pending', 'approved', 'confirmed', 'picked_up']),
            db.or_(
                db.and_(Reservation.start_time <= start_time, Reservation.end_time > start_time),
                db.and_(Reservation.start_time < end_time, Reservation.end_time >= end_time),
                db.and_(Reservation.start_time >= start_time, Reservation.end_time <= end_time)
            )
        ).all()
        
        if existing_reservations:
            return False, '该器材在该时间段已被预约'
        
        return True, '器材可用'
    
    @staticmethod
    def create_reservation(user_id, equipment_id, venue_id, 
                          reservation_date, start_time, end_time,
                          quantity=1, purpose=None, is_batch=False):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        available, message = ReservationService.check_venue_availability(
            venue_id, reservation_date, start_time, end_time
        )
        if not available:
            return None, message
        
        available, message = ReservationService.check_equipment_availability(
            equipment_id, reservation_date, start_time, end_time, quantity
        )
        if not available:
            return None, message
        
        if equipment.category:
            max_days = equipment.category.max_borrow_days
            start_dt = datetime.strptime(f'{reservation_date.strftime("%Y-%m-%d")} {start_time}', '%Y-%m-%d %H:%M')
            end_dt = datetime.strptime(f'{reservation_date.strftime("%Y-%m-%d")} {end_time}', '%Y-%m-%d %H:%M')
            duration_hours = (end_dt - start_dt).total_seconds() / 3600
            
            if duration_hours > max_days * 24:
                return None, f'该类别器材最长借用时间为 {max_days} 天'
        
        pickup_deadline = datetime.combine(reservation_date, datetime.strptime(start_time, '%H:%M').time())
        pickup_deadline = pickup_deadline + timedelta(minutes=30)
        
        reservation = Reservation(
            reservation_number=ReservationService.generate_reservation_number(),
            user_id=user_id,
            equipment_id=equipment_id,
            venue_id=venue_id,
            reservation_date=reservation_date,
            start_time=start_time,
            end_time=end_time,
            status='pending',
            quantity=quantity,
            purpose=purpose,
            is_batch=is_batch,
            pickup_deadline=pickup_deadline
        )
        db.session.add(reservation)
        db.session.commit()
        
        return reservation, '预约申请创建成功'
    
    @staticmethod
    def create_batch_reservation(user_id, equipment_list, venue_id,
                                 reservation_date, start_time, end_time,
                                 purpose=None):
        results = []
        errors = []
        
        for item in equipment_list:
            equipment_id = item.get('equipment_id')
            quantity = item.get('quantity', 1)
            
            result, message = ReservationService.create_reservation(
                user_id, equipment_id, venue_id,
                reservation_date, start_time, end_time,
                quantity, purpose, is_batch=True
            )
            
            if result:
                results.append(result)
            else:
                errors.append(f'器材ID {equipment_id}: {message}')
        
        if errors:
            return None, '部分器材预约失败: ' + '; '.join(errors)
        
        return results, f'批量预约成功，共 {len(results)} 条预约'
    
    @staticmethod
    def get_reservation_by_id(reservation_id):
        return Reservation.query.get(reservation_id)
    
    @staticmethod
    def get_reservations_by_user(user_id, status=None):
        query = Reservation.query.filter_by(user_id=user_id)
        if status:
            query = query.filter_by(status=status)
        return query.order_by(Reservation.created_at.desc()).all()
    
    @staticmethod
    def get_reservations_by_venue(venue_id, status=None):
        query = Reservation.query.filter_by(venue_id=venue_id)
        if status:
            query = query.filter_by(status=status)
        return query.order_by(Reservation.created_at.desc()).all()
    
    @staticmethod
    def get_pending_approvals(user_role):
        if user_role in ['venue_admin', 'super_admin']:
            return Reservation.query.filter_by(status='pending').all()
        return []
    
    @staticmethod
    def approve_reservation(reservation_id, approver_id):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return None, '预约不存在'
        
        if reservation.status != 'pending':
            return None, '该预约已处理'
        
        reservation.status = 'approved'
        db.session.commit()
        
        return reservation, '预约已批准'
    
    @staticmethod
    def reject_reservation(reservation_id, reason=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return None, '预约不存在'
        
        if reservation.status != 'pending':
            return None, '该预约已处理'
        
        reservation.status = 'cancelled'
        reservation.cancel_reason = reason
        db.session.commit()
        
        return reservation, '预约已拒绝'
    
    @staticmethod
    def confirm_reservation(reservation_id):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return None, '预约不存在'
        
        if reservation.status != 'approved':
            return None, '该预约未批准，无法确认'
        
        reservation.status = 'confirmed'
        db.session.commit()
        
        return reservation, '预约已确认'
    
    @staticmethod
    def pickup_reservation(reservation_id):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return None, '预约不存在'
        
        if reservation.status not in ['approved', 'confirmed']:
            return None, '该预约状态不正确，无法取货'
        
        now = datetime.now()
        if now > reservation.pickup_deadline:
            reservation.status = 'timeout'
            db.session.commit()
            return None, '取货已超时，预约已取消'
        
        reservation.status = 'picked_up'
        reservation.picked_up_at = now
        
        equipment = Equipment.query.get(reservation.equipment_id)
        if equipment:
            equipment.status = 'in_use'
            equipment.use_count += 1
            equipment.last_borrow_date = now
        
        db.session.commit()
        return reservation, '器材已取货'
    
    @staticmethod
    def cancel_reservation(reservation_id, user_id, reason=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return None, '预约不存在'
        
        if reservation.user_id != user_id:
            return None, '只能取消自己的预约'
        
        if reservation.status not in ['pending', 'approved', 'confirmed']:
            return None, '该预约无法取消'
        
        reservation.status = 'cancelled'
        reservation.cancelled_at = datetime.now()
        reservation.cancel_reason = reason
        db.session.commit()
        
        return reservation, '预约已取消'
    
    @staticmethod
    def check_timeout_reservations():
        now = datetime.now()
        timeout_reservations = Reservation.query.filter(
            Reservation.status.in_(['approved', 'confirmed']),
            Reservation.pickup_deadline < now
        ).all()
        
        for reservation in timeout_reservations:
            reservation.status = 'timeout'
        
        if timeout_reservations:
            db.session.commit()
        
        return timeout_reservations
    
    @staticmethod
    def convert_to_borrow(reservation_id):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return None, '预约不存在'
        
        if reservation.status != 'picked_up':
            return None, '只有已取货的预约才能转为借用'
        
        from services.borrow_service import BorrowService
        
        expected_return_date = datetime.combine(
            reservation.reservation_date,
            datetime.strptime(reservation.end_time, '%H:%M').time()
        )
        
        if reservation.equipment and reservation.equipment.category:
            max_days = reservation.equipment.category.max_borrow_days
            if (expected_return_date - datetime.now()).days > max_days:
                expected_return_date = datetime.now() + timedelta(days=max_days)
        
        borrow_record, message = BorrowService.create_borrow_request(
            borrower_id=reservation.user_id,
            equipment_id=reservation.equipment_id,
            venue_id=reservation.venue_id,
            expected_return_days=(expected_return_date - datetime.now()).days or 1,
            quantity=reservation.quantity,
            purpose=reservation.purpose
        )
        
        if borrow_record:
            borrow_record.status = 'borrowed'
            borrow_record.borrow_date = reservation.picked_up_at
            reservation.status = 'completed'
            db.session.commit()
        
        return borrow_record, message if borrow_record else None
    
    @staticmethod
    def get_reservation_statistics(user_id=None, venue_id=None, start_date=None, end_date=None):
        query = Reservation.query
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        if venue_id:
            query = query.filter_by(venue_id=venue_id)
        if start_date:
            query = query.filter(Reservation.reservation_date >= start_date)
        if end_date:
            query = query.filter(Reservation.reservation_date <= end_date)
        
        total = query.count()
        pending = query.filter_by(status='pending').count()
        approved = query.filter_by(status='approved').count()
        completed = query.filter_by(status='completed').count()
        cancelled = query.filter_by(status='cancelled').count()
        timeout = query.filter_by(status='timeout').count()
        
        return {
            'total': total,
            'pending': pending,
            'approved': approved,
            'completed': completed,
            'cancelled': cancelled,
            'timeout': timeout
        }
