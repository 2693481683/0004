from datetime import datetime, timedelta
from models import db, Venue, Equipment, BorrowRecord, Reservation

class VenueService:
    @staticmethod
    def create_venue(name, location, manager_id=None, annual_budget=0,
                    capacity=0, open_time_start='08:00', open_time_end='22:00',
                    open_days='1,2,3,4,5,6,7'):
        venue = Venue(
            name=name,
            location=location,
            manager_id=manager_id,
            annual_budget=annual_budget,
            used_budget=0,
            capacity=capacity,
            open_time_start=open_time_start,
            open_time_end=open_time_end,
            open_days=open_days,
            is_active=True
        )
        db.session.add(venue)
        db.session.commit()
        return venue, '场馆创建成功'
    
    @staticmethod
    def get_venue_by_id(venue_id):
        return Venue.query.get(venue_id)
    
    @staticmethod
    def get_all_venues(is_active=None):
        query = Venue.query
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        return query.all()
    
    @staticmethod
    def update_venue(venue_id, **kwargs):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        for key, value in kwargs.items():
            if hasattr(venue, key):
                setattr(venue, key, value)
        
        db.session.commit()
        return venue, '场馆信息更新成功'
    
    @staticmethod
    def update_open_hours(venue_id, open_time_start, open_time_end, open_days=None):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        venue.open_time_start = open_time_start
        venue.open_time_end = open_time_end
        if open_days:
            venue.open_days = open_days
        
        db.session.commit()
        return venue, '开放时间更新成功'
    
    @staticmethod
    def is_venue_open(venue_id, check_time=None):
        venue = Venue.query.get(venue_id)
        if not venue:
            return False, '场馆不存在'
        
        if not venue.is_active:
            return False, '场馆已关闭'
        
        if check_time is None:
            check_time = datetime.now()
        
        current_day = str(check_time.isoweekday())
        if current_day not in venue.open_days.split(','):
            return False, f'场馆在周{current_day}不开放'
        
        current_time_str = check_time.strftime('%H:%M')
        if current_time_str < venue.open_time_start or current_time_str > venue.open_time_end:
            return False, f'当前时间不在开放时间内 ({venue.open_time_start} - {venue.open_time_end})'
        
        return True, '场馆开放中'
    
    @staticmethod
    def get_available_time_slots(venue_id, date=None):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        if date is None:
            date = datetime.now().date()
        
        date_str = date.strftime('%Y-%m-%d')
        check_datetime = datetime.strptime(f'{date_str} 12:00', '%Y-%m-%d %H:%M')
        
        is_open, message = VenueService.is_venue_open(venue_id, check_datetime)
        if not is_open:
            return [], message
        
        start_hour, start_minute = map(int, venue.open_time_start.split(':'))
        end_hour, end_minute = map(int, venue.open_time_end.split(':'))
        
        slots = []
        current_time = datetime(date.year, date.month, date.day, start_hour, start_minute)
        end_time = datetime(date.year, date.month, date.day, end_hour, end_minute)
        
        while current_time < end_time:
            slot_end = current_time + timedelta(hours=1)
            if slot_end > end_time:
                slot_end = end_time
            
            existing_reservations = Reservation.query.filter(
                Reservation.venue_id == venue_id,
                Reservation.reservation_date == date,
                Reservation.status.in_(['pending', 'approved', 'confirmed', 'picked_up']),
                db.or_(
                    db.and_(Reservation.start_time <= current_time.strftime('%H:%M'), 
                           Reservation.end_time > current_time.strftime('%H:%M')),
                    db.and_(Reservation.start_time < slot_end.strftime('%H:%M'), 
                           Reservation.end_time >= slot_end.strftime('%H:%M'))
                )
            ).all()
            
            is_available = len(existing_reservations) == 0
            
            slots.append({
                'start_time': current_time.strftime('%H:%M'),
                'end_time': slot_end.strftime('%H:%M'),
                'is_available': is_available,
                'reservation_count': len(existing_reservations)
            })
            
            current_time = slot_end
        
        return slots, '时间段获取成功'
    
    @staticmethod
    def get_venue_statistics(venue_id, start_date=None, end_date=None):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        equipment_count = Equipment.query.filter_by(venue_id=venue_id).count()
        available_equipment = Equipment.query.filter_by(
            venue_id=venue_id, status='available'
        ).count()
        
        borrow_query = BorrowRecord.query.filter_by(venue_id=venue_id)
        if start_date:
            borrow_query = borrow_query.filter(BorrowRecord.borrow_date >= start_date)
        if end_date:
            borrow_query = borrow_query.filter(BorrowRecord.borrow_date <= end_date)
        
        borrow_count = borrow_query.count()
        
        reservation_query = Reservation.query.filter_by(venue_id=venue_id)
        if start_date:
            reservation_query = reservation_query.filter(Reservation.reservation_date >= start_date)
        if end_date:
            reservation_query = reservation_query.filter(Reservation.reservation_date <= end_date)
        
        reservation_count = reservation_query.count()
        
        statistics = {
            'venue_id': venue.id,
            'venue_name': venue.name,
            'equipment_count': equipment_count,
            'available_equipment': available_equipment,
            'borrow_count': borrow_count,
            'reservation_count': reservation_count,
            'annual_budget': venue.annual_budget,
            'used_budget': venue.used_budget,
            'remaining_budget': venue.remaining_budget
        }
        
        return statistics, '场馆统计获取成功'
    
    @staticmethod
    def toggle_venue_status(venue_id):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        venue.is_active = not venue.is_active
        db.session.commit()
        
        status = '已激活' if venue.is_active else '已关闭'
        return venue, f'场馆{status}'
