from datetime import datetime, timedelta
from models import db, Equipment, EquipmentCategory, Venue

class EquipmentService:
    @staticmethod
    def create_category(name, description=None, inspection_cycle_days=30, lifespan_months=36):
        category = EquipmentCategory(
            name=name,
            description=description,
            inspection_cycle_days=inspection_cycle_days,
            lifespan_months=lifespan_months
        )
        db.session.add(category)
        db.session.commit()
        return category, '器材类别创建成功'
    
    @staticmethod
    def get_all_categories():
        return EquipmentCategory.query.all()
    
    @staticmethod
    def get_category_by_id(category_id):
        return EquipmentCategory.query.get(category_id)
    
    @staticmethod
    def update_category(category_id, **kwargs):
        category = EquipmentCategory.query.get(category_id)
        if not category:
            return None, '器材类别不存在'
        
        for key, value in kwargs.items():
            if hasattr(category, key):
                setattr(category, key, value)
        
        db.session.commit()
        return category, '器材类别更新成功'
    
    @staticmethod
    def create_equipment(name, category_id, serial_number=None, model=None, specifications=None,
                         purchase_date=None, purchase_price=0, venue_id=None, location_detail=None):
        if serial_number and Equipment.query.filter_by(serial_number=serial_number).first():
            return None, '序列号已存在'
        
        category = EquipmentCategory.query.get(category_id)
        if not category:
            return None, '器材类别不存在'
        
        if purchase_date is None:
            purchase_date = datetime.now()
        
        next_inspection_date = None
        if category.inspection_cycle_days > 0:
            next_inspection_date = purchase_date + timedelta(days=category.inspection_cycle_days)
        
        equipment = Equipment(
            name=name,
            category_id=category_id,
            serial_number=serial_number,
            model=model,
            specifications=specifications,
            purchase_date=purchase_date,
            purchase_price=purchase_price,
            current_value=purchase_price,
            venue_id=venue_id,
            location_detail=location_detail,
            last_inspection_date=purchase_date,
            next_inspection_date=next_inspection_date
        )
        db.session.add(equipment)
        db.session.commit()
        return equipment, '器材创建成功'
    
    @staticmethod
    def get_equipment_by_id(equipment_id):
        return Equipment.query.get(equipment_id)
    
    @staticmethod
    def get_all_equipment(status=None, category_id=None, venue_id=None):
        query = Equipment.query
        
        if status:
            query = query.filter_by(status=status)
        if category_id:
            query = query.filter_by(category_id=category_id)
        if venue_id:
            query = query.filter_by(venue_id=venue_id)
        
        return query.all()
    
    @staticmethod
    def update_equipment(equipment_id, **kwargs):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        for key, value in kwargs.items():
            if hasattr(equipment, key):
                setattr(equipment, key, value)
        
        db.session.commit()
        return equipment, '器材信息更新成功'
    
    @staticmethod
    def assign_to_venue(equipment_id, venue_id, location_detail=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        equipment.venue_id = venue_id
        if location_detail:
            equipment.location_detail = location_detail
        
        db.session.commit()
        return equipment, '器材分配成功'
    
    @staticmethod
    def update_status(equipment_id, status):
        if status not in Equipment.STATUS_OPTIONS:
            return None, '无效的状态'
        
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        equipment.status = status
        db.session.commit()
        return equipment, f'器材状态更新为: {status}'
    
    @staticmethod
    def get_equipment_due_for_inspection():
        today = datetime.now()
        return Equipment.query.filter(
            Equipment.next_inspection_date <= today,
            Equipment.status != 'scrapped'
        ).all()
    
    @staticmethod
    def record_inspection(equipment_id, inspection_date=None, next_inspection_date=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if inspection_date is None:
            inspection_date = datetime.now()
        
        equipment.last_inspection_date = inspection_date
        
        if next_inspection_date is None and equipment.category:
            next_inspection_date = inspection_date + timedelta(days=equipment.category.inspection_cycle_days)
        
        equipment.next_inspection_date = next_inspection_date
        db.session.commit()
        
        return equipment, '巡检记录更新成功'
    
    @staticmethod
    def search_equipment(keyword):
        return Equipment.query.filter(
            db.or_(
                Equipment.name.like(f'%{keyword}%'),
                Equipment.serial_number.like(f'%{keyword}%'),
                Equipment.model.like(f'%{keyword}%')
            )
        ).all()
